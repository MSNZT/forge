from .spec import module, task, write

module(
    61,
    "Инциденты",
    "Смена • сервис каталога",
    "Сначала локализуй сбой, затем восстанови работу с минимальным изменением.",
    """В начале смены есть симптом, но причина неизвестна. Зафиксируй время и влияние на клиента. Проверь один типичный запрос, затем отдельный сигнал готовности. Если TCP-соединение не установлено, начинай с процесса и порта. Если пришёл 503, запрос уже дошёл до HTTP-сервера. Ищи, почему тот отказывается обслуживать.

В этой лаборатории один процесс читает настройки и данные при каждом запросе. Перезапуск нужен только при остановке или смене порта. Журнал пишется в api.log, запуск через bash start-api. Открой cat service.py, чтобы увидеть поведение. Рядом есть контрольные данные в backup. Не изменяй программу и резервную копию. Дежурный может смотреть конфигурацию, права, активные процессы и версии файлов. Проверка ждёт правильный ответ и сохранность исходников.

Сделай одно обратимое изменение. Повтори исходный запрос и проверь готовность, затем убедись, что ошибка исчезла из новых записей. В реальной смене фиксируй время следующего сообщения команде. Не обещай срок исправления до проверки гипотезы.

После восстановления запиши в заметках влияние, последовательность событий, причину и профилактику. Хорошее действие проверяемо. Например, добавь в выпуск запрос к новой версии каталога до переключения ссылки и протестируй возврат на предыдущую версию.""",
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
echo $! > api.pid
sleep .25"""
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
        "Сразу после релиза клиент получает отказ TCP. Оставь один процесс API на штатном порту.",
        "echo 8088 > port",
        "Сопоставь ss -lnt, port и api.pid.",
        "kill $(cat api.pid)\necho 8080 > port\nbash start-api",
        "test $(cat port) = 8080 && ! curl -s http://127.0.0.1:8088/ready",
        "Конфигурацию сокета считывают при запуске. В выпуск добавь проверку соответствия порта клиента и сервера.",
    ),
    (
        "dead",
        "Ночная остановка",
        "Монитор потерял обе ручки. Восстанови процесс штатным скриптом.",
        "echo 'exit 1: worker stopped' > api.log",
        "Сопоставь ps и журнал запуска.",
        "bash start-api",
        "kill -0 $(cat api.pid)",
        "Мониторинг процесса стоит дополнить внешней проверкой доступности. Настрой ограничение частоты рестартов.",
    ),
    (
        "perm",
        "Ошибка чтения",
        "После переноса файлов сервер возвращает 503. Данные должны быть доступны владельцу на чтение и запись, остальным доступ закрыт.",
        "chmod 000 catalog.json",
        "Проверь владельца и режим файла, на который указывает ссылка.",
        "chmod 600 catalog.json",
        'test "$(stat -c %a catalog.json)" = 600',
        "При восстановлении проверяй режим от имени рабочего пользователя.",
    ),
    (
        "link",
        "После переключения версии",
        "Вместо каталога клиенты видят 503. Восстанови относительную ссылку current на рабочую версию.",
        "ln -sfn missing.json current",
        "Чем различаются readlink и readlink -f?",
        "ln -sfn catalog.json current",
        'test "$(readlink current)" = catalog.json',
        "Проверь цель ссылки до переключения. Для атомарной замены используй временную ссылку и rename.",
    ),
    (
        "config",
        "Сбой после правки",
        "Обе ручки отвечают 503. Верни настройки из последнего рабочего снимка.",
        "echo '{bad' > settings.json",
        "Сравни JSON с backup, проверь синтаксис.",
        "cp backup/settings.json .",
        "cmp settings.json backup/settings.json",
        "Проверка синтаксиса и схемы до публикации предотвратит неудачную конфигурацию.",
    ),
    (
        "stale",
        "Зелёный монитор",
        "Готовность успешна, но пользователи видят устаревшие товары. Переключи current на версию 7, сохрани старую версию.",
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
        "После ночного импорта API перестал отвечать успешно. Верни данные из снимка, сохрани ошибочную выгрузку как rejected.json.",
        """echo '{"items":[]}' > catalog.json""",
        "Сравни количество товаров и сохранённый снимок.",
        "mv catalog.json rejected.json\ncp backup/catalog.json .",
        """grep -Fq '"items":[]' rejected.json && cmp catalog.json backup/catalog.json""",
        "Публикуй выгрузку только после проверки полноты. Сохраняй вход для воспроизведения.",
    ),
    (
        "flag",
        "Окно работ закрыто",
        "Регламентные работы закончены, запросы всё ещё отклоняются. Отключи режим обслуживания без перезапуска.",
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
        symptom
        + " Цель — GET http://127.0.0.1:8080/catalog с revision 7 и товарами [12,18], /ready должен отвечать ready. Программу и backup не меняй.",
        "Каталог читается при каждом запросе. Доступны api.log, service.py, bash start-api и каталог backup.",
        hint,
        answer,
        check + post,
        boot,
    )
    from .spec import modules

    modules[-1]["items"][-1]["review"] = lesson
