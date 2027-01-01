from .spec import module, task, write

module(
    61,
    "Инциденты",
    "Смена • сервис каталога",
    "Сначала локализуй сбой, затем восстанови работу с минимальным изменением.",
    """Сначала раздели три наблюдения. При отказе TCP клиент не установил соединение. При HTTP 503 сервер получил запрос и не смог его обслужить. При HTTP 200 и старой редакции запрос формально успешен, но покупатель всё ещё видит неверные данные. Начни с адреса, которым пользуется клиент. В этой смене это 127.0.0.1:8080.

Если ss -lnt не показывает нужный порт, сравни файл port с командой работающего процесса. Файл api.pid может отсутствовать, если сервер не запустился. Если он есть, перед остановкой проверь PID и команду через ps. Штатный запуск bash start-api читает port и пишет в api.log. Второй процесс на другом порту лишь усложнит расследование.

При каждом HTTP-запросе service.py заново проверяет файл maintenance и читает settings.json. Поле source указывает на путь к данным, обычно через ссылку current. Здесь изменения этих файлов видны без перезапуска. Для 503 посмотри свежую причину в api.log. PermissionError ведёт к правам на файл, JSONDecodeError — к формату, empty catalogue — к содержимому. Проверяй и ссылку, и цель. У них разные свойства.

Ответ /ready подтверждает, что сервер смог прочитать непустой список. Повтори curl -sS http://127.0.0.1:8080/catalog и сравни с backup/catalog.json. Эталон содержит revision 7 и товары [12,18]. Каталог из одной позиции тоже проходит проверку готовности. Если импорт оказался пустым, сохрани неудачную выгрузку до восстановления. Разработчику понадобится вход, на котором произошёл сбой.

После изменения повтори оба обращения и прочитай только новые строки журнала. Передай смене наблюдение, внесённую правку и результат проверки. Например, «после замены ссылки вернулись обе позиции, номер редакции совпадает с контрольным». Для профилактики такого случая проверяй новую цель ссылки до переключения.""",
    (
        "ss -lnt\ncurl -i http://127.0.0.1:8080/ready\ntail api.log",
        "Сопоставь порт и ответ с последними строками журнала. Успех /ready отдельно не подтверждает корректность данных.",
    ),
    "Когда остановиться с диагностикой?",
    "Если есть проверенный обратимый способ снять влияние, восстанови сервис и продолжи исследование на сохранённых данных.",
    "linux",
)
service = """import json,sys
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
class API(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if Path("maintenance").exists():raise RuntimeError("maintenance mode")
            config=json.loads(Path("settings.json").read_text())
            data=json.loads(Path(config["source"]).read_text())
            if not data["items"]:raise ValueError("empty catalogue")
            out=b"ready" if self.path=="/ready" else json.dumps(data).encode()
            self.send_response(200)
        except Exception as e:
            print(type(e).__name__,e,flush=True)
            out=b"unavailable"
            self.send_response(503)
        self.end_headers()
        self.wfile.write(out)
HTTPServer(("127.0.0.1",int(sys.argv[1])),API).serve_forever()"""
start = """nohup python3 -u service.py "$(cat port)" </dev/null >>api.log 2>&1 &
pid=$!
echo "$pid" > api.pid
for attempt in {1..50}; do
  if ! kill -0 "$pid" 2>/dev/null; then tail -n 5 api.log >&2; exit 1; fi
  # During an incident the server can legitimately respond with 503.
  if curl -s --max-time 1 "http://127.0.0.1:$(cat port)/ready" >/dev/null && kill -0 "$pid" 2>/dev/null; then exit 0; fi
  sleep .1
done
echo "Сервис не открыл порт $(cat port) за 50 попыток. Проверь api.log." >&2
exit 1"""
base = (
    write("service.py", service)
    + "\n"
    + write("start-api", start)
    + """
mkdir backup
echo 8080 > port
echo '{"source":"current"}' > settings.json
echo '{"items":[12,18],"revision":7}' > catalog.json
cp catalog.json settings.json backup/
echo '{"items":[12],"revision":6}' > old.json
ln -s catalog.json current
touch api.log
sha256sum service.py start-api backup/* >/tmp/original"""
)
check = """set -e
sha256sum --status -c /tmp/original
test "$(curl -fsS --max-time 2 http://127.0.0.1:8080/ready)" = ready
curl -fsS --max-time 2 http://127.0.0.1:8080/catalog > /tmp/response
python3 -c 'import json;assert json.load(open("/tmp/response"))==json.load(open("backup/catalog.json"))'
"""
for slug, name, symptom, setup, hint, answer, post, lesson in [
    (
        "port",
        "Нет соединения",
        "После выпуска клиент получает отказ TCP. Проверь запущенный процесс, его аргументы и файл port. Оставь один процесс API на 8080, исправь настройку для следующего запуска и освободи ошибочный порт 8088. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\n8080 принимает соединения, 8088 больше не слушает.",
        "echo 8088 > port",
        "Сопоставь ss -lnt, port и api.pid.",
        "kill $(cat api.pid)\necho 8080 > port\nbash start-api",
        "test $(cat port) = 8080 && ! curl -s http://127.0.0.1:8088/ready",
        "Конфигурацию сокета считывают при запуске. В выпуск добавь проверку соответствия порта клиента и сервера.",
    ),
    (
        "dead",
        "Ночная остановка",
        "Монитор потерял доступ к обоим маршрутам. По api.log и списку процессов определи, запущен ли сервер. Восстанови его штатным скриптом start-api. Файл api.pid должен указывать на живой процесс. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\nПосле запуска в api.pid находится номер работающего процесса API.",
        "echo 'exit 1: worker stopped' > api.log",
        "Сопоставь ps и журнал запуска.",
        "bash start-api",
        "kill -0 $(cat api.pid)",
        "Мониторинг процесса стоит дополнить внешней проверкой доступности. Настрой ограничение частоты рестартов.",
    ),
    (
        "perm",
        "Ошибка чтения",
        "После переноса файлов сервер отвечает 503. Восстанови права catalog.json. Владелец должен читать и менять файл, остальные пользователи не должны иметь доступа. Исполнение файла никому не требуется. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\nРежим файла после исправления → rw-------",
        "chmod 000 catalog.json",
        "Проверь владельца и режим файла, на который указывает ссылка.",
        "chmod 600 catalog.json",
        'test "$(stat -c %a catalog.json)" = 600',
        "При восстановлении проверяй режим от имени рабочего пользователя.",
    ),
    (
        "link",
        "После переключения версии",
        "После переключения версий запросы дают 503. Восстанови current как относительную символьную ссылку на актуальный файл catalog.json. Сохрани файлы версий. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\nreadlink current выводит catalog.json без префикса /lab/.",
        "ln -sfn missing.json current",
        "Чем различаются readlink и readlink -f?",
        "ln -sfn catalog.json current",
        'test "$(readlink current)" = catalog.json',
        "Проверь цель ссылки до переключения. Для атомарной замены используй временную ссылку и rename.",
    ),
    (
        "config",
        "Сбой после правки",
        "После правки настройки не загружаются. Восстанови settings.json из рабочего снимка backup/settings.json без изменения исходного снимка. Сервис перечитывает настройки при обращении. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\nФайл settings.json должен побайтно совпасть с backup/settings.json.",
        "echo '{bad' > settings.json",
        "Сравни JSON с backup, проверь синтаксис.",
        "cp backup/settings.json .",
        "cmp settings.json backup/settings.json",
        "Проверка синтаксиса и схемы до публикации предотвратит неудачную конфигурацию.",
    ),
    (
        "stale",
        "Зелёный монитор",
        "Проверка готовности успешна, но пользователи видят старые данные. Переключи относительную ссылку current на catalog.json с ревизией 7. Сохрани old.json с ревизией 6. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\nДо переключения → только товар 12\nПосле → товары 12 и 18",
        "ln -sfn old.json current",
        "Сравни revision на диске и в ответе.",
        "ln -sfn catalog.json current",
        'test "$(readlink current)" = catalog.json && grep -q release old.json'.replace(
            "release", "revision"
        ),
        "Добавь проверку свежести данных. Живой процесс не гарантирует корректный ответ.",
    ),
    (
        "empty",
        "Пустая выгрузка",
        "После импорта каталог пуст. Сохрани исходную ошибочную выгрузку из catalog.json в rejected.json. Восстанови catalog.json из backup/catalog.json. Проверь ответ API. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\nВ rejected.json остаётся {\"items\":[]}, в восстановленном файле два товара.",
        """echo '{"items":[]}' > catalog.json""",
        "Сравни количество товаров и сохранённый снимок.",
        "mv catalog.json rejected.json\ncp backup/catalog.json .",
        """grep -Fq '"items":[]' rejected.json && cmp catalog.json backup/catalog.json""",
        "Публикуй выгрузку только после проверки полноты. Сохраняй вход для воспроизведения.",
    ),
    (
        "flag",
        "Окно работ закрыто",
        "Регламентные работы закончены. По коду service.py и журналу найди причину принудительного отказа. Выключи режим обслуживания без перезапуска, сохрани действующий процесс и его PID. Проверь на http://127.0.0.1:8080 оба пути. GET /catalog должен вернуть revision 7 и items [12,18], GET /ready — текст ready. Программу, start-api и backup не меняй.\nПример\nДо исправления → HTTP 503\nПосле → HTTP 200 от того же процесса",
        "touch maintenance",
        "Найди в обработчике условие принудительного отказа.",
        "mv maintenance maintenance.off",
        "test ! -e maintenance && test $(cat api.pid) = $(cat /tmp/origpid)",
        "Задай режиму обслуживания срок действия и наблюдай за ним отдельно.",
    ),
]:
    boot = (
        base
        + "\n"
        + setup
        + ("\nbash start-api\ncp api.pid /tmp/origpid" if slug != "dead" else "")
    )
    task(
        slug,
        name,
        symptom,
        "Каталог читается при каждом запросе. Доступны api.log, service.py, bash start-api и каталог backup.",
        hint,
        answer,
        check + post,
        boot,
    )
    from .spec import modules

    modules[-1]["items"][-1]["review"] = lesson

