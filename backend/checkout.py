"""The project files go into a disposable container, never into a host shell."""
from pathlib import Path
import json
from .spec import module, modules, task, write

ROOT=Path(__file__).parents[1]/"live"/"capstone"
schema="""CREATE TABLE booking(id text PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE dispatch(seq bigserial PRIMARY KEY, id text UNIQUE REFERENCES booking, sent boolean NOT NULL DEFAULT false);"""
boot="\n".join([write("checkout.sql",schema),"psql -X -v ON_ERROR_STOP=1 -f checkout.sql",
    *[write(name,(ROOT/name).read_text()) for name in ("checkout.go","nginx.conf","lab.py","load.js","start.sh")],
    write("inspect","#!/bin/bash\nexec python3 lab.py inspect"),
    write("incident",'#!/bin/bash\nexec python3 lab.py "$@"'),
    "chmod +x inspect incident","bash start.sh"])


def chapter(number,title,goal,story,sections,example,case):
    heading,problem,sample,walk,q,right,wrong,why=story
    code,reason,question,answer=example
    module(number,"Проект Checkout",title,goal,"\n\n".join(row[1] for row in sections),
           (code,reason),question,answer,env="both",setup=boot)
    pos=number%2
    modules[-1].update(capstone=True,extra_schema=schema,readingSections=sections,
        intro=dict(title=heading,story=problem,example=sample,walk=walk,prompt=q,
                   options=[wrong,right] if pos else [right,wrong],correct=pos,why=why),
        caseStudy=dict(title=case[0],prompt=case[1],explanation=case[2]))


def exercise(key,title,goal,note,hint,file,starter,answer,check,setup=""):
    if key=="load":
        check="grep -q 'http.get' load.js || { echo 'Добавь HTTP-запрос'; exit 1; }\n"+check
    if key=="recover":
        check="grep -Eq '^[[:space:]]*[^#[:space:]]' pipeline.sh || { echo 'Сначала напиши скрипт восстановления'; exit 1; }\n"+check
    task(key,title,goal,note,hint,answer,"set -eu\n"+check,setup=setup,file=file,starter=starter)
    if key=="recover":
        modules[-1]["items"][-1]["review"]="Сравни первую ошибку 503, переход в firing, восстановление ответа и время resolved. Почему эти моменты различаются?"


def python(code):
    return """python3 - <<'GRADE'
from lab import *
import subprocess, os, uuid, math
import psycopg
key="check-"+uuid.uuid4().hex[:12]
""" + code + "\nGRADE"


chapter(141,"От запроса до события",
    "Проследи путь заказа от Nginx до Redis и найди место, где система может отстать.",
    ("Заказ уже есть. Почему его ещё нет в кеше?",
     "Покупатель нажал кнопку дважды. Первый ответ потерялся, а второй пришёл мгновенно. Сколько теперь заказов и в какой момент клиент должен увидеть результат?",
     "POST /orders    Idempotency-Key: demo-7\n201 created\nПовтор с тем же ключом    200 replay",
     "В учебном сервисе ключ обозначает одну операцию. Nginx принимает HTTP-запрос и передаёт его программе на Go. Она сохраняет заказ в PostgreSQL. Ключ уже есть в таблице — возвращаем существующий результат.",
     "Гарантирует ли ответ 201, что Redis уже обновлён?", "Нет", "Да",
     "Ответ подтверждает фиксацию в PostgreSQL. Доставкой события занимается другой обработчик."),
    [
    ("С чего начать","В каждом задании поднимается свежая копия проекта. Сначала нажми «Запустить». После подготовки открой Grafana в панели терминала. Вкладку можно держать рядом. Команда ./inspect показывает ответ сервиса, последние измерения и уведомления. Фоновый клиент постоянно читает заказ demo и периодически создаёт новые заказы.",
     "$ ./inspect\n$ curl -s http://127.0.0.1:8080/orders/demo | jq ."),
    ("Одна запись могла потеряться","Представь две команды подряд. Первая сохраняет заказ, вторая отправляет сообщение в Kafka. Если процесс остановится между ними, заказ останется без сообщения. Поэтому функция book в checkout.go сохраняет заказ и намерение отправить событие в одной транзакции. Таблица таких намерений называется outbox. В проекте это dispatch."),
    ("Где возможен повтор","Издатель publish берёт одну неотправленную строку и выставляет sent только после подтверждения Kafka. Если он успел отправить сообщение и упал до отметки, при повторе потребитель получит его снова. Запись одного значения по тому же ключу Redis даёт одинаковый результат. Прибавление суммы к балансу потребовало бы отдельной защиты от повторов."),
    ("Как заметить отставание","Redis хранит удобную копию для чтения. Если ключа ещё нет, обработчик read обращается к PostgreSQL. Останови издателя, создай новый заказ и прочитай его. Сравни reason до и после возобновления. В фоне продолжают появляться заказы, поэтому очередь не всегда равна нулю.",
     "$ ./incident pause\n$ curl -s -X POST -H 'Idempotency-Key: sample-1' http://127.0.0.1:8080/orders\n$ curl -s http://127.0.0.1:8080/orders/sample-1\n$ ./incident restore"),
    ("Границы модели","В стенде один брокер, одна партиция и один издатель. Потребитель при перезапуске читает топик сначала. Здесь это допустимо из-за маленькой истории и повторяемой операции SET. Для нескольких издателей понадобится координация выдачи строк, а для долгоживущего потребителя — стратегия фиксации смещений.")
    ],
    ("SELECT count(*) AS pending, min(seq) AS oldest\nFROM dispatch WHERE NOT sent;",
     "Число строк показывает размер очереди. Минимальный номер указывает на самое раннее неотправленное событие. Номер сам по себе не измеряет время ожидания.",
     "Если sent=true, можно ли обещать, что заказ уже есть в Redis?",
     "Нет. Подтверждение брокера и успешное применение события потребителем — разные моменты."),
    ("На графике нет ошибок","У клиентов всё открывается, но PostgreSQL работает заметно больше. Что проверить?",
     "Сравни очередь отправки, поток записей в Redis и долю чтений из PostgreSQL. Если очередь пуста, а Redis не обновляется, проверь потребителя и его соединение с кешем."))

