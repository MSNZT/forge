"""Additional on-call shifts. Each shift unlocks after its prerequisite lessons."""
from .authoring import add_lesson, prediction, opening_item, case_study, flag
from .spec import modules, tasks, task, write
from .projects import proxy150_base, nginx_check, release_setup


def shift_task(slug, title, goal, note, hint, answer, check, setup="", file="", starter="", review=""):
    task(slug, title, goal, note, hint, answer, check, setup, file=file, starter=starter)
    if review:
        modules[-1]["items"][-1]["review"] = review


# ---------------------------------------------------------------------------
# 151 · Смена «Nginx и маршруты»
# ---------------------------------------------------------------------------
shift151 = add_lesson(
    151,
    "Инциденты",
    "Смена · Nginx и маршруты",
    "Разбери жалобы на 502, потерянный путь, подменённый Host и недоступную статику.",
    [
        "На порту 9000 уже работает диагностический HTTP-сервер. Он отвечает на GET и показывает путь и заголовки, которые получил. Nginx запускается на 8080 только во время проверки или вручную. Если curl не смог подключиться к 8080, HTTP-ответа ещё нет. Если пришёл 502, прокси принял запрос, но не получил корректного ответа от приложения. При неверном порте в журнале обычно видно connection refused. Истечение времени ожидания ответа чаще приводит к 504.",
        "Путь запроса меняется в двух местах. location выбирает правило по URI без строки параметров: точное = /health не подходит для /health/, самый длинный подходящий префикс побеждает остальные. В proxy_pass наличие пути после порта включает замену: при location /api/ и proxy_pass http://127.0.0.1:9000/ префикс /api/ заменяется на /, и приложение видит /orders вместо /api/orders. Без завершающего слеша исходный URI передаётся целиком. Проверяй, что именно получило приложение, а не только код ответа.",
        "Заголовки — ещё один слой. По умолчанию upstream получает Host с адресом назначения, а не домен клиента. Переменная $host хранит имя без порта. Если приложение строит ссылки или выбирает виртуальный хост по Host, подмена ломает ответ. X-Request-ID помогает связать записи: возьми $request_id, передай его через proxy_set_header и верни клиенту через add_header. Входящее значение от клиента не доказательство: его можно заменить. Адрес прямого TCP-клиента находится в $remote_addr, а не в присланном заголовке.",
        "Статика и прокси живут в одном server, и порядок правил влияет на результат. Для /assets/ директива root . добавляет URI к префиксу Nginx: путь /assets/build.txt ищется в ./assets/build.txt. При неверном root или отсутствии файла вернётся 404. Не путай 404 отсутствующего файла и 502 недоступного приложения. Для ручной проверки запускай Nginx с тем же префиксом: nginx -e stderr -p \"$PWD/\" -c nginx.conf &. Перед автоматической проверкой останови свой процесс через kill -QUIT \"$(cat nginx.pid)\".",
        "Журнал запросов нужен, когда симптом уже воспроизведён. Директива log_format объявляет именованный формат до блока server, а access_log путь и имя формата. $request_id связывает строку прокси с логом приложения, $status показывает итог, $request_uri — исходный путь с параметрами. В этом стенде access_log отключён. При ручном запуске ошибки видны в терминале, после автоматической проверки их можно прочитать в proxy.log. Исходный URI сравнивай с полем path в JSON. В рабочем сервисе для такого сравнения пригодятся журналы обоих процессов.",
        "После исправления повтори исходный запрос и проверь не только код, но и тело, заголовок и журнал. Сформулируй профилактику: тест на маршрут при выпуске, проверку конфигурации до перезагрузки и единый идентификатор запроса в обоих слоях.",
    ],
    [
        "Где искать причину 502 и 404",
        "Как Nginx меняет путь",
        "Host и идентификатор запроса",
        "Статика и префиксы",
        "Журнал и профилактика",
        "После исправления",
    ],
    [
        opening_item(
            "Пользователь видит ошибку, сервис жив",
            "После выпуска часть запросов начала возвращать 502, а часть — 404. Процесс приложения работает, но покупатели видят разные ошибки на разных путях. Дежурный должен определить, кто сформировал ответ: прокси, приложение или файловая система.",
            "Nginx отвечает за маршрут и заголовки до приложения. Ошибка на границе выглядит как ошибка приложения, пока не сравнишь прямой запрос и запрос через прокси.",
        ),
        opening_item(
            "Подготовка",
            "Если команды nginx -t и curl ещё незнакомы, повтори их перед сменой.",
        ),
    ],
    prediction(
        "Куда ушёл путь",
        "Клиент запросил /api/orders/7, а приложение получило /orders/7.",
        "location /api/ { proxy_pass http://127.0.0.1:9000/; }",
        "Завершающий слеш включает замену совпавшего префикса. Убери его, чтобы сохранить /api/orders/7 целиком.",
        "Почему приложение вернуло 404?",
        "upstream получил изменённый путь, и у него такого маршрута нет",
        "Nginx не смог подключиться к порту 9000",
        "404 от приложения означает, что соединение состоялось, но маршрут не совпал. Сравни path в ответе приложения с исходным.",
        0,
    ),
    (
        "curl -i http://127.0.0.1:9000/api/orders/7\nnginx -t -e stderr -p \"$PWD/\" -c nginx.conf\nnginx -e stderr -p \"$PWD/\" -c nginx.conf &\nproxy=$!\nsleep 0.3\ncurl -i http://127.0.0.1:8080/api/orders/7\nkill -QUIT \"$proxy\"\nwait \"$proxy\"",
        "Выполняй команды по очереди. Если nginx -t сообщает об ошибке, исправь конфигурацию до запуска. Сравни поля path и host в двух ответах. Последние две команды освобождают порт перед проверкой.",
        "Почему nginx -t не заменяет проверку поведения?",
        "Он проверяет синтаксис и пути, но не выбирает location для конкретного URI и не подставляет заголовки.",
    ),
    case_study('Пользователь видит 404', 'Приложение на 9000 отвечает 200 на /api/orders/7, а через Nginx приходит 404.', 'Проверь журнал приложения. Если до него дошёл запрос на /orders/7, убери завершающий слеш у proxy_pass или задай переписывание явно.'),
    env="python",
    setup=proxy150_base,
)

shift151["guide"] = [[
    "Порядок диагностики прокси",
    "Сначала проверь, слушает ли порт процесс: ss -lnt. Затем проверь приложение напрямую на 9000. Если оно отвечает верно, а через 8080 нет — проблема в Nginx. Не перезапускай всё подряд до того, как сузишь слой.",
    "curl -sS -i http://127.0.0.1:9000/api/orders/7\ncurl -sS -i http://127.0.0.1:8080/api/orders/7",
    "Сравни путь в JSON приложения: при прямом запросе он один, через прокси может стать другим.",
    2,
]]

broken_151_upstream = """location /api/ { proxy_pass http://127.0.0.1:9001; }
location / { return 404; }"""
shift_task(
    "upstream",
    "Пятьсот два у пользователей",
    "После выпуска запросы к /api/ получают 502, хотя приложение отвечает напрямую на 9000. В routes.conf исправь адрес upstream, чтобы /api/ проксировался на 127.0.0.1:9000 с сохранением пути. Остальные пути, включая /api без завершающего слеша, должны возвращать 404 без перенаправления. Проверка сама запускает Nginx; не оставляй свой процесс на 8080.\nПример\nGET /api/orders/7?full=1 → приложение получает /api/orders/7?full=1\nGET /other → 404",
    "Сравни порт в routes.conf с портом процесса origin.py.",
    "Найди в routes.conf строку proxy_pass и сверь номер порта.",
    """location = /api { return 404; }
location /api/ { proxy_pass http://127.0.0.1:9000; }
location / { return 404; }""",
    nginx_check("""assert read('/api/orders/7?full=1').json()['path']=='/api/orders/7?full=1'
for path in ['/api','/other','/api2/orders']:
    assert c.get(path).status_code==404, path"""),
    write("routes.conf", broken_151_upstream),
    file="routes.conf",
    starter=broken_151_upstream,
    review="Для префикса /api/ с proxy_pass Nginx может перенаправить /api на /api/ со статусом 301. Чтобы вернуть именно 404, используй точное правило location = /api. Добавь smoke-проверку через прокси в выпуск.",
)

