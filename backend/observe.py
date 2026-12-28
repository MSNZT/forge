from pathlib import Path
from .spec import module, task, write

setup = (
    write("orders.go", (Path(__file__).parents[1] / "live/orders.go").read_text())
    + """
go build -o orders orders.go
./orders </dev/null >orders.log 2>&1 & echo $! > api.pid
for i in {1..50}; do curl -fsS http://127.0.0.1:8088/metrics >/dev/null 2>&1 && break; sleep .1; done
curl -fsS http://127.0.0.1:8088/metrics >/dev/null
touch access.log
"""
)
module(
    67,
    "Наблюдаемость",
    "От запроса до Grafana",
    "Исследуй работающий сервис Go и запроси его метрики через отдельный сервер Prometheus.",
    """У дежурного два сигнала. В журнале виден ответ 503, а на панели пока ноль ошибок. Это ожидаемо сразу после запроса. Обработчик уже увеличил счётчик в памяти, но Prometheus забирает данные раз в секунду. Сравни curl -s http://127.0.0.1:8088/metrics с запросом к http://127.0.0.1:9090/api/v1/query. Для запроса PromQL используй curl -G --data-urlencode 'query=...' и проверь поле data.result через jq.

В контейнере работает orders.go. GET /orders отвечает 200 и возвращает JSON с полем id. GET /orders?fail=1 возвращает контролируемый отказ 503. Порт приложения 8088. Метрика shop_requests_total различает коды по метке code. Сигнал up{job="orders"} равен единице, когда сбор данных успешен. Он останется единицей, даже если бизнес-запросы перестали проходить. Убедись в этом самостоятельно.

Для доли ошибок на окне в реальной системе обычно берут отношение сумм rate по статусам. На коротком стенде мы изучаем отдельно отношение накопленных значений с момента старта. Оно меняется медленно после длинной истории и сбрасывается при рестарте. При отсутствии запросов не выдавай пустую выборку за точно измеренный ноль. Сначала собери трафик. В каждом задании новая история, но повторные проверки оставляют данные.

В двух последних задачах после запуска появится ссылка Grafana в панели терминала. В самой лаборатории HTTP API доступен на 127.0.0.1:3000. Учебная пара admin и localforge действует только на стенде. Укажи источник типа prometheus в режиме proxy. Grafana сама выполняет запросы к Prometheus. В этой лаборатории контейнеры разделяют одну сетевую среду, поэтому 127.0.0.1 указывает на один и тот же loopback. У отдельных контейнеров в обычной сети адреса были бы другими. Все порты доступны из терминала, с компьютера наружу они не опубликованы.""",
    (
        """curl -sG http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up{job="orders"}' | jq .data.result""",
        "В массиве value первое число задаёт время, второе поле содержит значение в виде строки. Результат до первого сбора может быть пустым.",
    ),
    "Почему успешное чтение /metrics не гарантирует, что можно оформить заказ?",
    "Маршрут метрик может не обращаться к базе и другим зависимостям. Наблюдай за кодами реальных запросов и отдельной проверкой пользовательского сценария.",
    "observe",
    setup
    + """
for i in {1..30}; do curl -fsSG http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up{job="orders"}' | jq -e '.data.result[0].value[1]=="1"' >/dev/null && break; sleep .3; done
curl -fsSG http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up{job="orders"}' | jq -e '.data.result[0].value[1]=="1"' >/dev/null""",
)
prom = "http://127.0.0.1:9090/api/v1/query"
api = "http://127.0.0.1:3000/api"


def query(slug, name, goal, note, hint, expr, want):
    task(
        slug,
        name,
        goal
        + " В query.prom оставь одно выражение PromQL без curl. Тест выполнит его в работающем Prometheus на двух выборках.",
        note,
        hint,
        expr,
        """set -e
test -s query.prom
for pair in "3 1" "1 3";do
 read -r good bad <<< "$pair"
 for ((i=0;i<good;i++)); do curl -fsS http://127.0.0.1:8088/orders >/dev/null;done
 for ((i=0;i<bad;i++)); do curl -s 'http://127.0.0.1:8088/orders?fail=1' >/dev/null;done
 sleep 1.4
 curl -fsSG """
        + prom
        + """ --data-urlencode query@query.prom > result.json || { cat result.json;exit 1; }
 python3 - <<'CHECK'
import json,math,urllib.request,re
r=json.load(open("result.json"))['data']
assert r['resultType']=='vector' and len(r['result'])==1,'Нужна одна серия'
m=urllib.request.urlopen('http://127.0.0.1:8088/metrics').read().decode()
ok,bad=map(int,re.findall(r'code="(?:200|503)"} ([0-9]+)',m))
v=float(r['result'][0]['value'][1])
want="""
        + want
        + """
assert math.isclose(v,want),f'Получено {v}, ожидается {want}'
CHECK
done""",
        file="query.prom",
        starter="",
    )