exercise("repeat","Потерянный ответ",
    "В pipeline.sh отправь через Nginx два POST на http://127.0.0.1:8080/orders с одинаковым заголовком Idempotency-Key из переменной KEY. Сохрани тела ответов в first.json и retry.json. Проверка сверит ключи, ответы, единственность записи и появление ключа в Redis.",
    "При каждой проверке KEY новый. Для ручного опыта запусти KEY=demo-8 bash pipeline.sh.",
    'Передай curl параметры -X POST, -H "Idempotency-Key: $KEY" и -o для имени файла.',
    "pipeline.sh","# Переменная KEY уже передана.\n",
    """for out in first retry; do
  curl -fsS -X POST -H "Idempotency-Key: $KEY" http://127.0.0.1:8080/orders -o "$out.json"
done""",
    python("""PAUSE.unlink(missing_ok=True)
FAIL.unlink(missing_ok=True)
subprocess.run(["bash","-eu","pipeline.sh"],env={**os.environ,"KEY":key},check=True,timeout=10)
for name,status in [("first",201),("retry",200)]:
    result=json.loads(Path(name+".json").read_text())
    assert result["status"]==status and result["key"]==key,"Проверь повтор и ключ"
    assert result["trace_id"],"Сохрани исходное тело HTTP-ответа"
with psycopg.connect() as db:
    for table in ["booking","dispatch"]:
        assert db.execute("SELECT count(*) FROM "+table+" WHERE id=%s",(key,)).fetchone()==(1,),"Нужна единственная запись"
wait(lambda:order(key)["reason"]=="redis","Не получено событие из Kafka")"""))

exercise("outbox","Покажи накопившиеся события",
    "В answer.sql верни id заказа и seq события для всех ещё не опубликованных строк dispatch. Сортируй по seq от старых к новым. Проверка приостановит отправку и создаст несколько заказов.",
    "Наличие строки в booking говорит о покупке, а состояние доставки хранится в dispatch.",
    "Отбери NOT sent. В SELECT сначала id, затем seq.",
    "answer.sql","-- Очередь издателя\n","SELECT id,seq FROM dispatch WHERE NOT sent ORDER BY seq;",
    python("""FAIL.unlink(missing_ok=True)
PAUSE.touch()
try:
    for i in range(3):assert order(key+str(i),True)["status"]==201
    with psycopg.connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        db.execute("SET LOCAL statement_timeout='2s'")
        want=db.execute("SELECT id,seq FROM dispatch WHERE sent=false ORDER BY seq").fetchall()
        assert len(want)>=3 and db.execute(Path('answer.sql').read_text()).fetchall()==want,"Проверь фильтр и порядок"
finally:PAUSE.unlink(missing_ok=True)"""))