broken_151_path = """location /api/ { proxy_pass http://127.0.0.1:9000/; }
location / { return 404; }"""
shift_task(
    "path",
    "Приложение не узнаёт маршрут",
    "Через прокси запрос к /api/orders/7 доходит до приложения как /orders/7. На стенде это видно в поле path даже при статусе 200. В routes.conf исправь правило так, чтобы приложение получало исходный путь /api/... с параметрами. Для остальных путей верни 404.\nПример\nGET /api/orders/7?full=1 → приложение получает /api/orders/7?full=1\nGET /api → 404",
    "Сравни путь в ответе приложения напрямую и через прокси.",
    "Убери завершающий слеш у proxy_pass или опиши переписывание явно.",
    """location = /api { return 404; }
location /api/ { proxy_pass http://127.0.0.1:9000; }
location / { return 404; }""",
    nginx_check("""for path in ['/api/orders/7?full=1','/api/items?page=2']:
    assert read(path).json()['path']==path
for path in ['/api','/other']:
    assert c.get(path).status_code==404, path"""),
    write("routes.conf", broken_151_path),
    file="routes.conf",
    starter=broken_151_path,
    review="Замена префикса происходит из-за завершающего слеша в proxy_pass. Пиши тест на фактический path приложения.",
)

broken_151_host = """location /api/ {
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }"""
shift_task(
    "host",
    "Чужой домен в приложении",
    "Приложение выбирает виртуальный сайт по заголовку Host и получает 127.0.0.1:9000 вместо shop.test. В routes.conf настрой передачу Host без порта из исходного запроса для /api/. Сохрани путь и остальные правила.\nПример\nHost: shop.test:8080 → приложение видит shop.test\nHost: api.test → приложение видит api.test",
    "Переменная $host уже без порта.",
    "Добавь proxy_set_header Host $host; в location /api/.",
    """location /api/ {
    proxy_set_header Host $host;
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }""",
    nginx_check("""for host in ['shop.test:8080','api.test','catalog.test:8123']:
    name=host.split(':')[0]
    r=read('/api/orders/7',headers={'Host':host})
    assert r.json()['host']==name
    assert r.json()['path']=='/api/orders/7'
assert c.get('/other').status_code==404, "Проверь маршруты вне /api/" """),
    write("routes.conf", broken_151_host),
    file="routes.conf",
    starter=broken_151_host,
    review="Без явного proxy_set_header приложение видит адрес upstream. Проверяй Host на стороне приложения.",
)

broken_151_id = """location /api/ {
    proxy_set_header X-Request-ID $http_x_request_id;
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }"""
shift_task(
    "request",
    "Разные идентификаторы запроса",
    "Клиент присылает X-Request-ID: old, приложение получает old, а в ответе заголовка нет. В routes.conf сделай так, чтобы Nginx генерировал новый идентификатор через $request_id для каждого запроса и передавал его и приложению, и клиенту. Входящее значение игнорируй. Для POST /api/orders/7 сохрани ответ приложения 501 и верни новый X-Request-ID даже при этой ошибке.\nПример\nДва запроса с X-Request-ID: old получают два разных идентификатора по 32 символа\nЗначение в заголовке ответа совпадает с полем request в JSON приложения",
    "Для ответа нужна директива add_header с тем же $request_id.",
    "proxy_set_header X-Request-ID $request_id и add_header X-Request-ID $request_id always.",
    """location /api/ {
    proxy_set_header X-Request-ID $request_id;
    add_header X-Request-ID $request_id always;
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }""",
    nginx_check("""seen=set()
for _ in range(2):
    r=read('/api/orders/7',headers={'X-Request-ID':'old'})
    value=r.headers.get('x-request-id','')
    assert re.fullmatch('[a-f0-9]{32}',value) and value==r.json()['request'] and value!='old'
    seen.add(value)
assert len(seen)==2, "Два запроса получили один ID"
r=c.post('/api/orders/7',headers={'X-Request-ID':'old'})
assert r.status_code==501, ("Сохрани статус приложения",r.status_code)
value=r.headers.get('x-request-id','')
assert re.fullmatch('[a-f0-9]{32}',value) and value not in seen, "Проверь X-Request-ID при ошибке 501" """),
    write("routes.conf", broken_151_id),
    file="routes.conf",
    starter=broken_151_id,
    review="Идентификатор запроса должен создаваться на границе и проходить через все слои. Входящему значению не доверяй.",
)

broken_151_static = """location /api/ { proxy_pass http://127.0.0.1:9000; }
location /assets/ { root /nonexistent; }
location / { return 404; }"""
shift_task(
    "static",
    "Пропали статические файлы",
    "Файл /assets/build.txt через прокси возвращает 404, хотя он лежит в каталоге assets. В routes.conf исправь root для /assets/ и оставь /api/ без изменения. Для отсутствующего файла должен быть 404.\nПример\nGET /assets/build.txt → release-17\nGET /assets/missing → 404",
    "root складывает URI с указанным каталогом. Текущий префикс Nginx — рабочая папка.",
    "Замени путь у root на .",
    """location /api/ { proxy_pass http://127.0.0.1:9000; }
location /assets/ { root .; }
location / { return 404; }""",
    nginx_check("""assert read('/assets/build.txt').text.strip()=='release-17'
assert c.get('/assets/missing').status_code==404
assert read('/api/orders/7').json()['path']=='/api/orders/7'"""),
    write("routes.conf", broken_151_static),
    file="routes.conf",
    starter=broken_151_static,
    review="После смены прав или переноса файлов проверяй не только 200, но и отсутствие файла. root и alias дают разный результат.",
)

