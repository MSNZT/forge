"""Python fragments run by the Checkout grader inside the disposable lab."""

PROMETHEUS = r'''
import re

def vector(expr, at):
    params=urllib.parse.urlencode(dict(query=expr,time=at))
    try:
        data=request(PROM+"/api/v1/query?"+params)["data"]
    except urllib.error.HTTPError as e:
        raise AssertionError("PromQL · "+json.load(e).get("error",str(e))) from None
    assert data["resultType"]=="vector","Нужен мгновенный вектор с метками"
    return {tuple(sorted(row["metric"].items())):float(row["value"][1]) for row in data["result"]}

def compare(series):
    # A freshly created route can have no observations between the first scrapes.
    wait(lambda:query(RATE),"Prometheus ещё не собрал две точки")
    for step in range(2):
        order(key+str(step),True)
        time.sleep(1.4)
        def snapshot():
            at=time.time()-0.35
            rows=[vector(ref,at) for _,_,ref in series]
            if all(row and all(map(math.isfinite,row.values())) for row in rows):
                return at,rows
        at,expected=wait(snapshot,"Нет измерений для расчёта. Проверь сбор метрик Checkout",12)
        for (name,expr,_),want in zip(series,expected):
            got=vector(expr,at)
            assert got.keys()==want.keys(),f"{name} · ожидались метки {list(want)}, получены {list(got)}"
            for labels,value in want.items():
                assert math.isclose(got[labels],value,rel_tol=1e-6,abs_tol=1e-10),(
                    f"{name} · {dict(labels)} в момент {at:.3f} ожидалось {value:.8g}, получено {got[labels]:.8g}")
'''

DASHBOARD = r'''
def panels(board):
    assert len(board["panels"])==2,"Нужны две панели"
    series=[]
    for p,(name,unit,ref) in zip(board["panels"],spec):
        assert p["title"]==name and p["type"]=="timeseries","Проверь тип и название "+name
        assert p["fieldConfig"]["defaults"]["unit"]==unit,"Проверь единицу "+name
        assert len(p["targets"])==1,"Оставь один запрос на панель "+name
        target=p["targets"][0]
        for ds in [p["datasource"],target.get("datasource",p["datasource"])]:
            assert ds.get("uid")=="forge-prom" and ds.get("type")=="prometheus","Источник "+name+" должен быть Prometheus"
        assert not target.get("hide") and not target.get("instant") and target.get("range",True),"Включи график по времени для "+name
        expr=target["expr"].strip()
        assert expr and re.search(r'\brate\s*\(',expr) and 'checkout_requests_total' in expr and '[30s]' in re.sub(r'\s','',expr),name+" · нужен rate по счётчику за 30 секунд"
        series.append((name,expr,ref))
    return series

doc=json.loads(Path("board.json").read_text())
d=doc["dashboard"]
assert d["uid"]==uid and d["title"]==title and doc["overwrite"] is True,"Сохрани имя и UID"
series=panels(d)
# A zero literal otherwise agrees with the error fraction during healthy traffic.
wait(lambda:query(RATE),"Дождись двух сборов метрик перед контрольным запросом")
FAIL.write_text(str(int(time.time())+5))
try:
    assert order("demo")["status"]==503,"Не удалось создать контрольную ошибку"
finally:
    FAIL.unlink(missing_ok=True)
wait(lambda:any(float(row["value"][1])>0 for row in query(ERRORS)),"Не появилась контрольная ошибка 503",12)
compare(series)
request(GRAFANA+"/api/dashboards/db",doc)
saved=request(GRAFANA+"/api/dashboards/uid/"+uid)["dashboard"]
assert panels(saved)==series,"Проверь сохранённые панели в Grafana"
'''

LOKI = r'''
FAIL.unlink(missing_ok=True)
expr=Path("query.prom").read_text().strip()
assert all(x in expr for x in ("service","json","status")),"Разбери JSON и отфильтруй status"
start=time.time_ns()
# Put the opposite status first so ingestion lag cannot hide it.
control=order("demo" if status==404 else key)
rows=[order(key+str(i) if status==404 else "demo") for i in range(2)]
assert control["status"]!=status and all(x["status"]==status for x in rows),"Проверь доступность Checkout"
def match():
    q=urllib.parse.urlencode(dict(query=expr,start=start,end=time.time_ns(),limit=500))
    data=request(LOKI+"/loki/api/v1/query_range?"+q)["data"]
    assert data["resultType"]=="streams","Верни строки журнала без агрегации"
    lines=[json.loads(line) for s in data["result"] for _,line in s["values"]]
    for x in lines:
        assert x["status"]==status,f"В выборке есть HTTP {x['status']}, нужен только {status}"
    return all(row in lines for row in rows)
wait(match,f"Не найдены обе исходные записи HTTP {status}")
'''