chapter(142,"Измеряем обработчик Go",
    "Инструментируй запрос и преврати накопительный счётчик в скорость.",
    ("Счётчик вырос до 24 000. Это много?",
     "Вчера у сервиса было 20 000 запросов. Сегодня 24 000. Если между измерениями прошло десять секунд, картина одна. Если сутки — совсем другая.",
     "10:00:00   100 запросов\n10:00:10   140 запросов\nСредняя скорость   4 запроса/с",
     "Метрика — число, смысл которого определяют имя, единица измерения и набор меток. Prometheus регулярно читает /metrics и сохраняет измерения во времени.",
     "Какой тип подходит для числа запросов, которые выполняются прямо сейчас?", "Gauge", "Counter",
     "Запросы начинаются и заканчиваются. Значение может как расти, так и уменьшаться."),
    [
    ("Три сигнала обработчика","В checkout.go найди функцию serve. При входе она увеличивает checkout_inflight, а при выходе уменьшает. После выбора статуса добавляет единицу к checkout_requests_total и записывает длительность в checkout_duration_seconds. Счётчик отвечает за количество завершений, gauge — за текущее состояние, гистограмма — за распределение длительностей.",
     "$ curl -s http://127.0.0.1:8088/metrics | grep '^checkout_' | head -25"),
    ("Какие метки оставить","Сочетание имени метрики и всех меток задаёт временной ряд. Два маршрута и пять кодов ответа дают до десяти комбинаций на один экземпляр. Если в route записать полный адрес с номером заказа, число рядов начнёт расти вместе с числом клиентов. Здесь route принимает book или read. Идентификаторы запросов оставляем журналу."),
    ("Кто кого опрашивает","Внутри стенда приложение отдаёт метрики на 8088. Prometheus обращается к нему каждую секунду. Значение up=1 означает успешный сбор. При этом обработчик заказов вполне может возвращать 503. Ряд checkout_dependency_up показывает, смогло ли приложение связаться с PostgreSQL, Redis и Kafka за одну секунду. Даже три единицы не гарантируют успех покупки. Быстрая проверка связи не выполняет бизнес-операцию."),
    ("Почему сначала rate","После перезапуска процесса накопительный счётчик обычно начинается с нуля. rate оценивает скорость роста по нескольким точкам и учитывает сбросы. Сначала вычисли rate отдельно для каждого ряда, затем сложи результаты. Если сначала объединить счётчики разных процессов, сброс одного может скрыться за ростом другого."),
    ("Граница измерения","Таймер в этом проекте заканчивается до записи тела ответа клиенту. Он не включает путь от браузера до Nginx. Поэтому задержка, измеренная k6 снаружи приложения, может быть больше. Сравнивай одинаковые участки пути и одинаковые единицы.")
    ],
    ('sum by (route) (rate(checkout_requests_total[30s]))',
     "В результате будет скорость отдельно для чтения и записи. В первые секунды диапазон может ещё не содержать двух измерений.",
     "На графике после рестарта короткий пробел. Стоит ли заменять его нулём?",
     "Сначала проверь up и количество доступных измерений. Отсутствие наблюдений не доказывает отсутствие запросов."),
    ("Панель стала дорогой","После добавления user_id сервер мониторинга начал потреблять больше памяти. Как сохранить возможность найти конкретный запрос?",
     "Убери неограниченную метку из метрики. Оставь маршрут и статус. Идентификатор ищи в структурированном журнале, оттуда переходи к трассе."))

