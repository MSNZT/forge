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
    ("Одна запись могла потеряться","Покупатель нажал «Оформить». База сохранила заказ, но процесс завершился до отправки в Kafka. Откуда после перезапуска узнать, что ещё надо отправить? В функции book обе записи появляются в одной транзакции. В booking лежит заказ, в dispatch — обещание опубликовать его. Такую таблицу называют outbox. Поле id связывает их, seq задаёт порядок обработки, sent показывает отметку издателя."),
    ("Где возможен повтор","Если клиент потерял ответ, повтори POST с тем же Idempotency-Key. Первая запись даёт 201 и created. При повторе конфликт по ключу даёт 200 и replay. Второй строки dispatch не появится. Другая возможность повтора возникает между подтверждением Kafka и обновлением sent. Здесь повторный SET одного значения в Redis безопасен. Если бы обработчик прибавлял сумму к балансу, ему понадобился бы отдельный учёт уже обработанных событий."),
    ("Как заметить отставание","Поставь издателя на паузу и создай заказ с новым ключом. Пока событие ждёт отправки, GET вернёт 200 с reason=postgres. После restore дождись доставки и повтори GET. Ожидается reason=redis. Если после restore снова видишь postgres, повтори только последний GET через несколько секунд. Для нового опыта используй новый ключ. Ранее заполненный кеш скроет отставание. На фоне клиент тоже создаёт заказы, поэтому в очереди могут быть и другие строки.",
     "$ key=demo-$(date +%s%N)\n$ ./incident pause\n$ curl -s -X POST -H \"Idempotency-Key: $key\" http://127.0.0.1:8080/orders\n$ curl -s http://127.0.0.1:8080/orders/$key\n$ ./incident restore\n$ curl -s http://127.0.0.1:8080/orders/$key"),
    ("Границы модели","В стенде один брокер, одна партиция и один издатель. Потребитель при перезапуске читает топик сначала. Здесь это допустимо из-за маленькой истории и повторяемой операции SET. Для нескольких издателей понадобится координация выдачи строк, а для долгоживущего потребителя — стратегия фиксации смещений.")
    ],
    ("SELECT count(*) AS pending, min(seq) AS oldest\nFROM dispatch WHERE NOT sent;",
     "Число строк показывает размер очереди. Минимальный номер указывает на самое раннее неотправленное событие. Номер сам по себе не измеряет время ожидания.",
     "Если sent=true, можно ли обещать, что заказ уже есть в Redis?",
     "Нет. Подтверждение брокера и успешное применение события потребителем — разные моменты."),
    ("На графике нет ошибок","У клиентов всё открывается, но PostgreSQL работает заметно больше. Что проверить?",
     "Сравни очередь отправки, поток записей в Redis и долю чтений из PostgreSQL. Если очередь пуста, а Redis не обновляется, проверь потребителя и его соединение с кешем."))

exercise("repeat","Потерянный ответ",
    "В pipeline.sh отправь через Nginx два POST на http://127.0.0.1:8080/orders. Для обоих передай Idempotency-Key из переменной KEY. Сохрани полные тела ответов в first.json и retry.json соответственно. Не редактируй базу или кэш вручную.\nПример\nKEY=demo-8 при новом ключе → первый статус 201, повтор 200, один заказ и одна запись dispatch. Ключ key одинаковый, а trace_id у каждого запроса свой.",
    "При каждой проверке KEY новый. Для ручного опыта запусти KEY=demo-8 bash pipeline.sh.",
    'Передай curl параметры -X POST, -H "Idempotency-Key: $KEY" и -o для имени файла.',
    "pipeline.sh","# Переменная KEY уже передана.\n",
    """for out in first retry; do
  curl -fsS -X POST -H "Idempotency-Key: $KEY" http://127.0.0.1:8080/orders -o "$out.json"
done""",
    python("""PAUSE.unlink(missing_ok=True)
FAIL.unlink(missing_ok=True)
subprocess.run(["bash","-eu","pipeline.sh"],env={**os.environ,"KEY":key},check=True,timeout=10)
traces=set()
for name,status in [("first",201),("retry",200)]:
    result=json.loads(Path(name+".json").read_text())
    assert result["status"]==status and result["key"]==key,"Проверь повтор и ключ"
    assert result["trace_id"],"Сохрани исходное тело HTTP-ответа"
    traces.add(result["trace_id"])
assert len(traces)==2,"Нужны два самостоятельных запроса с одним ключом"
with psycopg.connect() as db:
    for table in ["booking","dispatch"]:
        assert db.execute("SELECT count(*) FROM "+table+" WHERE id=%s",(key,)).fetchone()==(1,),"Нужна единственная запись"
wait(lambda:order(key)["reason"]=="redis","Не получено событие из Kafka")"""))

