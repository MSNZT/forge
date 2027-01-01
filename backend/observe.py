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
    """Журнал уже зафиксировал 503. В Grafana всё ещё ноль. В какой точке цепочки искать задержку? Сначала запроси curl -si 'http://127.0.0.1:8088/orders?fail=1'. Обработчик orders.go увеличит счётчик и вернёт ошибку. В curl -s http://127.0.0.1:8088/metrics у серии shop_requests_total с code="503" уже видно изменение. Обычный GET /orders отвечает 200 и возвращает заказ с id 42.

Prometheus опрашивает /metrics раз в секунду и добавляет метку job="orders". Сравни результат сразу после запроса и после очередного сбора. В ответе API data.result — массив рядов. В каждом есть metric с метками и value с парой из времени и значения. Для мгновенного запроса значение приходит строкой. Метрика up описывает успех сбора. Даже при сплошных 503 на /orders она может оставаться единицей.

Представь, что накопилось 9 успешных ответов и 3 отказа. Искомая доля равна 3 / 12 = 0,25. В PromQL деление сопоставляет серии по меткам. У ряда с code="503" есть метки, а sum без группировки их убирает. Если свернуть лишь знаменатель, соответствующей пары может не найтись. Приведи обе стороны к одному набору меток. Пока запросов нет, отношение 0 / 0 не даст измеренную долю. Файл query.prom содержит одно выражение. Проверка добавляет трафик в два приёма, и счётчики продолжают расти.

В заданиях на Grafana открой ссылку у терминала. Внутри стенда API Grafana слушает порт 3000, Prometheus — 9090. Для ручного входа только на этом стенде используй admin и пароль localforge. В режиме proxy к источнику обращается сервер Grafana. Здесь процессы разделяют сетевое пространство, поэтому 127.0.0.1 работает. В отдельных контейнерах с независимыми сетевыми пространствами этот адрес указывал бы на саму Grafana. В описании источника name видит человек, uid использует панель. При создании панели источник shop уже подготовлен.

В board.json есть два уровня. Снаружи лежит запрос на сохранение с настройкой overwrite. Внутри dashboard находятся uid, title и массив panels. Панель ссылается на источник через datasource и хранит запросы в targets. Попробуй мысленно убрать by (code) из суммы. Вместо отдельных линий успехов и отказов останется один общий итог. Даже с группировкой это накопленные числа с запуска. Чтобы судить о текущей частоте, понадобятся изменения на выбранном интервале.""",
    (
        """curl -sG http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up{job="orders"}' | jq .data.result""",
        "В массиве value первое число задаёт время, второе поле содержит значение в виде строки. Результат до первого сбора может быть пустым.",
    ),
    "Почему успешное чтение /metrics не гарантирует, что можно оформить заказ?",
    "Маршрут метрик может не обращаться к базе и другим зависимостям. Наблюдай за кодами реальных запросов и отдельной проверкой пользовательского сценария.",
    "observe",
    setup
    + """
for i in {1..30}; do curl -fsSG --max-time 1 http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up{job="orders"}' | jq -e '.data.result[0].value[1]=="1"' >/dev/null && break; sleep .3; done
curl -fsSG http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up{job="orders"}' | jq -e '.data.result[0].value[1]=="1"' >/dev/null""",
)
prom = "http://127.0.0.1:9090/api/v1/query"
api = "http://127.0.0.1:3000/api"