sig="""package main

import (
    "time"
    "github.com/prometheus/client_golang/prometheus"
)

func Observe(c *prometheus.CounterVec, h *prometheus.HistogramVec, route, code string, elapsed time.Duration) {
"""
exercise("observe","Запиши два измерения",
    "Реализуй Observe в solution.go. За каждый вызов увеличь переданный счётчик с метками route, code на один и передай в гистограмму с меткой route время в секундах. Работа идёт с отдельными инструментами теста. Найди аналогичные строки в serve файла checkout.go.",
    "В тесте длительность меньше секунды, целочисленное деление исказит результат.",
    "У векторов есть WithLabelValues. Для времени используй elapsed.Seconds().",
    "solution.go",sig+"    // Твой код\n}",sig+"""    c.WithLabelValues(route, code).Inc()
    h.WithLabelValues(route).Observe(elapsed.Seconds())
}""","go test -count=1 -timeout=20s solution.go signals_test.go",
    write("signals_test.go",'''package main
import (
    "testing"
    "time"
    "github.com/prometheus/client_golang/prometheus"
)
func TestSignals(t *testing.T) {
    c:=prometheus.NewCounterVec(prometheus.CounterOpts{Name:"completed_total",Help:"count"},[]string{"route","code"})
    h:=prometheus.NewHistogramVec(prometheus.HistogramOpts{Name:"latency_seconds",Help:"duration"},[]string{"route"})
    r:=prometheus.NewRegistry()
    r.MustRegister(c,h)
    Observe(c,h,"read","200",125*time.Millisecond)
    Observe(c,h,"read","200",375*time.Millisecond)
    Observe(c,h,"book","503",2*time.Second)
    families,err:=r.Gather()
    if err!=nil||len(families)!=2 {t.Fatal("Нужны счётчик и гистограмма",err)}
    for _,f:=range families{
        if len(f.Metric)!=2{t.Fatal("Проверь разделение маршрутов")}
        for _,m:=range f.Metric{
            labels:=map[string]string{}
            for _,l:=range m.Label{labels[l.GetName()]=l.GetValue()}
            route:=labels["route"]
            n:=map[string]uint64{"read":2,"book":1}[route]
            if n==0{t.Fatal("Неверная метка",route)}
            if m.Counter!=nil {
                if m.Counter.GetValue()!=float64(n)||labels["code"]!=map[string]string{"read":"200","book":"503"}[route]{t.Fatal("Проверь код и число запросов")}
            } else if m.Histogram.GetSampleCount()!=n||m.Histogram.GetSampleSum()!=map[string]float64{"read":0.5,"book":2}[route]{t.Fatal("Проверь секунды и число наблюдений")}
        }
    }
}'''))


def promcheck(reference,required):
    return python(f"""expr=Path("query.prom").read_text().strip()
assert all(x in expr for x in {required!r}),"Проверь имя ряда, функцию и окно"
wait(lambda:query(RATE),"Пока мало точек")
def values(q):
    rows=request(PROM+"/api/v1/query?"+urllib.parse.urlencode(dict(query=q,time=at)))["data"]["result"]
    return {{tuple(sorted(row["metric"].items())):float(row["value"][1]) for row in rows}}
for i in range(2):
    time.sleep(1.3)
    at=time.time()
    expected=values({reference!r})
    got=values(expr)
    assert got.keys()==expected.keys() and expected and all(math.isclose(got[k],v,rel_tol=1e-6) for k,v in expected.items()),f"Ожидалось {{expected}}, получено {{got}}" """)


speed="sum by (route) (rate(checkout_requests_total[30s]))"
exercise("rate","Запросы в секунду по маршрутам",
    "Напиши в query.prom одно выражение PromQL. Покажи среднюю скорость завершений по checkout_requests_total за 30 секунд. Оставь только метку route. Включи все коды.",
    "Вычисление производится на настоящих данных текущего запуска.",
    "Оберни rate в sum by (route).","query.prom","# PromQL\n",speed,promcheck(speed,["rate(","checkout_requests_total","30s"]))