exercise("outbox","Покажи накопившиеся события",
    "В answer.sql напиши один запрос чтения таблицы dispatch. Верни сначала id заказа, затем seq события для всех строк, которые ещё не опубликованы. Сортируй по seq по возрастанию. Во время проверки отправка приостанавливается.\nПример\nДля строк a с seq 1 и sent=true, b с seq 2 и sent=false, c с seq 3 и sent=false результат → (b, 2), (c, 3).",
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
    ("Какие метки оставить","Открой checkout.go. Для счётчика запросов важны две метки в порядке route, code. Для гистограммы достаточно route. Сравни чтение и запись одного заказа. Получатся разные серии read и book. Вызов WithLabelValues выбирает ряд, Inc добавляет событие, Observe принимает измерение. Передай 75 мс как 0,075 секунды. Передача целых миллисекунд преувеличит задержку в тысячу раз. Номер заказа оставь в журнале. Два маршрута и пять кодов уже дают десять комбинаций на экземпляр."),
    ("Кто кого опрашивает","Внутри стенда приложение отдаёт метрики на 8088. Prometheus обращается к нему каждую секунду. Значение up=1 означает успешный сбор. При этом обработчик заказов вполне может возвращать 503. Ряд checkout_dependency_up показывает, смогло ли приложение связаться с PostgreSQL, Redis и Kafka за одну секунду. Даже три единицы не гарантируют успех покупки. Быстрая проверка связи не выполняет бизнес-операцию."),
    ("Почему сначала rate","Допустим, за полминуты число успешных чтений выросло с 80 до 140, а число ошибок чтения с 1 до 4. Без сбросов при равномерной нагрузке это примерно 2 и 0,1 завершения в секунду. Для всего маршрута получим 2,1. Функция rate оценивает скорость по точкам окна и учитывает сброс счётчика. Сначала вычисляй её для каждой серии. Если начать со сложения, рост одной серии может скрыть перезапуск другой."),
    ("Граница измерения","Таймер в этом проекте заканчивается до записи тела ответа клиенту. Он не включает путь от браузера до Nginx. Поэтому задержка, измеренная k6 снаружи приложения, может быть больше. Сравнивай одинаковые участки пути и одинаковые единицы.")
    ],
    ('sum by (code) (rate(checkout_requests_total[30s]))',
     "Здесь объединены разные маршруты с одинаковым статусом. Для ответа на вопрос о скорости чтения и записи поменяй признак группировки. В начале эксперимента для rate нужны хотя бы две точки.",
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
    "В solution.go реализуй Observe. За каждый вызов увеличь переданный счётчик c на один с метками route и code в таком порядке. Передай в гистограмму h с единственной меткой route одно наблюдение elapsed в секундах. Работа идёт с отдельными инструментами проверки. Изменять checkout.go не нужно.\nПример\nВызов для read, 200, 125 мс → счётчик read/200 вырос на 1, гистограмма read получила 0,125 секунды.",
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
    "В query.prom оставь одно выражение PromQL. Для каждого route вычисли среднее число завершённых запросов в секунду за последние 30 секунд по checkout_requests_total. Объедини коды и все метки кроме route. Используй rate на исходных рядах.\nПример\nЕсли read даёт 8 успешных и 2 неуспешных запроса в секунду, для route=read нужен один ряд со значением 10.",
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
    ("Собери p95","Из ста запросов 90 заняли до 0,1 с включительно, 98 уложились в 0,25 с. Нужный ранг 95 попал между этими границами. Из восьми запросов этой группы нам нужен пятый. При линейной интерполяции оценка равна 0,1 + (0,25 − 0,1) × 5 / 8 ≈ 0,194 с. Это оценка по корзинам. Исходные длительности каждого запроса в них уже не видны."),
    ("Как сохранить границы корзин","Для общей задержки возьми checkout_duration_seconds_bucket, посчитай rate за 30 секунд для каждого ряда и объедини их через sum by (le). Теперь histogram_quantile с первым аргументом 0.95 сможет найти границы корзины. Если оставить также route, получишь отдельную оценку для каждого маршрута. При пустых корзинах сначала проверь трафик и up. Подстановка нуля превратит отсутствие измерений в обещание мгновенного ответа."),
    ("Сравни две нагрузки","На готовом дашборде запомни обычную скорость обращений. Запусти k6. Два клиента добавят короткую нагрузку на Nginx. Окно графика длиннее самого запуска, поэтому всплеск будет сглажен. В board.json у каждой панели заполни targets[0].expr и fieldConfig.defaults.unit. После публикации сравни My checkout с исходной панелью на одном диапазоне времени.",
     "$ /tmp/k6 run --no-usage-report load.js\n$ ./inspect")
    ],
    ('sum(rate(checkout_requests_total{code=~"5.."}[30s]))\n/ sum(rate(checkout_requests_total[30s]))',
     "В числителе скорость ответов с кодами 500–599. В знаменателе все завершения, включая ошибки. При общей агрегации в обеих частях не остаётся меток.",
     "Что произойдёт при исключении ошибок из знаменателя?", "Получится отношение ошибок к успешным запросам. Например, 5 ошибок и 5 успехов дадут 100% вместо 50%."),
    ("Один метод пропал за общей линией","Запись заказов замедлилась, но чтений в сотни раз больше. Как проверить отдельно?",
     "Оставь метки route и le при агрегации корзин. На графике появится отдельный p95 для каждого маршрута. Рядом покажи число запросов к нему."))

