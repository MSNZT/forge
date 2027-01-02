"""Local traffic, dashboards and webhook receiver for the disposable checkout."""
import base64
import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PROM="http://127.0.0.1:9090"
GRAFANA="http://127.0.0.1:3000"
LOKI="http://127.0.0.1:3100"
JAEGER="http://127.0.0.1:16686"
API="http://127.0.0.1:8080/orders"
FAIL=Path("/tmp/checkout-fail")
PAUSE=Path("/tmp/pause-publisher")
NOTICES=Path("alerts.jsonl")
RATE='sum(rate(checkout_requests_total[30s]))'
ERRORS='sum(rate(checkout_requests_total{code=~"5.."}[30s])) / sum(rate(checkout_requests_total[30s]))'
P95='histogram_quantile(0.95, sum by (le) (rate(checkout_duration_seconds_bucket[30s])))'
LOGS='{service="checkout"} | json'
def request(url,body=None):
    data=None if body is None else json.dumps(body).encode()
    headers={"Content-Type":"application/json"}
    if url.startswith(GRAFANA+"/"):
        headers["Authorization"]="Basic "+base64.b64encode(b"admin:localforge").decode()
    with urllib.request.urlopen(urllib.request.Request(url,data,headers),timeout=6) as r:
        return json.load(r)

def query(expr):
    return request(PROM+"/api/v1/query?"+urllib.parse.urlencode({"query":expr}))["data"]["result"]

def order(key,post=False):
    req=urllib.request.Request(API if post else API+"/"+key,method="POST" if post else "GET",
                              headers={"Idempotency-Key":key,"User-Agent":"forge-background"})
    try:
        with urllib.request.urlopen(req,timeout=5) as r:return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)

def wait(fn,description,seconds=25):
    deadline=time.monotonic()+seconds
    last=None
    while time.monotonic()<deadline:
        try:
            val=fn()
            if val:return val
        except (OSError,ValueError,KeyError) as err:last=err
        time.sleep(.4)
    raise RuntimeError(description + (" · "+str(last) if last else ""))

def panel(idx,title,expr,unit,legend):
    is_log=unit=="logs"
    ds={"type":"loki","uid":"forge-logs"} if is_log else {"type":"prometheus","uid":"forge-prom"}
    return dict(id=idx+1,type="logs" if is_log else "timeseries",title=title,datasource=ds,
        gridPos={"x":12*(idx%2),"y":8*(idx//2),"w":12,"h":8},
        fieldConfig={"defaults":{"unit":"short" if is_log else unit,"min":0},"overrides":[]},
        targets=[dict(refId="A",expr=expr,datasource=ds,legendFormat=legend,editorMode="code",range=True)],
        options={"showTime":True,"wrapLogMessage":True} if is_log else {"legend":{"displayMode":"list","placement":"bottom"}})

def provision():
    for uid,name,kind,url,options in [
        ("forge-prom","Checkout metrics","prometheus",PROM,{"timeInterval":"1s","httpMethod":"POST"}),
        ("forge-trace","Checkout traces","jaeger",JAEGER,{}),
        ("forge-logs","Checkout logs","loki",LOKI,{"derivedFields":[dict(name="TraceID",
            matcherRegex='"trace_id":"([0-9a-f]{32})"',datasourceUid="forge-trace",url="${__value.raw}")]}),
    ]:
        request(GRAFANA+"/api/datasources",dict(uid=uid,name=name,type=kind,url=url,access="proxy",jsonData=options))
    charts=[
        ("Запросы в секунду",RATE,"reqps","RPS"),
        ("Доля ответов 5xx",ERRORS,"percentunit","5xx"),
        ("Задержка p95",P95,"s","p95"),
        ("Запросы в работе","checkout_inflight","short","in flight"),
        ("Очередь PostgreSQL → Kafka","checkout_outbox_pending","short","ожидают"),
        ("Запись из Kafka в Redis","sum(rate(checkout_projected_total[30s]))","ops","события/с"),
        ("Источник чтения","sum by (source) (rate(checkout_reads_total[30s]))","reqps","{{source}}"),
        ("Оповещения","ALERTS{alertstate=\"firing\"}","short","{{alertname}}"),
        ("Журнал запросов · раскрой строку для перехода к TraceID",LOGS,"logs",""),
        ("Память процесса Go","process_resident_memory_bytes{job=\"checkout\"}","bytes","RSS"),
        ("Доступность зависимостей · 1 означает успех","checkout_dependency_up","short","{{dependency}}"),
        ("Занятые соединения PostgreSQL · из 10","checkout_db_in_use","short","in use"),
    ]
    doc=dict(uid="forge-live",title="Checkout",schemaVersion=40,refresh="5s",timezone="browser",
        time={"from":"now-5m","to":"now"},panels=[panel(i,*c) for i,c in enumerate(charts)])
    request(GRAFANA+"/api/dashboards/db",dict(dashboard=doc,overwrite=True))

class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path!="/notify":return self.send_error(404)
        doc=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with NOTICES.open("a") as out:
            for alert in doc["alerts"]:
                out.write(json.dumps(dict(time=time.time(),name=alert["labels"]["alertname"],
                    state=alert["status"],event=alert["startsAt"]))+"\n")
        self.send_response(200)
        self.end_headers()

def traffic():
    i=0
    while True:
        try:
            if i%24==0:order("background-"+str(i),True)
            order("demo")
            i+=1
        except Exception as e: print(e,flush=True)
        time.sleep(.35)

def start():
    NOTICES.touch()
    threading.Thread(target=traffic,daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1",8098),Receiver).serve_forever()

def inspect():
    print("API",order("demo"))
    for name,q in [("RPS",RATE),("5xx / все",ERRORS),("p95, с",P95),("Outbox","checkout_outbox_pending")]:
        print(name, [row["value"][1] for row in query(q)])
    print("Последние уведомления",NOTICES.read_text().splitlines()[-4:])


def initialize():
    provision()
    wait(lambda: order("demo", True)["status"] in (200, 201), "Не отвечает API")
    wait(lambda: order("demo")["reason"] == "redis",
         "Не дошла запись PostgreSQL → Kafka → Redis", 65)
    wait(lambda: query('up{job="checkout"} == 1'), "Prometheus не видит приложение")
    wait(lambda: len(query('checkout_dependency_up{job="checkout"} == 1')) == 3,
         "Проверь доступность PostgreSQL, Redis и Kafka")


def main(cmd):
    if cmd == "init":
        initialize()
    elif cmd == "serve":
        start()
    elif cmd == "fail":
        FAIL.write_text(str(int(time.time()) + 90))
    elif cmd == "pause":
        PAUSE.touch()
    elif cmd == "restore":
        FAIL.unlink(missing_ok=True)
        PAUSE.unlink(missing_ok=True)
    elif cmd == "inspect":
        inspect()
    else:
        raise SystemExit("Используй fail, pause, restore или inspect")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) == 2 else None)