chapter(143,"Дашборд, по которому можно принять решение",
    "Собери в Grafana трафик, долю ошибок и хвост задержки. Проверь, что у каждой линии понятна единица измерения.",
    ("Среднее время хорошее, но покупатели жалуются",
     "Из ста запросов девяносто прошли за 10 мс, остальные за секунду. Среднее равно 109 мс. Покупатель из последней десятки ждал почти в десять раз дольше среднего.",
     "90 × 10 мс  +  10 × 1000 мс\nСреднее 109 мс     p95 1000 мс",
     "В отсортированном списке из ста наблюдений на позиции 95 стоит секунда. Для этого примера использовали выбор по ближайшему рангу. В Prometheus с гистограммами результат будет оценкой по интервалам.",
     "Можно ли получить общий p95 двух серверов, усреднив их p95?", "Нет", "Да",
     "У серверов могут сильно отличаться число запросов и распределение. Объедини наблюдения по одинаковым границам корзин перед вычислением квантиля."),
    [
    ("Сначала прочитай оси","Открой Grafana. Слева вверху скорость запросов, справа доля серверных ошибок. При 2 ошибках среди 100 запросов доля равна 0,02. Grafana с единицей percentunit отобразит 2%. Если умножить запрос на 100 и ещё раз применить percentunit, получится 200%."),
    ("Что внутри гистограммы","Ряд с окончанием _bucket и меткой le=\"0.1\" считает все наблюдения не дольше 100 мс. Корзины накопительные. Один запрос за 40 мс увеличит и корзину 0,05, и 0,1, и все более широкие. Последняя граница +Inf охватывает все наблюдения. Складывать значения разных le нельзя."),
    ("Собери p95","Для каждой корзины посчитай скорость за 30 секунд. Сложи ряды с одинаковым le, сохранив эту метку. Затем передай результат в histogram_quantile с первым аргументом 0.95. Внутри конечной корзины классической гистограммы Prometheus использует линейную интерполяцию. Если важна граница 250 мс, полезно иметь именно такую корзину."),
    ("Отличай отсутствие данных от нуля","Сразу после запуска дай стенду несколько секунд. При отсутствии запросов отношение ошибок к трафику может стать неопределённым. Панель с нулём в такой ситуации даст ложное ощущение исправности. Посмотри на трафик, up и время последнего измерения."),
    ("Сравни две нагрузки","Запусти k6. Это клиент, который многократно обращается к Nginx. На панели проверь рост числа запросов и посмотри, как сглаживает всплеск окно 30 секунд. В терминале сравни длительность с точки зрения клиента и приложения.",
     "$ /tmp/k6 run --no-usage-report load.js\n$ ./inspect")
    ],
    ('sum(rate(checkout_requests_total{code=~"5.."}[30s]))\n/ sum(rate(checkout_requests_total[30s]))',
     "В числителе скорость ответов с кодами 500–599. В знаменателе все завершения, включая ошибки. При общей агрегации в обеих частях не остаётся меток.",
     "Что произойдёт при исключении ошибок из знаменателя?", "Получится отношение ошибок к успешным запросам. Например, 5 ошибок и 5 успехов дадут 100% вместо 50%."),
    ("Один метод пропал за общей линией","Запись заказов замедлилась, но чтений в сотни раз больше. Как проверить отдельно?",
     "Оставь метки route и le при агрегации корзин. На графике появится отдельный p95 для каждого маршрута. Рядом покажи число запросов к нему."))

quantile='histogram_quantile(0.95, sum by (le) (rate(checkout_duration_seconds_bucket[30s])))'
exercise("latency","Общая задержка p95",
    "В query.prom вычисли p95 длительности по всем маршрутам за 30 секунд в секундах. Используй классическую гистограмму checkout_duration_seconds.",
    "На выходе ожидается один ряд. Сначала объедини корзины, затем вычисли квантиль.",
    "Внутри histogram_quantile используй sum by (le) и rate по _bucket.",
    "query.prom","# p95 в секундах\n",quantile,promcheck(quantile,["histogram_quantile","0.95","_bucket","30s"]))


def board(starter):
    panels=[]
    for i,(name,unit,expr) in enumerate([
        ("RPS","reqps","sum(rate(checkout_requests_total[30s]))"),
        ("5xx","percentunit",'sum(rate(checkout_requests_total{code=~"5.."}[30s])) / sum(rate(checkout_requests_total[30s]))')
    ]):
        panels.append(dict(id=i+1,title=name,type="timeseries",gridPos=dict(x=i*12,y=0,w=12,h=8),
            datasource=dict(type="prometheus",uid="forge-prom"),
            fieldConfig=dict(defaults=dict(unit="short" if starter else unit),overrides=[]),
            targets=[dict(refId="A",expr="" if starter else expr)]))
    return json.dumps(dict(overwrite=True,dashboard=dict(uid="my-checkout",title="My checkout",
        schemaVersion=40,refresh="5s",panels=panels)),indent=2)


exercise("dashboard","Опубликуй свою пару графиков",
    "В board.json заполни expr и unit обеих панелей. RPS показывает общую скорость за 30 секунд в reqps. 5xx — долю ошибок за тот же период в percentunit. Сохрани UID и структуру шаблона. После проверки найди My checkout в Grafana в списке Dashboards.",
    "Для проверки используй формулы из урока с суммированием rate. Основной дашборд останется доступен.",
    "В обеих панелях используй сумму rate по checkout_requests_total. Для числителя доли добавь фильтр по code.",
    "board.json",board(True),board(False),
    python("""import re
doc=json.loads(Path("board.json").read_text())
d=doc["dashboard"]
assert d["uid"]=="my-checkout" and d["title"]=="My checkout" and doc["overwrite"] is True,"Сохрани имя и UID"
assert len(d["panels"])==2,"Нужны обе панели"
for p,name,unit,ref in zip(d["panels"],["RPS","5xx"],["reqps","percentunit"],[RATE,ERRORS]):
    assert p["title"]==name and p["type"]=="timeseries" and p["datasource"]["uid"]=="forge-prom","Проверь источник и тип"
    assert p["fieldConfig"]["defaults"]["unit"]==unit,"Проверь единицу "+name
    expr=p["targets"][0]["expr"]
    assert re.sub(r'\\s+','',expr)==re.sub(r'\\s+','',ref),"Используй запись из теории для "+name
    wait(lambda:query(expr),"Запрос не вернул ряд")
request(GRAFANA+"/api/dashboards/db",doc)
saved=request(GRAFANA+"/api/dashboards/uid/my-checkout")["dashboard"]
assert [p['targets'][0]['expr'] for p in saved['panels']]==[p['targets'][0]['expr'] for p in d['panels']],"Проверь сохранённый документ" """))