query(
    "count",
    "Сколько было отказов",
    "Верни единственное текущее значение счётчика для кода 503 по сервису orders.",
    "Выбирай правильный ряд даже при большем количестве успешных запросов.",
    "Используй селектор по job и code.",
    'shop_requests_total{job="orders",code="503"}',
    "bad",
)
query(
    "total",
    "Общий поток",
    "Верни суммарное число всех запросов orders с момента старта приложения.",
    "Операция sum без группировки объединит оба статуса.",
    "Убери фильтр code и агрегируй ряды.",
    'sum(shop_requests_total{job="orders"})',
    "ok+bad",
)
query(
    "fraction",
    "Доля отказов",
    "Верни долю запросов с кодом 503 среди всех запросов orders с момента старта. Значение от 0 до 1. Выборка непустая.",
    "Отдельные серии с разными метками могут не совпасть при делении.",
    "Сверни числитель и знаменатель до одной серии без меток.",
    'sum(shop_requests_total{job="orders",code="503"}) / sum(shop_requests_total{job="orders"})',
    "bad/(ok+bad)",
)
auth = "curl -fsS -u admin:localforge "
ds = """{"uid":"shop","name":"Shop","type":"prometheus","access":"proxy","url":"http://127.0.0.1:9090"}"""


def push(url, file):
    return (
        auth
        + "-H 'Content-Type: application/json' --data-binary @"
        + file
        + " "
        + api
        + url
    )


task(
    "source",
    "Подключить источник Grafana",
    "Заполни source.json для POST /api/datasources с uid shop, name Shop, типом prometheus, access proxy и url http://127.0.0.1:9090. Тест зарегистрирует источник и выполнит через него запрос up.",
    "Готовность Grafana и доступность источника — две разные проверки.",
    "Используй объект JSON с полями uid, name, type, access, url.",
    ds,
    """set -e
"""
    + auth
    + api
    + """/datasources/uid/shop -X DELETE >/dev/null 2>&1 || true
"""
    + push("/datasources", "source.json")
    + """
"""
    + auth
    + api
    + """/datasources/uid/shop | jq -e '.name=="Shop" and .type=="prometheus" and .access=="proxy" and .url=="http://127.0.0.1:9090"'
"""
    + auth
    + """-G """
    + api
    + """/datasources/proxy/uid/shop/api/v1/query --data-urlencode 'query=up{job="orders"}' | jq -e '.data.result[0].value[1]=="1"'""",
    file="source.json",
    starter="{}",
)
task(
    "board",
    "Опубликовать график в Grafana",
    "В board.json подготовь запрос POST /api/dashboards/db. Укажи overwrite=true, dashboard с uid shop-api и title Orders, одну панель timeseries с title Traffic и datasource {type: prometheus, uid: shop}. Для A покажи сумму shop_requests_total по code через sum by (code) (shop_requests_total).",
    "Проверка отправит документ серверу и запросит созданную панель по UID. subpath API доступен только из терминала.",
    "В panels помести массив, внутри панели используй targets с полями refId и expr.",
    """{"overwrite":true,"dashboard":{"uid":"shop-api","title":"Orders","schemaVersion":40,"panels":[{"id":1,"title":"Traffic","type":"timeseries","gridPos":{"h":8,"w":12,"x":0,"y":0},"datasource":{"type":"prometheus","uid":"shop"},"targets":[{"refId":"A","expr":"sum by (code) (shop_requests_total)"}]}]}}""",
    """set -e
jq -e '.overwrite==true and .dashboard.uid=="shop-api"' board.json
"""
    + push("/dashboards/db", "board.json")
    + """
"""
    + auth
    + api
    + """/dashboards/uid/shop-api | jq -e '.dashboard|.title=="Orders" and (.panels|length)==1 and (.panels[0]|.type=="timeseries" and .title=="Traffic" and .datasource.uid=="shop" and .datasource.type=="prometheus" and .targets[0].refId=="A" and (.targets[0].expr|gsub(" ";""))=="sumby(code)(shop_requests_total)")'""",
    write("shop.json", ds)
    + "\n"
    + auth
    + api
    + "/datasources/uid/shop -X DELETE >/dev/null 2>&1 || true\n"
    + push("/datasources", "shop.json"),
    "board.json",
    '{"dashboard":{"panels":[]}}',
)
module(
    68,
    "Наблюдаемость",
    "k6 • воспроизводимая нагрузка",
    "Запусти k6 против локального Go API и проверь результат на стороне клиента и сервера.",
    """Один быстрый ответ ничего не говорит о поведении нескольких клиентов. В этой лаборатории настоящий k6 и небольшой Go-сервис работают внутри изолированного окружения. Для ручного запуска используй /tmp/k6 run --no-usage-report load.js. После запуска посмотри cat access.log и curl -s http://127.0.0.1:8088/metrics. Проверка очистит только журнал перед серией. Цель фиксирована — GET http://127.0.0.1:8088/orders, JSON с числом id 42. Если добавить ?fail=1, получишь намеренный 503.

В k6 код вне default настраивает тест, а функция default описывает одну итерацию виртуального пользователя. Число итераций и запросов может различаться. При общем лимите итераций быстрый пользователь заберёт больше работы. Для одинакового числа операций на пользователя выбери per-vu-iterations.

Утверждение check записывает результат проверки. Одно ложное утверждение само по себе не обязано прервать сценарий. Установи threshold по checks или http_req_failed, чтобы k6 вернул код ошибки при нарушении критерия. В прикладном тесте отдельно проверь бизнес-ответ. HTTP 200 с неверным телом тоже бывает дефектом.

Задержка около 35 мс в обработчике задана искусственно. Несколько запросов помогают увидеть механизм тестирования. Это слишком маленькая выборка для решения о ёмкости системы. Для следующего эксперимента на своём стенде опиши профиль трафика, разогрев, рабочий участок, критерии остановки и восстановление. Не переноси параметры этих задач на внешний сервис.""",
    (
        """import http from 'k6/http';↵export const options = {vus: 1, iterations: 2};↵export default function () { http.get('http://127.0.0.1:8088/orders'); }""".replace(
            "↵", "\n"
        ),
        "Здесь две итерации и два запроса. Добавь второй http.get и сравни http_reqs с iterations.",
    ),
    "Почему при падении доступности может улучшиться p95?",
    "Быстрые отказы занимают меньшую долю времени. Сравни длительность успешных и ошибочных запросов, затем проверь число ошибок.",
    "load",
    setup,
)