# ---------------------------------------------------------------------------
# 152 · Смена «PostgreSQL под нагрузкой»
# ---------------------------------------------------------------------------
shift152 = add_lesson(
    152,
    "Инциденты",
    "Смена · PostgreSQL под нагрузкой",
    "Найди ожидающие процессы, восстанови пропущенные события и подготовь индекс для тяжёлого запроса.",
    [
        "Дежурство по PostgreSQL начинается с наблюдения, а не с перезапуска. В pg_stat_activity одна строка соответствует серверному процессу. Поля application_name и state помогают отличить приложение от служебного соединения, а pg_blocking_pids(pid) показывает PID процессов, мешающих конкретному ожиданию. Если запрос ждёт блокировку, его собственный pid и массив блокирующих отвечают на вопрос «кто кого держит». Не завершай первую попавшуюся долгую сессию: она может быть жертвой, а не причиной.",
        "Восстановление данных должно быть повторяемым. В проекте таблица events хранит по одной строке на заказ из outbox. Если заказ оплачен, но события нет, доставка никогда не начнётся. Запрос восстановления добавляет недостающие строки через INSERT … SELECT … WHERE NOT EXISTS и не трогает существующие записи. Повторный запуск не создаёт дублей, а исходные заказы остаются неизменными. Проверяй такой скрипт на двух запусках подряд и в транзакции, чтобы не оставить базу в половинчатом состоянии.",
        "Частичный индекс содержит записи только для строк, удовлетворяющих его условию. Планировщик должен доказать, что все строки запроса входят в этот набор. Для частого запроса «оплаченные заказы за день» подходит частичный индекс по day с условием WHERE status = 'paid'. Добавить условие client_id=3 можно, выборка останется внутри оплаченных заказов. Убрать фильтр по статусу нельзя, иначе пропадут новые заказы. Даже подходящий индекс планировщик может проигнорировать, если прочитать маленькую таблицу целиком дешевле. В производстве большой индекс строят через CREATE INDEX CONCURRENTLY, чтобы не блокировать запись; такой оператор нельзя выполнять внутри транзакции и при ошибке может остаться INVALID-индекс, который нужно удалить. В учебной базе достаточно обычного CREATE INDEX, но объясни, почему в рабочей базе нужен CONCURRENTLY.",
        "Проверка инцидента фиксирует и начальное, и конечное состояние. До решения запрос-диагностика должен возвращать неверный или пустой результат, а после правки — ожидаемые строки. Не подменяй данные вручную: если проверка создаёт конфликт блокировок, он исчезает после её завершения, поэтому искать пару нужно во время работы запроса, а не после.",
        "После восстановления запиши в разбор три вещи: что именно сломалось, какое наблюдение это доказало и как предотвратить повтор. Для пропущенных событий профилактика — периодическая сверка оплаченных заказов и outbox. Для медленного запроса — план и статистика использования индекса. Для блокировки — единый порядок захвата строк и ограничение времени ожидания.",
    ],
    [
        "Кто ждёт блокировку",
        "Повторяемое восстановление событий",
        "Частичный индекс для отчёта",
        "Проверка и разбор",
        "Разбор после смены",
    ],
    [
        opening_item(
            "Очередь стоит, база жива",
            "Приложение перестало отправлять события после оплаты. Соединения к PostgreSQL есть, но часть запросов ждёт, а в outbox не хватает строк. Нужно найти ожидающие процессы, восстановить пропуски и ускорить запрос отчёта.",
            "Ожидание блокировки и отсутствующая запись — разные проблемы. Первая видна в pg_stat_activity, вторая — при сравнении заказов и событий.",
        ),
        opening_item(
            "Подготовка",
            "Ты должен уметь читать pg_stat_activity и писать INSERT … SELECT.",
        ),
    ],
    prediction(
        "Запрос ждёт строку",
        "Сессия A удерживает строку stock FOR UPDATE. Сессия B выполняет UPDATE той же строки.",
        "SELECT pg_blocking_pids(pid) FROM pg_stat_activity WHERE application_name='checkout';",
        "Для PID сессии B функция вернёт PID сессии A. Для сессии A массив будет пуст: её никто не блокирует.",
        "Что вернёт pg_blocking_pids для ожидающей сессии B?",
        "PID сессии A",
        "пустой массив",
        "B ждёт освобождения строки, которую держит A. Значит, A — блокирующий процесс.",
        0,
    ),
    (
        "SELECT pid, application_name,\n       pg_blocking_pids(pid)\nFROM pg_stat_activity\nWHERE datname = current_database();",
        "Для PID 812 массив {731} означает, что 812 ждёт 731. Чтобы получить одну строку на каждую связь, разверни массив через unnest. Фильтр по application_name применяй к ожидающей сессии. У владельца блокировки может быть другое имя и состояние idle in transaction. Открытая транзакция удерживает блокировку даже между запросами. PID из массива ищи в той же выборке и проверяй его application_name. Если блокировок нет, запрос не ждёт их.",
        "Почему бесполезно искать блокировку после того, как тестовая транзакция зафиксировалась?",
        "После завершения блокирующей транзакции массив пуст. Наблюдать нужно во время конфликта.",
    ),
    case_study('Долгая транзакция', 'Отчёт ждёт, а в pg_stat_activity у него непустой pg_blocking_pids. Что проверить первым?', 'Найди блокирующий PID и его application_name. Не завершай ждущую сессию вслепую: сначала установи, кто держит строку и почему транзакция долгая.'),
    env="pg",
)

shift152["guide"] = [[
    "Повторяемая починка данных",
    "SQL для восстановления должен быть идемпотентным: повторный запуск не меняет результат. Для вставки недостающих строк используй NOT EXISTS или уникальное ограничение с ON CONFLICT DO NOTHING. Перед изменением сохрани снимок затрагиваемых строк.",
    "INSERT INTO events(order_id)\nSELECT o.id FROM orders o\nWHERE o.status='paid'\n  AND NOT EXISTS (SELECT 1 FROM events e WHERE e.order_id=o.id);",
    "Проверь, что запрос не трогает заказы и уже существующие события.",
    1,
]]


def pg_check(script):
    return "python3 - <<'CHECK_PG'\n" + script.strip() + "\nCHECK_PG"


blockers_check = pg_check("""
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psycopg

source = Path('answer.sql').read_text().strip()
assert any(line.strip() and not line.lstrip().startswith('--') for line in source.splitlines()), "Запиши SQL в answer.sql"

def connect(name):
    return psycopg.connect(autocommit=True, application_name=name,
        options="-c statement_timeout=6000 -c lock_timeout=5000")

def update(conn, row):
    conn.execute("BEGIN")
    try:
        conn.execute("UPDATE stock SET qty=qty+1 WHERE id=%s", (row,))
    finally:
        conn.execute("ROLLBACK")

with connect('grader') as db, connect('holder') as hold, connect('checkout') as wait, connect('inventory') as other:
    owner, target, background = [c.info.backend_pid for c in (hold, wait, other)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        hold.execute("BEGIN")
        try:
            hold.execute("SELECT id FROM stock WHERE id IN (1,2) FOR UPDATE")
            jobs = [pool.submit(update, other, 2), pool.submit(update, wait, 1)]
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                if all(db.execute("SELECT %s = ANY(pg_blocking_pids(%s))",
                                  (owner, pid)).fetchone()[0] for pid in (target, background)):
                    break
                time.sleep(0.02)
            else:
                raise AssertionError("Стенд не воспроизвёл оба ожидания. Проверь строки stock 1 и 2.")
            with db.transaction():
                db.execute("SET TRANSACTION READ ONLY")
                got = db.execute(source).fetchall()
            assert got == [(target, owner)], f"Нужна только пара ({target}, {owner}). Получено {got[:5]}. Проверь application_name и порядок PID."
        finally:
            hold.execute("ROLLBACK")
        for job in jobs:
            job.result()
""")
shift_task(
    "blockers",
    "Найди пару ожидания",
    "В answer.sql напиши запрос, который возвращает пару целых чисел: PID ожидающего подключения с application_name checkout, затем PID блокирующего его процесса. Одна строка на пару, свободные подключения не выводи. Во время проверки две сессии ждут разные строки stock. Исключи из результата фоновое ожидание inventory. В обычной сессии без конфликта результат пуст.\nПример\nЕсли ожидает сессия 812 из-за сессии 731, верни одну строку (812, 731). Номера меняются при каждом запуске.",
    "Не перепутай ожидающего и блокирующего.",
    "Соедини pg_stat_activity с unnest(pg_blocking_pids(pid)).",
    "SELECT w.pid, b.pid FROM pg_stat_activity w JOIN pg_stat_activity b ON b.pid = ANY(pg_blocking_pids(w.pid)) WHERE w.application_name='checkout';",
    blockers_check,
    file="answer.sql",
    starter="-- Напиши один запрос SELECT\n",
    review="Сначала определи направление ожидания, затем решай, кого завершать. Завершение жертвы без причины повторит инцидент.",
)

repair_setup = """psql -X -v ON_ERROR_STOP=1 -c "INSERT INTO events(order_id,sent) VALUES (1,true),(4,false)" """
repair_answer = """INSERT INTO events(order_id)
SELECT o.id FROM orders o
WHERE o.status='paid'
  AND NOT EXISTS (SELECT 1 FROM events e WHERE e.order_id=o.id)
ORDER BY o.id;"""
repair_check = pg_check("""
from pathlib import Path
import psycopg
source = Path('answer.sql').read_text().strip()
assert any(line.strip() and not line.lstrip().startswith('--') for line in source.splitlines()), "Запиши SQL в answer.sql"
with psycopg.connect() as db:
    db.execute("INSERT INTO orders VALUES (37,1,95,'paid','2026-03-01'),(38,1,95,'new','2026-03-01')")
    before_orders = db.execute("TABLE orders ORDER BY id").fetchall()
    paid = {r[0] for r in db.execute("SELECT id FROM orders WHERE status='paid'")}
    def snapshot():
        return {order: (uid, sent) for uid, order, sent in db.execute("SELECT id,order_id,sent FROM events")}
    previous = snapshot()
    for attempt in (1, 2):
        db.execute(source)
        assert db.execute("TABLE orders ORDER BY id").fetchall() == before_orders, "Не меняй заказы"
        current = snapshot()
        assert set(current) == paid, f"Запуск {attempt}. Пропущены {paid-set(current)}, лишние {set(current)-paid}"
        for order, event in previous.items():
            assert current[order] == event, f"Запуск {attempt}. Изменился id или sent события заказа {order}"
        for order in paid - previous.keys():
            assert current[order][1] is False, f"Новое событие заказа {order} должно иметь sent=false"
        previous = current
    db.rollback()
""")
shift_task(
    "repair",
    "Пропущенные события",
    "Некоторые оплаченные заказы не имеют строки в events. В answer.sql напиши SQL, который добавит ровно по одной строке events для каждого оплаченного заказа без события. Сохрани orders, идентификаторы и признаки отправки существующих событий. Новые строки должны иметь sent=false. Проверка добавит оплаченный и неоплаченный заказы. Скрипт будет выполнен дважды подряд и должен остаться идемпотентным.\nПример\nОплачены заказы 1, 3, 4 и 6. События уже есть для 1 и 4. После запуска в events появятся строки для 3 и 6, повторный запуск не добавит новых.",
    "Защити вставку условием NOT EXISTS и не трогай уже существующие строки.",
    "INSERT INTO events(order_id) SELECT ... WHERE ... NOT EXISTS (...).",
    repair_answer,
    repair_check,
    setup=repair_setup,
    file="answer.sql",
    starter="-- Восстанови пропущенные события\n",
    review="Повторный запуск восстановления должен быть безопасен. Для outbox проверяй соответствие оплаченных заказов и событий.",
)