chapter(144,"От метрики к конкретному запросу",
    "Свяжи журнал Loki и трассу Jaeger через trace_id. Проверь, как отрабатывает чтение при пустом кеше.",
    ("Почему запрос ушёл в базу?",
     "На графике растёт число чтений из PostgreSQL. Чтобы разобраться в одном из них, нужен конкретный запрос. Для этого у каждого обращения к Checkout есть идентификатор трассы.",
     "График   checkout_reads_total\nЖурнал   reason=postgres\nТрасса   redis.lookup → postgres.fallback",
     "График показывает масштаб, журнал описывает событие, а трасса разбивает одно обращение на участки. Связать их помогают время, маршрут и идентификатор.",
     "Стоит ли добавлять trace_id как метку каждого счётчика?", "Нет", "Да",
     "Почти каждый запрос породит отдельный ряд. В этом проекте идентификатор хранится в JSON журнала и в трассе."),
    [
    ("Один запрос в трёх местах","Отправь запрос по отсутствующему ключу. Сохрани trace_id из тела ответа. Nginx передаёт запрос Go. Приложение пишет структурированное событие в локальный журнал и отправляет его в Loki по HTTP. В реальных системах доставкой часто занимается отдельный сборщик. В стенде очередь логов ограничена, пропуск увеличивает счётчик log_queue.",
     "$ curl -s http://127.0.0.1:8080/orders/not-here | jq .\n$ tail -3 api.log"),
    ("Как читать LogQL","Селектор в фигурных скобках выбирает поток по метке service. Затем стадия json разбирает каждую строку. После неё доступны поля status, reason и trace_id. Фильтруй значения после разбора. Если нужно найти один запрос, добавь условие по его trace_id."),
    ("Как открыть трассу","В Grafana выбери Explore и источник Checkout logs. Выполни запрос из примера. В деталях строки ссылка TraceID ведёт к источнику Checkout traces. Можно также выбрать его вручную и вставить ID. Экспорт OpenTelemetry идёт пакетами, поэтому трасса иногда появляется чуть позже журнала."),
    ("Что такое span","Span описывает одну операцию со временем начала и завершения. Внутри checkout.read сначала ищи redis.lookup. Если записи нет, появится postgres.fallback. Родитель охватывает оба дочерних участка. Сумма всех длительностей завысит итог. Сравни порядок и длину полос внутри одной трассы."),
    ("Чего здесь не видно","Трасса начинается в Go и завершается после HTTP-ответа. Издатель outbox работает независимо. Его время не входит в эту трассу. Чтобы проверить доставку заказа дальше, сопоставь ключ заказа, dispatch и запись Redis. В полном распределённом трейсинге связь через сообщения проектируют отдельно.")
    ],
    ('{service="checkout"} | json | status="404"',
     "Журнал содержит неизвестные ключи. Для пустой выдачи проверь диапазон времени и отправь запрос по отсутствующему ключу.",
     "Почему для двух одинаковых повторных POST видны разные трассы?", "Каждое обращение имеет свою трассу, а бизнес-операция одна. Их связывает одинаковый ключ заказа."),
    ("В журнале есть HTTP 200, а заказ не найден в кеше","Что доказывает поле reason=postgres?",
     "Ответ вернулся из резервного чтения базы. Это не доказывает отказ Redis. Возможны отсутствие ключа, задержка потребителя или ошибка соединения."))

exercise("missing","Найди обращения по отсутствующим ключам",
    "Оставь в query.prom запрос LogQL. Выбери поток checkout по service, разбери JSON и верни только записи со статусом 404. При проверке будут созданы новые запросы.",
    "Отсутствующий заказ также оставляет трассу с обращением к базе.",
    'После селектора используй | json и поле status строкой.',
    "query.prom","# LogQL\n",'{service="checkout"} | json | status="404"',
    python("""FAIL.unlink(missing_ok=True)
expr=Path("query.prom").read_text().strip()
assert 'service' in expr and 'json' in expr and 'status' in expr,"Нужен фильтр после разбора JSON"
start=time.time_ns()
ids={order(key+str(i))["trace_id"] for i in range(2)}
order("demo")
def match():
    q=urllib.parse.urlencode(dict(query=expr,start=start,end=time.time_ns(),limit=500))
    streams=request(LOKI+"/loki/api/v1/query_range?"+q)["data"]["result"]
    lines=[json.loads(line) for s in streams for _,line in s["values"]]
    assert all(x["status"]==404 for x in lines),"В выдаче есть другие статусы"
    return ids<={x["trace_id"] for x in lines}
wait(match,"Не найдены оба обращения 404")"""))