TRACE = r'''
FAIL.unlink(missing_ok=True)
tid=order(key)["trace_id"]
out=Path("trace.json")
out.unlink(missing_ok=True)
subprocess.run(["bash","-eu","pipeline.sh"],check=True,env={**os.environ,"TRACE":tid},timeout=18)
assert out.exists(),"Сохрани ответ в trace.json"
data=json.loads(out.read_text())
assert isinstance(data,dict) and len(data.get("data",[]))==1,"Нужен полный ответ Jaeger с одной трассой"
trace=data["data"][0]
assert trace["traceID"]==tid,"Используй выданный TRACE"
spans={s["operationName"]:s for s in trace["spans"]}
missing=set(required)-spans.keys()
assert not missing,"Дождись операций "+", ".join(sorted(missing))
live=request(JAEGER+"/api/traces/"+tid)["data"][0]
actual={s["spanID"]:s for s in live["spans"]}
parent=spans["checkout.read"]["spanID"]
for name in required:
    span=spans[name]
    original=actual.get(span["spanID"],{})
    fields=("operationName","traceID","startTime","duration")
    assert span["traceID"]==tid and all(original.get(k)==span[k] for k in fields),"Сохрани исходный span "+name
    if name!="checkout.read":
        assert any(r["spanID"]==parent and r["refType"]=="CHILD_OF" for r in span["references"]),name+" должен быть дочерним для checkout.read"
'''

ACCESS = r'''
log=Path("requests.tsv")
def reads(offset,agent=None):
    with log.open("rb") as f:
        f.seek(offset)
        lines=f.read().decode().splitlines()
    result=[]
    for line in lines:
        client,method,path,status,trace=line.split("\t")
        if client=="forge-background" or (agent and client!=agent):
            continue
        if (method,path,status)==("GET","/orders/demo","200"):
            result.append(trace)
    return result
'''

LOAD = ACCESS + r'''
FAIL.unlink(missing_ok=True)
summary=Path("/tmp/"+key+".json")
offset=log.stat().st_size
start=time.monotonic()
subprocess.run(["/tmp/k6","run","--no-usage-report","--quiet","--user-agent="+key,
                "--summary-export="+str(summary),"load.js"],check=True,timeout=25)
elapsed=time.monotonic()-start
m=json.loads(summary.read_text())["metrics"]
summary.unlink()
count=m.get("http_reqs",{}).get("count",0)
assert count>0,"В каждой итерации отправь GET через Nginx"
hits=reads(offset,key)
assert len(hits)==count,f"k6 отправил {count} запросов, Nginx подтвердил {len(hits)} успешных GET /orders/demo. Проверь порт 8080 и оставь стандартный User-Agent"
checks=m.get("checks",{})
assert checks.get("passes",0)>=count and not checks["fails"],"Проверь статус каждого ответа через check"
if short:
    assert count==m["iterations"]["count"]==4,"Нужно четыре итерации по одному запросу"
    assert "rate==1" in [s.replace(" ","") for s in checks.get("thresholds",{})],"Нужен порог checks rate==1"
else:
    assert 9<=elapsed and m["vus_max"]["max"]==2,"Проверь длительность и число пользователей"
    assert 42<=count<=88,"Ожидалось около 80 запросов с паузой четверть секунды"
    assert "rate<0.05" in [s.replace(" ","") for s in m["http_req_failed"].get("thresholds",{})],"Нужен порог доли ошибок"
'''

RECOVERY = ACCESS + r'''
def notices():
    return [json.loads(x) for x in NOTICES.read_text().splitlines() if x]
def prior_clear():
    alarms=request(PROM+"/api/v1/alerts")["data"]["alerts"]
    return not any(x["labels"]["alertname"]=="CheckoutErrors" for x in alarms)
FAIL.unlink(missing_ok=True)
wait(prior_clear,"Предыдущая тревога ещё активна",20)
since=time.time()
FAIL.write_text(str(int(time.time())+90))
try:
    assert order("demo")["status"]==503,"Ожидается управляемый отказ"
    event=wait(lambda:next((n["event"] for n in notices() if n["time"]>=since and n["name"]=="CheckoutErrors" and n["state"]=="firing"),None),"Нет webhook firing. Проверь Prometheus, Alertmanager и monitor.log",32)
    out=Path(filename)
    out.unlink(missing_ok=True)
    offset=log.stat().st_size
    subprocess.run(["bash","-eu","pipeline.sh"],check=True,timeout=12)
    hits=reads(offset)
    assert len(set(hits))>=minimum,f"Через Nginx получено {len(hits)} успешных ответов для demo, нужно {minimum}"
    assert out.exists(),"Сохрани последний ответ в "+filename
    final=json.loads(out.read_text())
    assert final.get("trace_id")==hits[-1],"Сохрани ответ последнего успешного GET через Nginx"
    assert final.get("key")=="demo" and final.get("route")=="read" and final.get("status")==200 and final.get("reason") in ("postgres","redis"),"Нужно полное тело успешного ответа"
    assert order("demo")["status"]==200,"Сервис всё ещё недоступен"
    wait(lambda:any(n["event"]==event and n["state"]=="resolved" for n in notices()),"Нет resolved текущего инцидента",32)
finally:
    FAIL.unlink(missing_ok=True)
'''