index_answer = "CREATE INDEX orders_paid_day_idx ON orders(day) WHERE status='paid';"
def partial_index_check(name, columns):
    return pg_check(f"""
from pathlib import Path
import psycopg
source = Path('migration.sql').read_text().strip()
assert source, "Запиши SQL в migration.sql"
with psycopg.connect() as db:
    try:
        before = db.execute("SELECT * FROM orders ORDER BY id").fetchall()
        db.execute(source)
        row = db.execute("SELECT pg_get_expr(i.indpred, i.indrelid), "
            "ARRAY(SELECT pg_get_indexdef(i.indexrelid, n, true) "
            "FROM generate_series(1, i.indnkeyatts) AS n ORDER BY n) "
            "FROM pg_index i WHERE i.indrelid='public.orders'::regclass "
            "AND i.indexrelid=to_regclass(%s) AND i.indisvalid", ('public.{name}',)).fetchone()
        assert row, "Нет индекса {name} на orders"
        predicate, keys = row
        assert keys == {columns!r}, ("Проверь порядок ключевых столбцов", keys)
        assert predicate, "Требуется частичный индекс с WHERE"
        assert db.execute("SELECT * FROM orders ORDER BY id").fetchall() == before, "Изменились заказы"
        db.execute("INSERT INTO orders VALUES (41,1,7,'unpaid','2025-01-01'),(42,2,11,'paid','2027-01-01'),(43,4,50,'refunded','2026-02-01')")
        wrong = db.execute("SELECT id FROM orders WHERE ((" + predicate + ") IS TRUE) <> (status='paid') ORDER BY id").fetchall()
        assert not wrong, ("Условие индекса неверно для заказов", wrong)
    finally:
        db.rollback()
""")

index_check = partial_index_check("orders_paid_day_idx", ["day"])
shift_task(
    "index",
    "Тяжёлый отчёт по оплатам",
    "Отчёт выбирает оплаченные заказы по дате. В migration.sql создай частичный индекс с именем orders_paid_day_idx на orders(day) только для строк со статусом paid. Сохрани строки и структуру таблицы. Проверка выполнит файл в транзакции и проверит определение индекса.\nПример\nПосле запуска pg_indexes содержит orders_paid_day_idx\nВ определении есть столбец day и условие status = 'paid'.",
    "Частичный индекс должен содержать WHERE status='paid'.",
    "CREATE INDEX orders_paid_day_idx ON orders(day) WHERE status='paid';",
    index_answer,
    index_check,
    file="migration.sql",
    starter="-- Подготовь индекс для отчёта\n",
    review="Для рабочей базы обсуди CREATE INDEX CONCURRENTLY и проверку плана. Индекс без совпадающего условия не поможет запросу.",
)

# ---------------------------------------------------------------------------
# 153 · Смена «Git и выпуск»
# ---------------------------------------------------------------------------
git_release_setup = "\n".join([
    "mkdir -p releases/r1 releases/r2 releases/r3",
    write("releases/r1/catalog.txt", "catalog=ready\nversion=1"),
    write("releases/r2/catalog.txt", "catalog=missing\nversion=2"),
    write("releases/r3/catalog.txt", "catalog=ready\nversion=3"),
    "rm -f current\nln -s releases/r2 current",
    write("smoke", "#!/bin/bash\nset -eu\ngrep -qx 'catalog=ready' current/catalog.txt\necho ok"),
    "chmod +x smoke",
    """
sha256sum releases/r1/catalog.txt releases/r2/catalog.txt > checksums.txt
cp checksums.txt /tmp/catalog.original
sed -i '1s/^[0-9a-f]/z/' checksums.txt
""",
])

shift153 = add_lesson(
    153,
    "Инциденты",
    "Смена · Git и выпуск",
    "Восстанови симлинк релиза, сверь контрольные суммы, верни потерянный коммит и почини защиту конвейера.",
    [
        "Выпуск в Linux часто состоит из каталогов версий и символической ссылки current. Ссылка хранит путь, а не копию данных; readlink показывает её значение, readlink -f — итоговый файл. При переключении создавай временную ссылку current.next и переименовывай её через mv -Tf, чтобы читатель не увидел промежуточное состояние. Открытый ранее файл продолжит работать со старым объектом. После переключения проверь не только имя ссылки, но и поведение сервиса.",
        "Команда sha256sum -c checksums.txt заново вычисляет сумму каждого файла и сравнивает её с записью в списке. Расхождение ещё не указывает, что повреждено. Если заменить список по файлам неизвестного происхождения, проверка начнёт принимать и испорченную сборку. Сначала сверь артефакты с доверенной копией из системы сборки. В задании известно, что исходные файлы целы, повреждён только список. Восстанови его и проверь обе строки.",
        "Потерянный коммит в Git не исчезает сразу. Reflog хранит перемещения HEAD и веток, а объекты остаются доступными, пока на них есть ссылка или пока сборщик мусора не удалил их. Команда git reflog показывает последние состояния: HEAD@{1} — состояние до последнего reset. Ветку на нужный коммит можно создать через git branch имя HEAD@{1}. Не переписывай историю и не используй git reset --hard, не проверив, где окажется рабочее дерево.",
        "В задаче со скриптом deploy используется отдельный стенд. Здесь current содержит строку v1. Команда ./release check v2 читает результат тестов, а ./release probe v2 проверяет содержимое каталога кандидата. У v2 тесты прошли, но каталог недоступен. У v4 ситуация обратная. В Bash без set -e ошибка check не остановит следующие строки, и неисправная версия всё равно будет опубликована. Порядок безопасного запуска: set -eu, check кандидата, probe кандидата, switch, probe активной версии. Сохрани старую версию перед переключением, чтобы при отказе можно было вернуться. Не полагайся на текущую папку /lab в скрипте, который проверяется в копии стенда.",
        "После восстановления напиши короткий разбор: симптом, наблюдение, действие и профилактика. Для симлинка профилактикой будет проверка цели до переключения; для контрольной суммы — автоматическая сверка при сборке; для Git — резервная ссылка или тег перед reset; для конвейера — тест на сценарий отказа.",
    ],
    [
        "Симлинк активного релиза",
        "Контрольные суммы",
        "Потерянный коммит в reflog",
        "Защита конвейера",
        "Разбор смены",
    ],
    [
        opening_item(
            "Ночной выпуск и три тревоги",
            "После автоматического выпуска сервис отдаёт старую версию, контрольная сумма не сходится, а вчерашняя правка не попала в ветку. Каждая из трёх проблем решается отдельно, но правило одно: сначала наблюдение, затем обратное действие.",
            "Смена по выпуску проверяет не только код, но и согласованность артефактов, ссылок, истории Git и скриптов. Ошибка в одном из этих слоёв делает поведение непредсказуемым.",
        ),
        opening_item(
            "Подготовка",
            "Команды git reflog, sha256sum -c и ln -s должны быть знакомы.",
        ),
    ],
    prediction(
        "Ошибка в скрипте выпуска",
        "check вернул код 1, но скрипт всё равно переключил версию.",
        "#!/bin/bash\n./release check \"$1\"\n./release switch \"$1\"",
        "Без set -e оболочка продолжает выполнение после ненулевого кода. Добавь set -eu и проверяй результат до switch.",
        "Почему плохая версия стала активной?",
        "Скрипт не остановился после ошибки check",
        "check не умеет возвращать ошибки",
        "Проверка вернула код 1, но отсутствие set -e позволило запустить следующую строку. Код возврата — часть контракта конвейера.",
        0,
    ),
    (
        "git -C repo reflog --oneline\ngit -C repo show HEAD@{1}:price.txt\ngit -C repo branch release-fix HEAD@{1}",
        "Reflog показывает предыдущие положения HEAD. Ветка создаётся на нужном коммите без переноса рабочего дерева. HEAD@{1} означает предыдущее положение HEAD. После переключения веток номер записи может измениться. В таком случае найди коммит по содержимому и используй его хеш.",
        "Что произойдёт, если выполнить git branch release-fix без второго аргумента?",
        "Ветка укажет на текущий HEAD, а не на потерянный коммит. Проверь, какой коммит нужен, до создания ветки.",
    ),
    case_study('Потерянный коммит', 'После reset ветка не содержит вчерашнюю правку, но в reflog осталась запись.', 'Не переписывай историю заново. Создай ветку от нужного состояния в reflog и проверь содержимое файла в этой ветке.'),
    env="linux",
)