exercise("trace","Достань трассу по идентификатору",
    "Переменная TRACE содержит ID свежего чтения отсутствующего заказа. Сохрани в trace.json полный ответ Jaeger GET /api/traces/<ID> на порту 16686. Учитывай задержку экспорта. Проверка сверит родительский и дочерние участки.",
    "Адрес внутри лаборатории http://127.0.0.1:16686. Выдача должна относиться к текущему ID.",
    "Повтори curl -fsS несколько раз с небольшой паузой, пока jq не увидит непустой массив data.",
    "pipeline.sh","# TRACE передаёт проверка\n",
    """for n in {1..20}; do
  if curl -fsS "http://127.0.0.1:16686/api/traces/$TRACE" -o trace.json && jq -e '.data | length>0' trace.json; then exit 0; fi
  sleep .5
done
exit 1""",
    python("""FAIL.unlink(missing_ok=True)
tid=order(key)["trace_id"]
subprocess.run(["bash","-eu","pipeline.sh"],check=True,env={**os.environ,"TRACE":tid},timeout=18)
trace=json.loads(Path("trace.json").read_text())["data"][0]
assert trace["traceID"]==tid,"Используй выданный TRACE"
spans={s["operationName"]:s for s in trace["spans"]}
parent=spans["checkout.read"]["spanID"]
for name in ["redis.lookup","postgres.fallback"]:
    assert any(r["spanID"]==parent for r in spans[name]["references"]),"Проверь дочерние операции" """))


chapter(145,"Дежурство · заказы возвращают 503",
    "Создай нагрузку, воспроизведи сбой и убедись, что уведомление о восстановлении действительно дошло.",
    ("Ночью пришло сообщение CheckoutErrors",
     "На графике растёт доля ошибок. Сам процесс продолжает работать, а Prometheus успешно читает его метрики. Что важнее для покупателя — запущенный процесс или возможность получить свой заказ?",
     "up = 1     HTTP 503     reason = inventory_timeout",
     "Стенд умеет воспроизводить тайм-аут зависимости внутри Go. Это управляемый сбой. Метрики снимаются с реальных HTTP-запросов, а уведомления уходят в локальный приёмник.",
     "Исчезновение сообщения в чате доказывает восстановление?", "Нет", "Да",
     "Проверь реальный запрос, график и уведомление resolved с идентификатором того же события."),
    [
    ("До инцидента","Сначала измерь обычный режим. В load.js описаны два виртуальных пользователя k6. Они обращаются через Nginx и делают паузы между запросами. Такая модель замедляет отправку при росте задержки. Это не гарантия фиксированной интенсивности. Сравни фактический RPS с желаемым.",
     "$ ./inspect\n$ /tmp/k6 run --no-usage-report load.js"),
    ("Что решает Prometheus","Правило CheckoutErrors проверяется каждую секунду. За последние 10 секунд доля ответов 5xx должна быть выше 20%, а оценка прироста общего счётчика — хотя бы 5. Короткий всплеск попадает в pending. Если условие держится 3 секунды, тревога переходит в firing. Эти короткие интервалы выбраны для занятия. График с окном 30 секунд изменится медленнее."),
    ("Куда приходит сигнал","Prometheus передаёт тревогу в Alertmanager. Он группирует события по alertname и service и отправляет HTTP-запрос в локальный обработчик на 8098. Файл alerts.jsonl содержит полученные уведомления. Для диагностики проверь правило, затем состояние Alertmanager и только потом журнал приёмника.",
     "$ ./incident fail\n$ curl -s http://127.0.0.1:9090/api/v1/alerts | jq .\n$ curl -s http://127.0.0.1:9193/api/v2/alerts | jq .\n$ tail alerts.jsonl"),
    ("Как подтвердить исправление","Дождись firing. Для отказавшего запроса в журнале будет inventory_timeout, а в трассе появится участок inventory.timeout. Убери сбой и проверь ответ. Затем дождись, пока старые ошибки выйдут из окна и придёт resolved. В поле event у пары уведомлений будет одинаковое время начала.",
     "$ ./incident restore\n$ curl -s http://127.0.0.1:8080/orders/demo | jq .\n$ tail alerts.jsonl"),
    ("После смены","Запиши время появления ошибки, долю затронутых запросов, действие и признаки восстановления. Если сервис вообще перестанет отдавать метрики, доля ошибок может исчезнуть. На этот случай действует отдельное правило CheckoutDown для up=0. Оно не обнаружит цель, полностью удалённую из конфигурации сбора.")
    ],
    ('up{job="checkout"} == 0',
     "Этот фильтр выбирает известные Prometheus цели, у которых не прошёл последний сбор. Фоновая нагрузка помогает отличить отсутствие запросов от работающего API.",
     "Почему успешный ответ появился раньше resolved?", "Первые успешные запросы уже обслуживаются, пока окно ещё содержит ошибки. Затем нужно время на вычисление правила и отправку уведомления."),
    ("Ложное спокойствие","Вчера приходили тревоги, сегодня в Grafana виден firing, но в alerts.jsonl ничего нет. Куда смотреть?",
     "Проверь, видит ли Alertmanager тревогу, подходит ли маршрут и отвечает ли приёмник. Уведомление о сбое и доставка этого уведомления — разные участки цепочки."))