def query(slug, name, goal, note, hint, expr, want):
    task(
        slug,
        name,
        goal,
        note,
        hint,
        expr,
        """set -e
test -s query.prom
for pair in "3 1" "1 3";do
 read -r good bad <<< "$pair"
 for ((i=0;i<good;i++)); do curl -fsS http://127.0.0.1:8088/orders >/dev/null;done
 for ((i=0;i<bad;i++)); do curl -s 'http://127.0.0.1:8088/orders?fail=1' >/dev/null;done
 # Wait for the new sample even when the previous scrape was successful.
 expected=$(curl -fsS http://127.0.0.1:8088/metrics | awk '/^shop_requests_total[{]/ {n+=$2} END{print n+0}')
 found=false
 for attempt in {1..32}; do
   if curl -fsSG --max-time 1 http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=sum(shop_requests_total{job="orders"})' |
      jq -e --argjson n "$expected" '(.data.result[0].value[1] | tonumber) == $n' >/dev/null 2>&1; then
     found=true; break
   fi
   sleep .2
 done
 if [ "$found" != true ]; then echo "Prometheus ещё не собрал $expected запросов orders. Проверь up и /metrics." >&2; exit 1; fi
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
    "Выбери одно текущее значение shop_requests_total для job = orders и code = 503. Нужен накопленный счётчик с момента старта, без пересчёта в секунды. В query.prom оставь одно выражение PromQL без curl. Проверка выполнит его в работающем Prometheus на двух выборках.\nПример\nДля 9 успешных и 3 неудачных ответов → 3",
    "Выбирай правильный ряд даже при большем количестве успешных запросов.",
    "Используй селектор по job и code.",
    'shop_requests_total{job="orders",code="503"}',
    "bad",
)
query(
    "total",
    "Общий поток",
    "Вычисли число всех запросов job = orders с момента старта по счётчику shop_requests_total. Объедини статусы. Верни один ряд без группировки. В query.prom оставь одно выражение PromQL без curl. Проверка выполнит его в работающем Prometheus на двух выборках.\nПример\nДля 9 ответов 200 и 3 ответов 503 → 12",
    "Операция sum без группировки объединит оба статуса.",
    "Убери фильтр code и агрегируй ряды.",
    'sum(shop_requests_total{job="orders"})',
    "ok+bad",
)
query(
    "fraction",
    "Доля отказов",
    "Вычисли по shop_requests_total долю ответов 503 среди всех запросов job = orders с момента старта. Верни один ряд со значением от 0 до 1. В проверке есть трафик. В query.prom оставь одно выражение PromQL без curl. Проверка выполнит его в работающем Prometheus на двух выборках.\nПример\nПри 9 ответах 200 и 3 ответах 503 → 0,25",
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
    "В source.json подготовь JSON-объект для POST /api/datasources. Нужны uid shop, name Shop, type prometheus, access proxy и url http://127.0.0.1:9090. Запрос отправит проверка. В файле оставь только объект.\nПример\nЗапрос up через зарегистрированный источник shop должен вернуть 1 для job orders.",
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
    "В board.json подготовь тело POST /api/dashboards/db. Укажи overwrite = true, dashboard.uid = shop-api и dashboard.title = Orders. Добавь единственную панель timeseries с названием Traffic и datasource типа prometheus с uid shop. Для запроса A используй выражение sum by (code) (shop_requests_total). Отправку выполняет проверка.\nПример\nЕсли были ответы 200 и 503, у панели Traffic будут два ряда с накопленными количествами, по одному для каждого code.",
    "Проверка отправит документ серверу и прочитает сохранённый дашборд по UID. В Grafana найди его по названию Orders.",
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
query(
    "entry",
    "Успешные ответы",
    "Выбери текущее значение счётчика shop_requests_total для job = orders и code = 200. Верни один ряд с накопленным числом успешных ответов. В query.prom оставь одно выражение PromQL без curl. Проверка выполнит его в работающем Prometheus на двух выборках.\nПример\nДля 9 ответов 200 и 3 ответов 503 → 9",
    "Отдельный ряд с code=200 не требует суммирования.",
    "Используй селектор по job и code.",
    'shop_requests_total{job="orders",code="200"}',
    "ok",
)
query(
    "exam",
    "Доля успешных ответов",
    "Вычисли по shop_requests_total долю ответов 200 среди всех запросов job = orders с момента старта. Верни один ряд со значением от 0 до 1. В query.prom оставь одно выражение PromQL без curl. Проверка выполнит его в работающем Prometheus на двух выборках.\nПример\nПри 9 ответах 200 и 3 ответах 503 → 0,75",
    "Числитель и знаменатель должны иметь одинаковые метки после агрегации.",
    "Раздели сумму code=200 на сумму всех запросов job=orders.",
    'sum(shop_requests_total{job="orders",code="200"}) / sum(shop_requests_total{job="orders"})',
    "ok/(ok+bad)",
)

module(
    68,
    "Наблюдаемость",
    "k6 • воспроизводимая нагрузка",
    "Запусти k6 против локального Go API и проверь результат на стороне клиента и сервера.",
    """Теперь запусти настоящий k6 против учебного orders.go. Обработчик ждёт около 35 мс и возвращает JSON с числовым id 42. Если добавить ?fail=1, он вернёт 503. Адрес уже записан в константе url в load.js. Задачи работают только с локальным сервисом.

Виртуальный пользователь (VU) повторяет функцию default. Один вход в неё — одна итерация. Если внутри два вызова http.get, за четыре итерации получится восемь запросов. Параметр iterations задаёт общий объём при простом сценарии с vus. Номер пользователя __VU начинается с единицы. Счётчик __ITER начинается с нуля у каждого пользователя. Для заголовка X-Lab передай строку через второй аргумент http.get, в объекте headers.

Успешный HTTP-статус ещё не означает, что пришёл нужный заказ. Функция check принимает ответ и набор именованных условий. Выражение x => x.status === 200 проверяет статус. Вызов x.json("id") читает поле тела. Число 42 и строка "42" при строгом сравнении различаются. Два условия на каждом из трёх ответов дадут шесть результатов в метрике checks.

Провал одного check фиксируется в отчёте. Чтобы он влиял на код завершения, задай критерий в options.thresholds. У checks доля rate отражает пройденные условия, у http_req_failed — ошибочные запросы. Поэтому для идеальной серии одному показателю нужна единица, другому ноль. В смешанной серии мы специально запрашиваем отказы. Сохрани их в фактической статистике.

Проверка очищает access.log и запускает /tmp/k6 с выгрузкой summary.json. Сравни порядок кодов в журнале с числом http_reqs в отчёте. При неудаче запуска загляни в k6.log. Пропущенные итерации из вводного примера относятся к сценарию с заданным темпом поступления работы. Здесь мы управляем числом итераций. Несколько запросов проверяют сценарий, но по ним нельзя оценить пропускную способность магазина.""",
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
    "В load.js настрой k6 на одного виртуального пользователя и четыре итерации. В каждой отправь один GET по готовому url. В заголовке X-Lab передай номер __VU как строку.\nПример\nВ access.log четыре строки GET 200 1",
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
    "В load.js выполни три итерации с одним GET по url в каждой. Для каждого ответа вызови check с двумя проверками. Назови их status для HTTP 200 и id для числового значения 42 в поле id тела JSON.\nПример\n3 ответа × 2 проверки → 6 успешных проверок без ошибок",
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
    "В load.js отправь пять GET по url. На каждый ответ выполни одну проверку статуса 200 через check. В options.thresholds задай checks с условием rate==1 и http_req_failed с условием rate==0.\nПример\nПри пяти ответах 200 проходят обе границы. Один ответ 503 нарушит обе.",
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
    "В load.js настрой одного пользователя и шесть итераций по одному GET. На третьей и шестой добавляй к url параметр ?fail=1, остальные запросы отправляй без параметра. Сохрани стандартную классификацию ошибок k6.\nПример\nВ access.log статусы идут в порядке 200, 200, 503, 200, 200, 503. Доля неудачных запросов равна 2/6.",
    "Ошибки здесь ожидаемы. Не подменяй фактический http_req_failed.",
    "__ITER отсчитывается от нуля.",
    "{vus:1, iterations:6}",
    "http.get(url + ((__ITER+1)%3 === 0 ? '?fail=1' : ''));",
    6,
    2,
    "assert [x.split()[1] for x in a]==['200','200','503']*2 and m['http_req_failed']['passes']==2",
)

load(
    "entry",
    "Короткая серия с заголовком",
    "В load.js настрой k6 на одного пользователя и две итерации. В каждой отправь GET по url с заголовком X-Lab равным строке entry. Дополнительные проверки не нужны.\\nПример\\nВ access.log две строки GET 200 entry.",
    "Количество итераций и заголовок видны в журнале сервера.",
    "Укажи vus:1, iterations:2 и передай headers в http.get.",
    "{ vus: 1, iterations: 2 }",
    "http.get(url, {headers:{'X-Lab':'entry'}});",
    2,
    0,
    "assert m['iterations']['count']==2 and all(s=='GET 200 entry' for s in a)",
)
load(
    "exam",
    "Каждый второй отказ",
    "В load.js настрой одного пользователя и четыре итерации. В итерациях с нечётным номером __ITER (1 и 3) запрашивай url с параметром ?fail=1, в чётных — без него. Не подавляй стандартный http_req_failed.\\nПример\\nВ access.log статусы 200, 503, 200, 503; http_req_failed passes равен 2.",
    "__ITER начинается с нуля.",
    "Проверяй __ITER%2===1 и добавляй ?fail=1.",
    "{ vus: 1, iterations: 4 }",
    "http.get(url + (__ITER%2===1 ? '?fail=1' : ''));",
    4,
    2,
    "assert [x.split()[1] for x in a]==['200','503','200','503'] and m['http_req_failed']['passes']==2",
)