shift153["guide"] = [[
    "Проверка ссылки перед переключением",
    "readlink печатает значение ссылки, readlink -f разрешает её до реального файла. Перед переключением убедись, что цель существует и отвечает нужным условиям. Для атомарной замены используй временное имя и mv -Tf.",
    "ln -s releases/r1 current.next\nmv -Tf current.next current\nreadlink -f current",
    "Если ссылка ведёт в никуда, smoke вернёт ошибку. Переключайся на проверенную цель.",
    1,
]]

shift_task(
    "symlink",
    "Служба смотрит не туда",
    "В /lab ссылка current указывает на сломанный релиз releases/r2. Исправь current так, чтобы она указывала на releases/r1, не удаляя каталоги релизов. После исправления ./smoke должен вернуть ok. Проверка читает значение ссылки и запускает smoke.\nПример\nДо исправления readlink current → releases/r2\nПосле → releases/r1\n./smoke → ok",
    "Используй ln -sfn или временную ссылку с mv -Tf.",
    "Замени цель ссылки на releases/r1.",
    "ln -sfn releases/r1 current\n./smoke",
    """set -eu
test "$(readlink current)" = releases/r1
test -d releases/r1
test -d releases/r2
test -d releases/r3
sha256sum -c /tmp/catalog.original
test "$(./smoke)" = ok""",
    setup=git_release_setup,
    review="Проверь цель ссылки до переключения. После замены убедись, что приложение читает новую версию.",
)

shift_task(
    "checksum",
    "Не сходится контрольная сумма",
    "Оба файла релизов сверены с исходной сборкой. Файл checksums.txt содержит неверный хеш для одного из двух релизов. Восстанови его: пересчитай sha256 для releases/r1/catalog.txt и releases/r2/catalog.txt и запиши обе строки в том же порядке. Не меняй сами файлы релизов. Проверка запускает sha256sum -c checksums.txt.\nПример\nsha256sum -c checksums.txt выводит две строки OK и завершается с кодом 0.",
    "Не подгоняй хеш вручную: пересчитай его по файлам.",
    "Используй sha256sum с двумя путями и перенаправлением >.",
    "sha256sum releases/r1/catalog.txt releases/r2/catalog.txt > checksums.txt",
    """set -eu
sha256sum -c /tmp/catalog.original
diff -u /tmp/catalog.original checksums.txt
sha256sum -c checksums.txt""",
    setup=git_release_setup,
    review="Контрольная сумма должна пересчитываться из артефакта при сборке. Не редактируй ожидаемый хеш вручную без разбора.",
)

git_setup = """git init -q repo
cd repo
git config user.email student@example.test
git config user.name Student
printf 'version=1\\n' > app.txt
git add app.txt
git commit -q -m initial
printf 'price=100\\n' > price.txt
git add price.txt
git commit -q -m 'price 100'
printf 'price=150\\n' > price.txt
git add price.txt
git commit -q -m 'price 150'
git rev-parse HEAD > /tmp/lost-commit
git reset -q --hard HEAD~1
git symbolic-ref HEAD > /tmp/initial-branch
git rev-parse HEAD > /tmp/initial-head
cd /lab"""


def recovered_branch(name):
    return f"""set -eu
cd /lab/repo
git show-ref --verify --quiet refs/heads/{name} || {{ echo 'Создай локальную ветку {name}'; exit 1; }}
test "$(git rev-parse refs/heads/{name})" = "$(cat /tmp/lost-commit)" || {{ echo 'Ветка должна указывать на исходный коммит из reflog'; exit 1; }}
test "$(git symbolic-ref HEAD)" = "$(cat /tmp/initial-branch)" || {{ echo 'Вернись на исходную ветку'; exit 1; }}
test "$(git rev-parse HEAD)" = "$(cat /tmp/initial-head)" || {{ echo 'Изменена вершина исходной ветки'; exit 1; }}
test -z "$(git status --porcelain)" || {{ echo 'Проверь рабочее дерево и индекс'; exit 1; }}"""


shift_task(
    "reflog",
    "Потерянная правка",
    "В каталоге repo есть репозиторий Git. После ошибочного reset из текущей истории пропал коммит с price=150, но он ещё доступен в reflog. Создай в repo ветку release-fix, указывающую на этот потерянный коммит. Оставь текущую ветку, её вершину, индекс и рабочее дерево в исходном состоянии. Проверка сверяет вершину release-fix с сохранённым идентификатором.\nПример\nВ git log --oneline release-fix видна строка price 150\ngit status --short не показывает изменений",
    "Посмотри git reflog и найди запись до reset.",
    "Создай ветку от HEAD@{1} в каталоге repo: git -C repo branch release-fix HEAD@{1}.",
    "git -C repo branch release-fix HEAD@{1}",
    recovered_branch("release-fix"),
    git_setup,
    review="Проверяй reflog до cleanup. Для важной правки перед reset полезно создавать резервную ветку или тег.",
)

broken_gate = """#!/bin/bash
./release check "$1"
./release switch "$1"
./release probe"""
git_gate_setup = release_setup + "\necho v1 > current\necho 'initial -> v1' > releases.log\n" + write("deploy", broken_gate) + "\nchmod +x deploy"
shift_task(
    "gate",
    "Скрипт пропустил плохой релиз",
    "В /lab лежит скрипт deploy для выпуска версии. Сейчас он не останавливается на ошибке check и переключает плохой кандидат. Исправь deploy так, чтобы он: запускал check и probe кандидата до switch, останавливался при любой ошибке и после switch проверял активную версию без аргумента. Выполни каждый шаг ровно один раз в этом порядке. Проверка сверяет actions.log на копии стенда.\nПример\nactive=v1, bash deploy v2 завершается ошибкой, current остаётся v1\nbash deploy v4 останавливается на check\nbash deploy v3 переключает на v3 и проверяет активную версию",
    "Начни файл строкой set -eu и не объединяй шаги в одну длинную цепочку.",
    "set -eu; ./release check \"$1\"; ./release probe \"$1\"; ./release switch \"$1\"; ./release probe",
    """#!/bin/bash
set -eu
./release check "$1"
./release probe "$1"
./release switch "$1"
./release probe""",
    """set -eu
test -s deploy
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r deploy release releases checks "$dir"
cd "$dir"
rm -f current; echo v1 > current
: > probes.log; : > actions.log; : > releases.log
if bash deploy v2; then echo 'Плохой probe не остановил выпуск'; exit 1; fi
test "$(cat current)" = v1
diff -u <(printf '%s\\n' 'check v2' 'probe v2 v2') actions.log
: > actions.log
if bash deploy v4; then echo 'Плохой check не остановил выпуск'; exit 1; fi
test "$(cat current)" = v1
diff -u <(echo 'check v4') actions.log
: > probes.log; : > actions.log; : > releases.log
bash deploy v3
test "$(cat current)" = v3
diff -u <(printf '%s\\n' 'check v3' 'probe v3 v3' 'switch v3' 'probe active v3') actions.log""",
    git_gate_setup,
    file="deploy",
    starter=broken_gate,
    review="Порядок проверок важнее длины цепочки. Сохраняй старую версию и останавливай конвейер до переключения.",
)