quantile='histogram_quantile(0.95, sum by (le) (rate(checkout_duration_seconds_bucket[30s])))'
exercise("latency","Общая задержка p95",
    "В query.prom вычисли общую p95 длительности в секундах по классической гистограмме checkout_duration_seconds за 30 секунд. Объедини корзины всех маршрутов по le, затем используй histogram_quantile с 0.95. Нужен один ряд.\nПример\nДля read и book вместе возвращается одна оценка в секундах. Значение 0.24 соответствует 240 мс.",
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
    "В board.json заполни expr и unit двух панелей шаблона My checkout. В RPS нужна общая скорость запросов за 30 секунд в reqps. В 5xx нужна доля ошибок за те же 30 секунд в percentunit. Используй формулы из теории. Сохрани uid, источник, заголовки и порядок панелей. Документ отправит проверка.\nПример\nПри 40 запросах в секунду и 2 ошибках в секунду первый запрос возвращает 40, второй 0.05. Grafana покажет 5 %.",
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
    ("Как открыть трассу","В Grafana выбери Explore и источник Checkout logs. Введи запрос из примера. Найди строку по trace_id из ответа. В общем потоке api.log могут уже появиться фоновые запросы, поэтому последние три строки не всегда содержат твою. Ссылка TraceID ведёт к источнику Checkout traces. Можно перейти туда вручную и вставить ID. В Jaeger проверь сначала traceID, затем имена всех операций из spans. OpenTelemetry отправляет данные пакетами. Пока экспорт продолжается, даже непустой массив data ещё не гарантирует полную трассу."),
    ("Что такое span","В запросе по отсутствующему ключу сначала закончился redis.lookup, затем начался postgres.fallback. Они выполняются последовательно. У обоих в references должен стоять spanID родителя checkout.read. Посмотри, как read передаёт исходный ctx в оба вызова Start. Если для второй операции использовать контекст первой, на диаграмме база окажется внутри уже завершённого обращения к Redis. При попадании в кеш второго участка вообще нет."),
    ("Чего здесь не видно","Трасса начинается в Go и завершается после HTTP-ответа. Издатель outbox работает независимо. Его время не входит в эту трассу. Чтобы проверить доставку заказа дальше, сопоставь ключ заказа, dispatch и запись Redis. В полном распределённом трейсинге связь через сообщения проектируют отдельно.")
    ],
    ('{service="checkout"} | json | reason="missing"',
     "Этот запрос ищет конкретную причину. В задании нужны все ответы с указанным статусом независимо от причины. При пустой выдаче проверь диапазон времени и отправь запрос по отсутствующему ключу.",
     "Почему для двух одинаковых повторных POST видны разные трассы?", "Каждое обращение имеет свою трассу, а бизнес-операция одна. Их связывает одинаковый ключ заказа."),
    ("В журнале есть HTTP 200, а заказ не найден в кеше","Что доказывает поле reason=postgres?",
     "Ответ вернулся из резервного чтения базы. Это не доказывает отказ Redis. Возможны отсутствие ключа, задержка потребителя или ошибка соединения."))