# Independent assessments for station 61: a stale settings source and a stale release symlink.
_stale_setup = base + """
echo '{"source":"old.json"}' > settings.json
bash start-api
cp api.pid /tmp/origpid"""
task("entry","Старая редакция каталога",
    "API отвечает 200, но покупатели видят revision 6 и только товар 12. Сравни ответ с backup/catalog.json и выясни, откуда сервис читает данные. Исправь настройку источника на current, не перезапуская процесс. Проверь /ready и /catalog: revision 7, items [12,18]. PID процесса сохрани, файлы backup и start-api не меняй.\nПример\nДо исправления ответ содержит revision 6, после — revision 7 и два товара.",
    "Сервис перечитывает settings.json при каждом запросе, но не меняет файл сам.",
    "Посмотри settings.json и target ссылки current. Верни source к current.",
    "echo '{\"source\":\"current\"}' > settings.json",
    check + "test $(cat api.pid) = $(cat /tmp/origpid)",
    _stale_setup)

_stale_link = base + """
ln -sfn old.json current
bash start-api
cp api.pid /tmp/origpid"""
task("exam","Ссылка на прошлую выгрузку",
    "Сервис отвечает 200, но отдаёт старую ревизию каталога. Восстанови относительную ссылку current на catalog.json с ревизией 7, сохранив old.json. Проверь оба пути и оставь тот же процесс API. Программу, start-api и backup не меняй.\nПример\nreadlink current выводит catalog.json, GET /catalog возвращает revision 7 и items [12,18].",
    "Проверь цель ссылки и фактический ответ API.",
    "ln -sfn catalog.json current",
    "ln -sfn catalog.json current",
    check + "test $(readlink current) = catalog.json && test $(cat api.pid) = $(cat /tmp/origpid)",
    _stale_link)