# ---------------------------------------------------------------------------
# 154 · Смена «Kubernetes и пробы»
# ---------------------------------------------------------------------------
shift154 = add_lesson(
    154,
    "Инциденты",
    "Смена · Kubernetes и пробы",
    "Разбери Service без адресов, неверную пробу готовности, неправильный targetPort и откат Deployment.",
    [
        "В Kubernetes желаемое состояние хранится в объектах API, а контроллеры постепенно приводят к нему Pod. Deployment создаёт ReplicaSet и Pod, Service выбирает Pod по меткам. Если Service не находит адреса, сначала сравни selector сервиса с метками Pod: kubectl get pods --show-labels и kubectl get svc -o yaml. Посмотри kubectl get endpointslices -o yaml. Пустой список endpoints и адрес с conditions.ready=false требуют разных действий. В первом случае проверь метки и наличие Pod. Во втором контроллер уже нашёл Pod, но тот пока не готов принимать обычный трафик.",
        "Проба готовности readinessProbe решает, включать ли Pod в адреса Service. tcpSocket проверяет только открытие соединения на указанном порту; она не подтверждает статус HTTP и содержимое ответа. Если в шаблоне указан неверный порт, контейнер работает, но остаётся NotReady, и адрес может оставаться в EndpointSlice с ready=false. При обновлении старая реплика тем временем может оставаться готовой. Сравни kubectl get rs и kubectl describe pods, чтобы увидеть, какая версия проходит пробу. Исправлять нужно шаблон Deployment, а не отдельный Pod: контроллер пересоздаст Pod из шаблона.",
        "Service публикует порт для клиента и передаёт его в targetPort на Pod. В задании приложение httpd слушает 8080; Service с port 80 и targetPort 8081 принимает запросы, но не может доставить их приложению. Проверь поля ports[0].port и ports[0].targetPort через kubectl get svc -o jsonpath. Исправление делай точечным patch, сохраняя UID и остальные поля.",
        "Неудачный выпуск в Deployment проявляется как новая ревизия, чьи Pod завершаются с ошибкой. Старые реплики могут продолжать работать. Например, READY 1/1 показывает одну готовую реплику, но она может принадлежать предыдущему ReplicaSet. Сравни шаблон с командой запущенного Pod и посмотри, завершился ли rollout. Команда kubectl rollout history показывает ревизии, kubectl rollout undo возвращает предыдущий шаблон. После отката дождись rollout status и проверь и число готовых реплик, и команду контейнера. Откат не отменяет миграции базы данных, поэтому его планируют заранее.",
        "Одноузловой кластер kind удобен для отработки объектов, но не показывает потерю узла. Для смены достаточно проверить объекты API, события и готовность Pod. После задания кластер удаляется, поэтому сохраняй команды и вывод в заметках.",
    ],
    [
        "Selector и готовность Pod",
        "Проба готовности",
        "Порт Service",
        "Откат Deployment",
        "Границы стенда",
    ],
    [
        opening_item(
            "Сервис есть, приложения нет",
            "В кластере создан Deployment и Service, но клиент получает отказ. Объекты существуют, однако цепочка «Service → EndpointSlice → Pod → порт» разорвана на одном из шагов.",
            "Сначала найди разрыв по объектам API, затем исправляй только нужное поле. Пересоздание всего сервиса скроет причину и усложнит разбор.",
        ),
        opening_item(
            "Подготовка",
            "Для смены нужен kind на учебной виртуальной машине.",
        ),
    ],
    prediction(
        "Pod не готов",
        "Deployment указывает readinessProbe tcpSocket на порт 8081, а httpd слушает 8080.",
        "kubectl get pods\nkubectl describe deployment api",
        "У нового Pod процесс запущен, но соединение с портом пробы установить не удаётся. Исправь порт пробы в шаблоне Deployment.",
        "Направит ли обычный Service трафик на этот новый Pod?",
        "Нет, пока Pod не станет Ready",
        "Да, ведь процесс запущен",
        "В EndpointSlice адрес может присутствовать с ready=false. По умолчанию такой Pod исключается из обычной маршрутизации.",
        0,
    ),
    (
        "kubectl get deploy,rs,pods,svc\nkubectl get pods --show-labels\nkubectl describe deployment api",
        "События и условия Pod объясняют, почему реплика не готова. Не перезапускай Deployment вслепую: сначала сравни шаблон с фактическим состоянием.",
        "Почему исправление через kubectl edit pod не сохраняется?",
        "Контроллер владеет Pod и при пересоздании берёт шаблон Deployment. Меняй владельца.",
    ),
    case_study('Pod не готов', 'Deployment создан, процесс httpd работает, но readyReplicas равен нулю.', 'Проверь readinessProbe в шаблоне Deployment: порт пробы должен совпадать с портом httpd. Исправляй шаблон, а не отдельный Pod.'),
    env="kube",
)

shift154["guide"] = [[
    "Точечный patch вместо пересоздания",
    "При --type=merge вложенные объекты объединяются, а массив заменяется целиком. Если передать только один порт из нескольких, остальные исчезнут. Для вложенных массивов удобнее JSON Patch с путём до элемента. После patch дождись rollout status и проверь UID объекта: пересоздание даст новый UID.",
    "kubectl patch svc web --type=merge -p '{\"spec\":{\"selector\":{\"app\":\"web\"}}}'",
    "Проверь получившийся selector в kubectl get svc web -o yaml.",
    1,
]]


def kube_task(slug, title, goal, note, hint, answer, check, setup=":", review=""):
    task(slug, title, goal, note, hint, answer, "set -eo pipefail\n" + check, setup)
    flag("154-" + slug, kind=True, backend=False, stack="Kubernetes · kind")
    if review:
        modules[-1]["items"][-1]["review"] = review


kube_wait = "kubectl rollout status deployment/api --timeout=85s"
kube_web = """kubectl create deployment web --image=busybox:1.36 -- httpd -f -p 8080
kubectl rollout status deployment/web --timeout=85s
kubectl expose deployment web --port=80 --target-port=8080
kubectl get deploy web -o json | jq -S '[.metadata.uid,.spec]' > web-deployment.json
kubectl get svc web -o json | jq -S '[.metadata.uid,.spec]' > web-service.json"""


def endpoint_check(service):
    return """for i in {1..25}; do
  pods=$(kubectl get pods -l app=SERVICE -o json | jq -c '[.items[] |
    select(.metadata.deletionTimestamp==null and .status.phase=="Running") |
    select(any(.status.conditions[]?; .type=="Ready" and .status=="True")) |
    .metadata.uid]')
  if kubectl get endpointslices -l kubernetes.io/service-name=SERVICE -o json |
      jq -e --argjson pods "$pods" 'any(.items[];
        any(.ports[]?; .port==8080 and .protocol=="TCP") and
        any(.endpoints[]?; .conditions.ready==true and
            .targetRef.kind=="Pod" and (.targetRef.uid as $id | $pods | index($id)!=null)))' >/dev/null
  then exit 0; fi
  sleep 1
done
echo 'Нет готового адреса Pod приложения SERVICE на TCP 8080. Проверь selector, targetPort и готовность Pod.'
exit 1""".replace("SERVICE", service)


kube_service_check = """kubectl get svc web -o json | jq -S '[.metadata.uid,.spec]' | diff -u web-service.json -
kubectl get deploy web -o json | jq -S '[.metadata.uid,.spec]' | diff -u web-deployment.json -
""" + endpoint_check("web")