def load(slug, name, goal, note, hint, options, call, n, bad, check):
    starter = """import http from 'k6/http';
import { check } from 'k6';
const url = 'http://127.0.0.1:8088/orders';
"""
    answer = (
        starter
        + "export const options = "
        + options
        + ";\nexport default function () {\n  "
        + call
        + "\n}"
    )
    test = (
        """set -e
: >access.log
rm -f summary.json
/tmp/k6 run --quiet --no-usage-report --summary-export=summary.json load.js > k6.log 2>&1 || { tail -16 k6.log; exit 1; }
python3 - <<'CHECK'
import json
m=json.load(open("summary.json"))['metrics']
a=open('access.log').read().splitlines()
assert len(a)==m["http_reqs"]["count"]=="""
        + str(n)
        + """,a
assert all(x.startswith('GET ') for x in a)
assert sum(x.startswith('GET 503') for x in a)=="""
        + str(bad)
        + "\n"
        + check
        + "\nCHECK"
    )
    task(
        slug,
        name,
        goal,
        note,
        hint,
        answer,
        test,
        file="load.js",
        starter=starter + "export default function () {}",
    )


load(
    "smoke",
    "Дымовая проверка",
    "Сделай 4 итерации с одним GET /orders в каждой, один виртуальный пользователь. Передай номер __VU строкой в заголовке X-Lab.",
    "Количество подтверждается серверным журналом.",
    "Укажи iterations и vus.",
    "{ vus: 1, iterations: 4 }",
    "http.get(url, {headers:{'X-Lab':String(__VU)}});",
    4,
    0,
    "assert m['iterations']['count']==4 and all(s=='GET 200 1' for s in a)",
)
load(
    "check",
    "Валидность тела",
    "Сделай три итерации по одному GET /orders. На каждый запрос выполни две успешные проверки check с именами status и id на статус 200 и числовой id=42 соответственно.",
    "Проверь JSON, даже когда код ответа успешен.",
    "Используй r.json('id').",
    "{ vus: 1, iterations: 3 }",
    "const r = http.get(url);\n  check(r, {status: x => x.status === 200, id: x => x.json('id') === 42});",
    3,
    0,
    "assert m['checks']['passes']==6 and m['checks']['fails']==0\nassert {x['name'] for x in json.load(open('summary.json'))['root_group']['checks'].values()}=={'status','id'}",
)
load(
    "threshold",
    "Условие релиза",
    "Отправь пять GET /orders, проверь статус 200 через check. Установи пороги checks rate==1 и http_req_failed rate==0.",
    "Утверждение и порог отвечают за разные части результата.",
    "В options укажи thresholds как объект с массивами строк.",
    "{iterations:5, thresholds:{checks:['rate==1'],http_req_failed:['rate==0']}}",
    "check(http.get(url), {ok: x => x.status === 200});",
    5,
    0,
    "assert m['checks']['passes']==5 and m['checks']['thresholds']['rate==1']==False and m['http_req_failed']['thresholds']['rate==0']==False",
)
load(
    "mix",
    "Смешанная серия",
    "Одним пользователем за 6 итераций отправь по одному GET. На третьей и шестой итерации запроси /orders?fail=1, на остальных /orders. Ожидается две ошибки из шести.",
    "Ошибки здесь ожидаемы. Не подменяй фактический http_req_failed.",
    "__ITER отсчитывается от нуля.",
    "{vus:1, iterations:6}",
    "http.get(url + ((__ITER+1)%3 === 0 ? '?fail=1' : ''));",
    6,
    2,
    "assert [x.split()[1] for x in a]==['200','200','503']*2 and m['http_req_failed']['passes']==2",
)