exercise("missing","Найди обращения по отсутствующим ключам",
    "В query.prom оставь один запрос LogQL. Выбери поток с меткой service = checkout. Разбери строки как JSON и отфильтруй поле status со значением 404. Верни сами строки журнала, без подсчёта. Проверка создаст новые запросы.\nПример\nВ строке status равен 200, но в key встречается 404 → исключить. Строку со status = 404 сохранить.",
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
    "В pipeline.sh по переданному TRACE загрузи полный JSON ответа GET http://127.0.0.1:16686/api/traces/<ID> в trace.json. Дождись появления всех трёх операций нужной трассы с ограниченным числом повторов. Не заменяй исходный ответ извлечённым массивом spans.\nПример\nДля отсутствующего заказа родитель checkout.read имеет две дочерние операции redis.lookup и postgres.fallback.",
    "Адрес внутри лаборатории http://127.0.0.1:16686. Выдача должна относиться к текущему ID.",
    "Ограничь число попыток. Между чтениями делай паузу. В data[0].spans дождись всех трёх имён операций.",
    "pipeline.sh","# TRACE передаёт проверка\n",
    """for n in {1..20}; do
  if curl -fsS "http://127.0.0.1:16686/api/traces/$TRACE" -o trace.json &&
     jq -e --arg tid "$TRACE" '.data[0] | .traceID == $tid and
       ((["checkout.read","redis.lookup","postgres.fallback"] - [.spans[]?.operationName]) | length == 0)' trace.json
  then exit 0; fi
  sleep .5
done
exit 1""",
    python("""FAIL.unlink(missing_ok=True)
tid=order(key)["trace_id"]
subprocess.run(["bash","-eu","pipeline.sh"],check=True,env={**os.environ,"TRACE":tid},timeout=18)
trace=json.loads(Path("trace.json").read_text())["data"][0]
assert trace["traceID"]==tid,"Используй выданный TRACE"
spans={s["operationName"]:s for s in trace["spans"]}
assert {"checkout.read","redis.lookup","postgres.fallback"} <= spans.keys(),"Трасса неполная. Дождись всех трёх операций"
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
    ("До инцидента","В задаче про восстановление отказ включается при старте максимум на 90 секунд. Верни обычный режим через ./incident restore, затем посмотри на ответ ./inspect и долю ошибок. Ошибки за последние 30 секунд не исчезают при восстановлении. В задаче про нагрузку load.js — твоя заготовка. Заполни её перед запуском. Два пользователя делают паузы по четверти секунды после получения ответа. Если сервер отвечает медленнее, они отправляют меньше запросов. Посмотри на фактическое число запросов и строки в access.log.",
     "$ ./inspect\n$ /tmp/k6 run --no-usage-report load.js"),
    ("Как воспроизвести отказ","Команда fail временно меняет поведение обработчика. В ответе ищи причину inventory_timeout. Если сейчас запустить k6, неуспешный код выхода ожидаем. Повторять fail для наблюдения не нужно.",
     "$ ./incident fail\n$ curl -si http://127.0.0.1:8080/orders/demo"),
    ("Что решает Prometheus","Раз в секунду правило CheckoutErrors оценивает последние 10 секунд. Требуются одновременно доля 5xx строго выше 20% и оценка прироста общего счётчика хотя бы на пять запросов. Представь ровно 10 запросов. Две ошибки дают ровно 20% и не проходят порог. Три уже проходят. При первом выполнении условия виден pending. Если оно сохраняется на каждой проверке в течение трёх секунд, состояние станет firing. График в Grafana использует другое окно, 30 секунд."),
    ("Куда приходит сигнал","Внутри обработчика на 140 мс задерживается операция inventory.timeout, затем приходит 503. При этом сбор метрик продолжается. Через несколько секунд повтори только команды чтения. Новый вызов fail продлит сбой. На 9090 видно решение правила Prometheus, на 9193 — сигналы, которые получил Alertmanager. Он группирует их по alertname и service и вызывает /notify на порту 8098. Строка в alerts.jsonl подтверждает, что локальный приёмник получил уведомление.",
     "$ curl -s http://127.0.0.1:9090/api/v1/alerts | jq .\n$ curl -s http://127.0.0.1:9193/api/v2/alerts | jq .\n$ tail alerts.jsonl"),
    ("Как подтвердить исправление","Дождись записи firing для CheckoutErrors. Найди запрос с reason=inventory_timeout в журнале и посмотри его трассу. Восстанови сервис и проверь ответ для demo. HTTP 200 и запись resolved могут появиться в разные секунды. Сравни поля name и event в двух строках alerts.jsonl. Поле event хранит время начала одной тревоги. Если оно различается, уведомление о восстановлении относится к другому случаю.",
     "$ ./incident restore\n$ curl -s http://127.0.0.1:8080/orders/demo | jq .\n$ tail alerts.jsonl"),
    ("После смены","Запиши время появления ошибки, долю затронутых запросов, действие и признаки восстановления. Если сервис вообще перестанет отдавать метрики, доля ошибок может исчезнуть. На этот случай действует отдельное правило CheckoutDown для up=0. Оно не обнаружит цель, полностью удалённую из конфигурации сбора.")
    ],
    ('up{job="checkout"} == 0',
     "Этот фильтр выбирает известные Prometheus цели, у которых не прошёл последний сбор. Фоновая нагрузка помогает отличить отсутствие запросов от работающего API.",
     "Почему успешный ответ появился раньше resolved?", "Первые успешные запросы уже обслуживаются, пока окно ещё содержит ошибки. Затем нужно время на вычисление правила и отправку уведомления."),
    ("Ложное спокойствие","Вчера приходили тревоги, сегодня Prometheus показывает firing, но в alerts.jsonl ничего нет. Куда смотреть?",
     "Проверь, видит ли Alertmanager тревогу, подходит ли маршрут и отвечает ли приёмник. Уведомление о сбое и доставка этого уведомления — разные участки цепочки."))

load_sample=(ROOT/"load.js").read_text()
exercise("load","Проверь маршрут покупателя",
    "В load.js настрой k6 на двух пользователей на 10 секунд. В каждой итерации отправь один GET http://127.0.0.1:8080/orders/demo через Nginx, проверь HTTP 200 через check и сделай паузу 0,25 секунды. Для http_req_failed укажи порог rate<0.05.\nПример\nПри быстрых ответах получится около 80 запросов. Проверка допускает от 42 до 88 и сопоставляет число с журналом Nginx.",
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
    "В pipeline.sh сними отказ через ./incident restore и сохрани полное успешное тело GET http://127.0.0.1:8080/orders/demo в restored.json. Проверка сама вызовет отказ 503 и дождётся firing перед запуском файла. После восстановления она сверит свежий ответ и уведомление resolved того же инцидента. Не изменяй правила оповещений.\nПример\nВ restored.json поля key = demo и status = 200. Сначала восстанавливается HTTP, затем закрывается тревога.",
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


# Independent entry and exam assessments for Checkout 141-145.
_by_id = {m["id"]: m for m in modules}


def _assess(lesson_id, slug, title, goal, note, hint, file, starter, answer, check, setup=""):
    target = _by_id[str(lesson_id)]
    task(slug, title, goal, note, hint, answer, "set -eu\n" + check,
         setup=setup, file=file, starter=starter, lesson=target)


_assess(141, "entry", "Новый заказ и чтение",
    "В pipeline.sh отправь POST на http://127.0.0.1:8080/orders с ключом из переменной KEY и сохрани полное тело ответа в created.json. Затем выполни GET http://127.0.0.1:8080/orders/$KEY и сохрани полное тело в fetched.json. Не меняй базу или кеш вручную.\nПример\nПервый ответ имеет status=201 и key=KEY, чтение — status=200 и тот же key; в booking одна строка.",
    "Используй один и тот же KEY для POST и GET; проверка ждёт появления ключа в Redis.",
    "Сохраняй ответы через curl -o. Для POST передай заголовок Idempotency-Key.",
    "pipeline.sh", "# Переменная KEY уже передана.\n",
    """curl -fsS -X POST -H "Idempotency-Key: $KEY" http://127.0.0.1:8080/orders -o created.json
curl -fsS "http://127.0.0.1:8080/orders/$KEY" -o fetched.json""",
    python("""PAUSE.unlink(missing_ok=True)
FAIL.unlink(missing_ok=True)
subprocess.run(["bash","-eu","pipeline.sh"],env={**os.environ,"KEY":key},check=True,timeout=12)
created=json.loads(Path("created.json").read_text())
fetched=json.loads(Path("fetched.json").read_text())
assert created["status"]==201 and created["key"]==key,"Проверь POST и ключ"
assert fetched["status"]==200 and fetched["key"]==key,"Проверь GET по ключу"
with psycopg.connect() as db:
    assert db.execute("SELECT count(*) FROM booking WHERE id=%s",(key,)).fetchone()==(1,)
wait(lambda:order(key)["reason"]=="redis","Заказ не появился в кеше")"""))

_assess(141, "exam", "Счётчики outbox",
    "В answer.sql напиши один запрос чтения таблицы dispatch. Верни одну строку с двумя числами: общее число строк и число строк с sent=true. Во время проверки отправка приостанавливается и создаются новые заказы.\nПример\nДля двух неотправленных и одной отправленной строки результат — (3, 1).",
    "FILTER считает только строки с sent=true, не убирая остальные из общего числа.",
    "SELECT count(*), count(*) FILTER (WHERE sent) FROM dispatch;",
    "answer.sql", "-- Сводка outbox\n",
    "SELECT count(*), count(*) FILTER (WHERE sent) FROM dispatch;",
    python("""FAIL.unlink(missing_ok=True)
PAUSE.touch()
try:
    for i in range(2): assert order(key+str(i),True)["status"]==201
    with psycopg.connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        db.execute("SET LOCAL statement_timeout='2s'")
        want=db.execute("SELECT count(*), count(*) FILTER (WHERE sent) FROM dispatch").fetchall()
        assert len(want)==1
        got=db.execute(Path('answer.sql').read_text()).fetchall()
        assert got==want,f"Ожидалось {want}, получено {got}"
finally:PAUSE.unlink(missing_ok=True)"""))

_assess(142, "entry", "Успешный ответ счётчика",
    "В solution.go реализуй Record(c *prometheus.CounterVec, route string). Функция должна увеличить счётчик c на единицу с метками route и кодом 200. Заголовок package main и импорт prometheus уже есть в шаблоне. Проверка запускает Go-тест с собственным счётчиком.\nПример\nВызовы Record(c,\"read\"), Record(c,\"read\"), Record(c,\"book\") дают read=2 и book=1, code=200.",
    "Метки передаются через WithLabelValues в том же порядке, что заданы в векторе.",
    "c.WithLabelValues(route, \"200\").Inc()",
    "solution.go", '''package main

import "github.com/prometheus/client_golang/prometheus"

func Record(c *prometheus.CounterVec, route string) {
    // Реализуй функцию
}
''',
    '''package main

import "github.com/prometheus/client_golang/prometheus"

func Record(c *prometheus.CounterVec, route string) {
    c.WithLabelValues(route, "200").Inc()
}
''',
    "go test -count=1 -timeout=20s solution.go record_test.go",
    write("record_test.go", '''package main

import (
    "testing"
    "github.com/prometheus/client_golang/prometheus"
)

func TestRecord(t *testing.T) {
    c := prometheus.NewCounterVec(prometheus.CounterOpts{Name: "probe_total", Help: "probe"}, []string{"route", "code"})
    r := prometheus.NewRegistry()
    r.MustRegister(c)
    Record(c, "read")
    Record(c, "read")
    Record(c, "book")
    fams, err := r.Gather()
    if err != nil || len(fams) != 1 { t.Fatal("Нужна одна метрика", err) }
    got := map[string]float64{}
    for _, m := range fams[0].Metric {
        labels := map[string]string{}
        for _, l := range m.Label { labels[l.GetName()] = l.GetValue() }
        if labels["code"] != "200" { t.Fatal("Ожидался код 200", labels) }
        got[labels["route"]] = m.Counter.GetValue()
    }
    if got["read"] != 2 || got["book"] != 1 { t.Fatal("Неверные значения", got) }
}'''))

_total_rate = "sum(rate(checkout_requests_total[30s]))"
_assess(142, "exam", "Общая скорость запросов",
    "В query.prom оставь одно выражение PromQL. Вычисли среднее число всех завершённых запросов в секунду за последние 30 секунд по счётчику checkout_requests_total без группировки по маршрутам и кодам. Верни один ряд.\nПример\nЕсли все маршруты вместе дают 12 запросов в секунду, результат равен 12.",
    "Сначала rate по каждой исходной серии, затем sum без группировки.",
    "Оберни rate(checkout_requests_total[30s]) в sum.",
    "query.prom", "# Общая скорость\n", _total_rate,
    promcheck(_total_rate, ["rate(", "checkout_requests_total", "30s"]))

_p95_route = 'histogram_quantile(0.95, sum by (le, route) (rate(checkout_duration_seconds_bucket[30s])))'
_assess(143, "entry", "p95 по маршрутам",
    "В query.prom вычисли p95 длительности отдельно для каждого route по гистограмме checkout_duration_seconds за 30 секунд. Сохрани в группировке и le, и route. Верни ряд для каждого маршрута в секундах.\nПример\nread и book получают по одному ряду с собственной оценкой p95.",
    "histogram_quantile требует группировки по le; добавляй route вторым ключом.",
    "sum by (le, route) (... _bucket[30s]) внутри histogram_quantile(0.95, ...)",
    "query.prom", "# p95 по маршрутам\n", _p95_route,
    promcheck(_p95_route, ["histogram_quantile", "0.95", "route", "_bucket", "30s"]))

def _audit_board(starter):
    panels = []
    rows = [
        ("RPS by route", "reqps", "sum by (route) (rate(checkout_requests_total[30s]))"),
        ("5xx share", "percentunit", 'sum(rate(checkout_requests_total{code=~"5.."}[30s])) / sum(rate(checkout_requests_total[30s]))'),
    ]
    for i, (name, unit, expr) in enumerate(rows):
        panels.append(dict(id=i+1, title=name, type="timeseries", gridPos=dict(x=i*12, y=0, w=12, h=8),
            datasource=dict(type="prometheus", uid="forge-prom"),
            fieldConfig=dict(defaults=dict(unit="short" if starter else unit), overrides=[]),
            targets=[dict(refId="A", expr="" if starter else expr)]))
    return json.dumps(dict(overwrite=True, dashboard=dict(uid="audit-checkout", title="Audit checkout",
        schemaVersion=40, refresh="5s", panels=panels)), indent=2)

_assess(143, "exam", "Дашборд с разбивкой по маршрутам",
    "В board.json заполни два графика шаблона Audit checkout. Первая панель RPS by route должна показывать скорость запросов по метке route за 30 секунд в reqps. Вторая 5xx share — общую долю ошибок 5xx за 30 секунд в percentunit. Сохрани uid, источник и порядок панелей. Документ отправит проверка.\nПример\nПанель RPS by route возвращает отдельные ряды для read и book; 5xx share возвращает один ряд.",
    "В первой панели группируй rate по route. Во второй используй формулы ошибок из урока.",
    "RPS: sum by (route) (rate(checkout_requests_total[30s])). 5xx share: сумма rate с code=~\"5..\" делится на общую сумму rate.",
    "board.json", _audit_board(True), _audit_board(False),
    python("""import re
doc=json.loads(Path("board.json").read_text())
d=doc["dashboard"]
assert d["uid"]=="audit-checkout" and d["title"]=="Audit checkout" and doc["overwrite"] is True,"Сохрани имя и UID"
assert len(d["panels"])==2,"Нужны обе панели"
R1="sum by (route) (rate(checkout_requests_total[30s]))"
R2='sum(rate(checkout_requests_total{code=~"5.."}[30s])) / sum(rate(checkout_requests_total[30s]))'
for p,name,unit,ref in zip(d["panels"],["RPS by route","5xx share"],["reqps","percentunit"],[R1,R2]):
    assert p["title"]==name and p["type"]=="timeseries" and p["datasource"]["uid"]=="forge-prom","Проверь панель "+name
    assert p["fieldConfig"]["defaults"]["unit"]==unit,"Проверь единицу "+name
    assert re.sub(r'\\s+','',p["targets"][0]["expr"])==re.sub(r'\\s+','',ref),"Проверь выражение "+name
request(GRAFANA+"/api/dashboards/db",doc)
saved=request(GRAFANA+"/api/dashboards/uid/audit-checkout")["dashboard"]
assert [p["targets"][0]["expr"] for p in saved["panels"]]==[p["targets"][0]["expr"] for p in d["panels"]],"Проверь сохранённый документ" """))

_assess(144, "entry", "Успешные обращения в Loki",
    "В query.prom оставь один запрос LogQL. Выбери поток с меткой service = checkout, разбери строки как JSON и оставь только записи с полем status равным 200. Верни сами строки журнала, без подсчёта. Проверка создаст новые обращения.\nПример\nСтрока со status 404 исключается, строка со status 200 остаётся.",
    "Селектор потока, затем | json и фильтр по status.",
    '{service="checkout"} | json | status="200"',
    "query.prom", "# LogQL\n", '{service="checkout"} | json | status="200"',
    python("""FAIL.unlink(missing_ok=True)
expr=Path("query.prom").read_text().strip()
assert "service" in expr and "json" in expr and "status" in expr,"Нужен фильтр после разбора JSON"
start=time.time_ns()
ids={order("demo")["trace_id"] for _ in range(2)}
def match():
    q=urllib.parse.urlencode(dict(query=expr,start=start,end=time.time_ns(),limit=500))
    streams=request(LOKI+"/loki/api/v1/query_range?"+q)["data"]["result"]
    lines=[json.loads(line) for s in streams for _,line in s["values"]]
    assert all(x["status"]==200 for x in lines),"В выдаче есть другие статусы"
    return ids<={x["trace_id"] for x in lines}
wait(match,"Не найдены оба обращения 200")"""))

_assess(144, "exam", "Трасса обращения к каталогу",
    "В pipeline.sh по переданному TRACE загрузи полный JSON ответа GET http://127.0.0.1:16686/api/traces/<ID> в trace.json. Дождись появления операций checkout.read и redis.lookup для этой трассы. Не сохраняй вместо полного ответа только массив spans.\nПример\nДля отсутствующего заказа в spans есть checkout.read и redis.lookup; traceID совпадает с TRACE.",
    "Повторяй запрос с паузой до появления нужных операций, затем сохраняй ответ.",
    "Используй curl и jq в цикле с sleep .5; проверь .data[0].traceID.",
    "pipeline.sh", "# TRACE передаёт проверка\n",
    """for n in {1..20}; do
  if curl -fsS "http://127.0.0.1:16686/api/traces/$TRACE" -o trace.json &&
     jq -e --arg tid "$TRACE" '.data[0] | .traceID == $tid and
       ((["checkout.read","redis.lookup"] - [.spans[]?.operationName]) | length == 0)' trace.json
  then exit 0; fi
  sleep .5
done
exit 1""",
    python("""FAIL.unlink(missing_ok=True)
tid=order(key)["trace_id"]
subprocess.run(["bash","-eu","pipeline.sh"],check=True,env={**os.environ,"TRACE":tid},timeout=18)
data=json.loads(Path("trace.json").read_text())
assert isinstance(data,dict) and data.get("data"),"Нужен полный ответ Jaeger"
trace=data["data"][0]
assert trace["traceID"]==tid,"Используй выданный TRACE"
names={s["operationName"] for s in trace["spans"]}
assert {"checkout.read","redis.lookup"} <= names,"Не хватает операций трассы" """))

_assess(145, "entry", "Четыре успешных запроса k6",
    "В load.js настрой k6 на двух виртуальных пользователей и четыре итерации. В каждой итерации отправь GET http://127.0.0.1:8080/orders/demo через Nginx и проверь HTTP 200 через check. Для checks задай порог rate==1. Дополнительный sleep не нужен.\nПример\nВсего получится 4 запроса, все успешные, http_reqs.count = 4.",
    "При vus=2 и iterations=4 общее число итераций равно 4, по две на пользователя.",
    "В options укажи vus:2, iterations:4, thresholds:{checks:[\"rate==1\"]}.",
    "load.js", '''import http from "k6/http";
import {check} from "k6";
export const options = {vus:2, iterations:4};
export default function(){
  // отправь GET и проверь статус
}
''',
    '''import http from "k6/http";
import {check} from "k6";
export const options = {vus:2, iterations:4, thresholds:{checks:["rate==1"]}};
export default function(){
  check(http.get("http://127.0.0.1:8080/orders/demo"), {ok: r => r.status === 200});
}
''',
    python("""FAIL.unlink(missing_ok=True)
subprocess.run(["/tmp/k6","run","--no-usage-report","--quiet","--summary-export=/tmp/audit124-summary.json","load.js"],check=True,timeout=25)
m=json.loads(Path("/tmp/audit124-summary.json").read_text())["metrics"]
assert m["http_reqs"]["count"]==4,"Ожидалось 4 запроса"
assert m["iterations"]["count"]==4,"Ожидалось 4 итерации"
assert m["checks"]["passes"]>=4 and not m["checks"]["fails"],"Все проверки должны пройти"
assert "rate==1" in [s.replace(" ","") for s in m["checks"].get("thresholds",{})],"Нужен порог rate==1" """))

_assess(145, "exam", "Восстановление и три проверки",
    "В pipeline.sh сними отказ через ./incident restore и три раза запроси http://127.0.0.1:8080/orders/demo, сохранив полное тело последнего успешного ответа в final.json. Проверка сама включит 503 и дождётся firing перед запуском файла. Не меняй правила оповещений.\nПример\nВ final.json status=200 и key=demo; после восстановления приходит resolved того же события.",
    "Команда restore снимает управляемый сбой; затем проверь ответ через Nginx.",
    "Выполни ./incident restore и три раза curl -fsS -o final.json.",
    "pipeline.sh", "# Стенд уже получил firing\n",
    """./incident restore
for n in 1 2 3; do curl -fsS http://127.0.0.1:8080/orders/demo -o final.json; done""",
    python("""def notices():
    return [json.loads(x) for x in NOTICES.read_text().splitlines() if x]
FAIL.unlink(missing_ok=True)
wait(lambda:not any(x["labels"]["alertname"]=="CheckoutErrors" for x in request(PROM+"/api/v1/alerts")["data"]["alerts"]),"Предыдущая тревога ещё активна",20)
since=time.time()
FAIL.write_text(str(int(time.time())+90))
try:
    assert order("demo")["status"]==503,"Ожидается управляемый отказ"
    event=wait(lambda:next((n["event"] for n in notices() if n["time"]>=since and n["name"]=="CheckoutErrors" and n["state"]=="firing"),None),"Нет webhook firing",32)
    Path("final.json").unlink(missing_ok=True)
    subprocess.run(["bash","-eu","pipeline.sh"],check=True,timeout=12)
    final=json.loads(Path("final.json").read_text())
    assert final["status"]==200 and final["key"]=="demo","Сервис не восстановлен"
    wait(lambda:any(n["event"]==event and n["state"]=="resolved" for n in notices()),"Нет resolved текущего инцидента",32)
finally:FAIL.unlink(missing_ok=True)"""), setup="python3 lab.py fail")