def rollback_setup(name, seconds):
    return f"""kubectl create deployment {name} --image=busybox:1.36 -- sleep {seconds}
kubectl rollout status deployment/{name} --timeout=85s
kubectl get deploy {name} -o json | jq -S '[.metadata.uid,.spec.template,.spec.replicas]' > original.json
kubectl patch deploy {name} --type=json -p '[{{"op":"replace","path":"/spec/template/spec/containers/0/command","value":["sh","-c","exit 1"]}}]'
for i in {{1..30}}; do
  if kubectl get rs -l app={name} -o json | jq -e 'any(.items[]; .spec.template.spec.containers[0].command==["sh","-c","exit 1"])' >/dev/null
  then break; fi
  sleep 1
done
kubectl get rs -l app={name} -o json | jq -e '(.items | length)>=2'"""


def rollback_check(name):
    return f"""kubectl get deploy {name} -o json | jq -S '[.metadata.uid,.spec.template,.spec.replicas]' | diff -u original.json -
kubectl rollout status deployment/{name} --timeout=85s
kubectl get deploy {name} -o json | jq -e '.status.observedGeneration>=.metadata.generation and .status.updatedReplicas==1 and .status.readyReplicas==1 and .status.availableReplicas==1'"""


kube_task(
    "selector",
    "Нет адресов у Service",
    "Service web не находит Pod из-за неверного selector. Исправь selector на месте через patch, сохранив остальные свойства Service и Deployment. Дождись появления готового адреса в EndpointSlice.\nПример\nДо исправления selector app=wrong\nПосле — app=web, UID сервиса и Deployment не изменились",
    "Сравни метки Pod и selector сервиса.",
    "kubectl patch svc web --type=merge -p '{\"spec\":{\"selector\":{\"app\":\"web\"}}}'",
    """kubectl patch svc web --type=merge -p '{"spec":{"selector":{"app":"web"}}}'""",
    kube_service_check,
    kube_web + """
kubectl patch svc web --type=merge -p '{"spec":{"selector":{"app":"wrong"}}}'""",
    review="Selector связывает Service с Pod по меткам. При изменении меток обновляй оба объекта и проверяй EndpointSlice.",
)

kube_probe_setup = """
kubectl create deployment api --image=busybox:1.36 -- httpd -f -p 8080
kubectl patch deploy api --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/readinessProbe","value":{"tcpSocket":{"port":8081},"periodSeconds":1}}]'
kubectl get deploy api -o json | jq -S '.spec.template.spec.containers[0].readinessProbe.tcpSocket.port=8080 | [.metadata.uid,.spec]' > expected-probe.json
"""
kube_task(
    "probe",
    "Pod не проходит готовность",
    "У Deployment api в readinessProbe указан неверный порт 8081, хотя httpd слушает 8080. Исправь порт пробы в шаблоне Deployment на 8080, не меняя период и остальные поля. Дождись готовности реплики.\nПример\nkubectl get deployment api показывает READY 1/1\nВ шаблоне readinessProbe.tcpSocket.port равен 8080",
    "Проба относится к контейнеру в шаблоне Pod, а не к отдельному Pod.",
    "kubectl patch deploy api --type=json -p '[{\"op\":\"replace\",\"path\":\"/spec/template/spec/containers/0/readinessProbe/tcpSocket/port\",\"value\":8080}]'",
    """kubectl patch deploy api --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/tcpSocket/port","value":8080}]'
kubectl rollout status deployment/api --timeout=85s""",
    """kubectl get deploy api -o json | jq -S '[.metadata.uid,.spec]' | diff -u expected-probe.json -
""" + kube_wait + """
kubectl get deploy api -o json | jq -e '.status.readyReplicas==1'""",
    kube_probe_setup,
    review="Проверка готовности должна проверять тот порт и протокол, которые реально обслуживает приложение. Неверная проба исключает Pod из выдачи.",
)

kube_task(
    "port",
    "Service смотрит не на тот порт",
    "Deployment web работает и httpd слушает 8080. Service web опубликован с port 80, но targetPort равен 8081. Исправь только targetPort на 8080, сохранив тип, selector и остальные поля.\nПример\nkubectl get svc web -o jsonpath='{.spec.ports[0].targetPort}' → 8080\nПосле patch сервис по-прежнему выбирает Pod с меткой app=web",
    "Публикуемый порт и порт контейнера различаются.",
    "Патч массива ports через JSON Patch: path /spec/ports/0/targetPort.",
    """kubectl patch svc web --type=json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":8080}]'""",
    kube_service_check,
    kube_web + """
kubectl patch svc web --type=json -p '[{"op":"replace","path":"/spec/ports/0/targetPort","value":8081}]'""",
    review="Service переводит опубликованный port в targetPort Pod. Сравни оба поля и проверь, что процесс слушает нужный порт.",
)

kube_task(
    "rollback",
    "Плохая ревизия Deployment",
    "Новая ревизия Deployment api запускает команду, которая сразу завершается с ошибкой. Откати шаблон к предыдущей рабочей ревизии и дождись успешного rollout. Проверь, что команда контейнера снова sleep 3600 и реплика готова.\nПример\nkubectl rollout history deployment/api содержит две ревизии\nПосле отката command равен [sleep 3600], readyReplicas равен 1",
    "Старые Pod могут оставаться доступными во время неудачного обновления.",
    "Посмотри rollout history, затем выполни kubectl rollout undo deployment/api.",
    """kubectl rollout undo deployment/api
kubectl rollout status deployment/api --timeout=85s""",
    rollback_check("api"),
    rollback_setup("api", 3600),
    review="Откат Deployment возвращает шаблон Pod. Он не отменяет изменения данных и внешних систем, которые успела сделать плохая версия.",
)

shift151["figure"] = {"kind": "nginxShift", "after": 1}
shift152["figure"] = {"kind": "pgShift", "after": 2}
shift153["figure"] = {"kind": "gitShift", "after": 2}
shift154["figure"] = {"kind": "kubeShift", "after": 2}


# ---------------------------------------------------------------------------
# Independent entry and exam assessments for shifts 151-154
# ---------------------------------------------------------------------------
_by_id = {m["id"]: m for m in modules}


def _shift_assess(lesson_id, slug, title, goal, note, hint, answer, check, setup="", file="", starter=""):
    task(slug, title, goal, note, hint, answer, check, setup,
         file=file, starter=starter, lesson=_by_id[str(lesson_id)])


_151_ip = """location /api/ {
    proxy_set_header Host 127.0.0.1:9000;
    proxy_set_header X-Real-IP $http_x_real_ip;
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }"""
_shift_assess(
    151, "entry", "Адрес клиента из заголовка",
    "Приложение получает Host 127.0.0.1:9000 и X-Real-IP, присланный клиентом, вместо адреса прямого TCP-клиента. В routes.conf настрой для /api/ передачу Host без порта из исходного запроса и X-Real-IP равным $remote_addr. Путь и параметры сохрани, остальные пути должны возвращать 404.\nПример\nЗапрос с Host: edge.test:8080 и X-Real-IP: 203.0.113.9 → приложение видит host edge.test и ip 127.0.0.1.",
    "Для этого запроса $host берёт имя из Host без порта. В конфигурации стенда $remote_addr содержит адрес TCP-клиента. Подставлять входной X-Real-IP нельзя.",
    "Используй proxy_set_header Host $host; и proxy_set_header X-Real-IP $remote_addr;.",
    """location /api/ {
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }""",
    nginx_check("""for name in ['edge.test','api.test']:
    r=read('/api/orders/7?full=1',headers={'Host':name+':8080','X-Real-IP':'203.0.113.9'})
    j=r.json()
    assert j['path']=='/api/orders/7?full=1', j
    assert j['host']==name, j
    assert j['ip']=='127.0.0.1', j"""),
    write("routes.conf", _151_ip),
    file="routes.conf",
    starter=_151_ip,
)