load_sample=(ROOT/"load.js").read_text()
exercise("load","Проверь маршрут покупателя",
    "Напиши load.js для k6. Два виртуальных пользователя в течение 10 секунд читают GET /orders/demo через Nginx на 8080. Проверь статус 200 через check. Между обращениями делай паузу 0,25 секунды. Установи порог http_req_failed ниже 5%.",
    "Проверка смотрит на сводку k6 и журнал Nginx. Перед запуском убери учебный сбой.",
    'Используй export const options с vus, duration и thresholds. Для паузы вызови sleep(0.25).',
    "load.js",'''import http from "k6/http";
import {check, sleep} from "k6";
export const options = {vus:2, duration:"10s"};
export default function(){
  // GET, проверка и пауза
}
''',load_sample,
    python("""FAIL.unlink(missing_ok=True)
log=Path("access.log")
offset=log.stat().st_size
start=time.monotonic()
subprocess.run(["/tmp/k6","run","--no-usage-report","--quiet","--summary-export=/tmp/load-summary.json","load.js"],check=True,timeout=25)
elapsed=time.monotonic()-start
m=json.loads(Path('/tmp/load-summary.json').read_text())["metrics"]
assert 9<=elapsed and m["vus_max"]["max"]==2,"Проверь длительность и число пользователей"
count=m['http_reqs']['count']
assert 42<=count<=88,"Ожидалось около 80 запросов с паузой четверть секунды"
assert m.get("checks",{}).get("passes",0)>=count and not m["checks"]["fails"],"Нужна успешная проверка каждого ответа"
assert "rate<0.05" in [s.replace(' ','') for s in m["http_req_failed"].get("thresholds",{})],"Нужен порог доли ошибок"
with log.open('rb') as f:
    f.seek(offset)
    assert f.read().count(b'GET /orders/demo HTTP/')>=count,"Обратись к Nginx, а не напрямую к Go" """))

exercise("recover","Доведи тревогу до resolved",
    "В pipeline.sh сними отказ командой ./incident restore и сохрани успешный ответ GET /orders/demo через Nginx в restored.json. При проверке стенд сам вызовет 503 и дождётся firing перед запуском твоего скрипта. После него проверит реальный ответ и парное уведомление resolved. Это займёт до минуты.",
    "Вручную воспроизведи сбой из теории перед проверкой. Автоматический отказ ограничен 90 секундами.",
    "Выполни ./incident restore, затем curl -fsS с параметром -o restored.json.",
    "pipeline.sh","# Стенд уже получил firing\n",
    """./incident restore
curl -fsS http://127.0.0.1:8080/orders/demo -o restored.json""",
    python("""def notices():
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
    Path("restored.json").unlink(missing_ok=True)
    subprocess.run(["bash","-eu","pipeline.sh"],check=True,timeout=12)
    restored=json.loads(Path("restored.json").read_text())
    assert restored["status"]==200 and restored["key"]=="demo" and order("demo")["status"]==200,"Сервис всё ещё недоступен"
    wait(lambda:any(n["event"]==event and n["state"]=="resolved" for n in notices()),"Не получен resolved для текущего инцидента",32)
finally:FAIL.unlink(missing_ok=True)"""),setup="python3 lab.py fail")