_151_v2 = """location = /v2 { return 404; }
location = /api { return 404; }
location /api/ { proxy_pass http://127.0.0.1:9000; }
location /v2/ { proxy_pass http://127.0.0.1:9000/; }
location / { return 404; }"""
_shift_assess(
    151, "exam", "Новый префикс к старому API",
    "Клиенты обращаются к /v2/orders/7, но приложение получает /orders/7 вместо /api/orders/7. В routes.conf настрой /v2/ так, чтобы префикс /v2/ заменялся на /api/, а строка параметров сохранялась. Правило /api/ должно по-прежнему передавать исходный путь без изменений, остальные пути — 404.\nПример\nGET /v2/orders/7?full=1 → приложение получает /api/orders/7?full=1\nGET /api/orders/7 → приложение получает /api/orders/7",
    "Путь в proxy_pass заменяет совпавший префикс location.",
    "Укажи proxy_pass http://127.0.0.1:9000/api/; внутри location /v2/.",
    """location = /v2 { return 404; }
location = /api { return 404; }
location /api/ { proxy_pass http://127.0.0.1:9000; }
location /v2/ { proxy_pass http://127.0.0.1:9000/api/; }
location / { return 404; }""",
    nginx_check("""assert read('/api/orders/7?full=1').json()['path']=='/api/orders/7?full=1'
for path in ['/v2/orders/7?full=1','/v2/items?page=2']:
    want='/api/'+path[len('/v2/'):]
    assert read(path).json()['path']==want, (path,want)
for path in ['/v2','/api','/other']:
    assert c.get(path).status_code==404, path"""),
    write("routes.conf", _151_v2),
    file="routes.conf",
    starter=_151_v2,
)

_report_blockers_check = blockers_check.replace("connect('checkout')", "connect('report')")
_shift_assess(
    152, "entry", "Кто держит отчёт",
    "В answer.sql напиши запрос, который возвращает пару целых чисел: PID ожидающего подключения с application_name report, затем PID блокирующего его процесса. Одна строка на пару, свободные подключения не выводи. Во время проверки две сессии ждут разные строки stock. Исключи из результата фоновое ожидание inventory. В обычной сессии без конфликта результат пуст.\nПример\nЕсли отчёт ждёт из-за другой сессии, верни одну строку (PID отчёта, PID владельца блокировки).",
    "Соедини pg_stat_activity с unnest(pg_blocking_pids(pid)), фильтруя по application_name.",
    "Отфильтруй w.application_name='report' и соедини b.pid с массивом pg_blocking_pids(w.pid).",
    "SELECT w.pid, b.pid FROM pg_stat_activity w JOIN pg_stat_activity b ON b.pid = ANY(pg_blocking_pids(w.pid)) WHERE w.application_name='report';",
    _report_blockers_check,
    "",
    file="answer.sql",
    starter="-- Напиши один запрос SELECT\n",
)

_index_client_answer = "CREATE INDEX orders_paid_client_idx ON orders(client_id, day) WHERE status='paid';"
_index_client_check = partial_index_check("orders_paid_client_idx", ["client_id", "day"])
_shift_assess(
    152, "exam", "Индекс для отчёта по клиенту",
    "Отчёт выбирает оплаченные заказы клиента по дате. В migration.sql создай частичный индекс с именем orders_paid_client_idx на orders(client_id, day) только для строк со статусом paid. Сохрани строки и структуру таблицы. Проверка выполнит файл в транзакции и проверит определение индекса.\nПример\nВ pg_indexes появляется orders_paid_client_idx с условием WHERE status='paid' и столбцами client_id, day.",
    "Порядок столбцов и условие WHERE должны совпадать с запросом.",
    "CREATE INDEX orders_paid_client_idx ON orders(client_id, day) WHERE status='paid';",
    _index_client_answer,
    _index_client_check,
    "",
    file="migration.sql",
    starter="-- Подготовь индекс для отчёта\n",
)

_shift_assess(
    153, "entry", "Последний исправный релиз",
    "В /lab ссылка current указывает на сломанный releases/r2. Переключи current на исправный releases/r3 относительной ссылкой, не удаляя каталоги релизов. После переключения ./smoke должен вернуть ok, а current/catalog.txt содержать version=3.\nПример\nreadlink current выводит releases/r3\n./smoke возвращает ok\nВ current/catalog.txt есть строка version=3.",
    "Сначала проверь, какой из релизов исправен по файлам catalog.txt и smoke.",
    "Используй ln -sfn releases/r3 current.",
    "ln -sfn releases/r3 current\n./smoke",
    """set -eu
test "$(readlink current)" = releases/r3
test -d releases/r1
test -d releases/r2
test -d releases/r3
sha256sum -c /tmp/catalog.original
test "$(./smoke)" = ok
grep -qx 'version=3' current/catalog.txt""",
    setup=git_release_setup,
)

_shift_assess(
    153, "exam", "Ветка для потерянной цены",
    "В каталоге repo после ошибочного reset пропал коммит с price=150, но он остался в reflog. Создай в repo ветку restore-price, указывающую на этот потерянный коммит. Оставь текущую ветку, её вершину, индекс и рабочее дерево в исходном состоянии.\nПример\ngit log --oneline restore-price содержит коммит price 150\ngit status --short пуст",
    "Найди в git reflog состояние до reset.",
    "В каталоге repo создай ветку от HEAD@{1}.",
    "git -C repo branch restore-price HEAD@{1}",
    recovered_branch("restore-price"),
    git_setup,
)


def _kube_assess(lesson_id, slug, title, goal, note, hint, answer, check, setup=":"):
    task(slug, title, goal, note, hint, answer, "set -eo pipefail\n" + check, setup,
         lesson=_by_id[str(lesson_id)])
    flag("154-" + slug, kind=True, backend=False, stack="Kubernetes · kind")


_kube_cache_check = """kubectl get deploy cache -o json | jq -e '.spec.template.spec.containers[0].image=="busybox:1.36" and .spec.template.spec.containers[0].command==["httpd","-f","-p","8080"] and .spec.template.spec.containers[0].readinessProbe.tcpSocket.port==8080'
kubectl rollout status deployment/cache --timeout=85s
kubectl get deploy cache -o json | jq -e '.status.readyReplicas==1'
kubectl get svc cache -o json | jq -e '.spec.type=="ClusterIP" and .spec.selector.app=="cache" and any(.spec.ports[]; .port==80 and .targetPort==8080)'
""" + endpoint_check("cache")
_kube_assess(
    154, "entry", "Сервис с проверкой сокета",
    "Создай Deployment cache с одной репликой busybox:1.36 и командой httpd -f -p 8080. Добавь первому контейнеру readinessProbe tcpSocket на порт 8080. Создай Service cache типа ClusterIP, выбирающий Pod с меткой app=cache, с port 80 и targetPort 8080. Дождись готовности реплики и появления адреса в EndpointSlice.\nПример\nkubectl get deploy cache показывает READY 1/1\nВ шаблоне readinessProbe.tcpSocket.port равен 8080\nService cache направляет порт 80 на 8080.",
    "Сначала создай Deployment, затем добавь пробу в шаблон и опубликуй сервис.",
    "Создай deployment и service, а пробу добавь JSON Patch в /spec/template/spec/containers/0/readinessProbe.",
    """kubectl create deployment cache --image=busybox:1.36 -- httpd -f -p 8080
kubectl rollout status deployment/cache --timeout=85s
kubectl patch deploy cache --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/readinessProbe","value":{"tcpSocket":{"port":8080},"periodSeconds":1}}]'
kubectl rollout status deployment/cache --timeout=85s
kubectl expose deployment cache --port=80 --target-port=8080""",
    _kube_cache_check,
)

_kube_assess(
    154, "exam", "Откат worker",
    "Новая ревизия Deployment worker запускает команду, которая сразу завершается с ошибкой. Откати шаблон к предыдущей рабочей ревизии и дождись успешного rollout. Проверь, что команда контейнера снова состоит из sleep и 900, а реплика готова.\nПример\nkubectl rollout history deployment/worker содержит две ревизии\nПосле отката command равен [sleep 900], readyReplicas равен 1.",
    "Старые Pod не отменяют необходимости вернуть шаблон Deployment.",
    "Посмотри rollout history и выполни kubectl rollout undo deployment/worker.",
    "kubectl rollout undo deployment/worker\nkubectl rollout status deployment/worker --timeout=85s",
    rollback_check("worker"),
    rollback_setup("worker", 900),
)
