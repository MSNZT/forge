from .spec import module, task, write

server = """from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data=json.dumps(dict(path=self.path,host=self.headers.get("Host"),
            request=self.headers.get("X-Request-ID"),ip=self.headers.get("X-Real-IP"))).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)
ThreadingHTTPServer(("127.0.0.1",9000),Handler).serve_forever()
"""
conf = """daemon off;
master_process off;
worker_processes 1;
error_log stderr error;
pid nginx.pid;
events { worker_connections 128; }
http {
    access_log off;
    client_body_temp_path body;
    proxy_temp_path proxy;
    fastcgi_temp_path fcgi;
    uwsgi_temp_path uwsgi;
    scgi_temp_path scgi;
    server {
        listen 127.0.0.1:8080;
        server_name _;
        include routes.conf;
    }
}
"""
boot = (
    write("origin.py", server)
    + "\n"
    + write("nginx.conf", conf)
    + """
mkdir assets
echo release-17 > assets/build.txt
nohup python3 origin.py </dev/null >origin.log 2>&1 &
for i in {1..30}; do curl -fs http://127.0.0.1:9000/ >/dev/null && break; sleep .1; done
curl -fs http://127.0.0.1:9000/ >/dev/null
"""
)
module(
    32,
    "Доставка и наблюдаемость",
    "Nginx перед приложением",
    "Маршрутизируй запросы через реальный обратный прокси.",
    """Покупатель запрашивает /assets/build.txt, а затем /api/orders. В браузере у обоих адресов одно имя сайта. На сервере файл можно отдать с диска, а заказы нужно запросить у программы. Оба запроса сначала принимает обратный прокси Nginx. На стенде его порт 8080, приложение уже запущено на 9000. Приложение возвращает в JSON полученный путь и несколько заголовков, поэтому можно посмотреть, что именно передал прокси.

Nginx выбирает location по пути без строки параметров. Точное правило для /ping сработает и для /ping?full=1, но не для /ping/. Среди обычных префиксов побеждает самый длинный подходящий. У proxy_pass важен даже последний слеш. Без части пути после порта исходный URI в нашем примере передаётся целиком. Если после порта указан путь, он заменяет совпавший префикс. Остаток пути и параметры сохраняются. Для местного файла директива root добавляет путь запроса к указанному каталогу.

От прокси к приложению идёт второй запрос. По умолчанию Host у него может отличаться от исходного. Переменная $host даёт имя без порта. На этом стенде $remote_addr содержит адрес прямого клиента. Присланный им X-Real-IP нельзя считать доказательством адреса. Директива proxy_set_header задаёт заголовок для приложения, а add_header добавляет заголовок в ответ клиенту. Чтобы связать обе стороны запроса, передай один и тот же $request_id. Параметр always нужен, когда заголовок должен попасть и в ответ с ошибкой.

Запиши в routes.conf только нужные правила location. В терминале выполни nginx -t -e stderr -p "$PWD/" -c nginx.conf. Для ручного опыта запусти nginx -e stderr -p "$PWD/" -c nginx.conf & и обратись через curl -i к своему пути на 127.0.0.1:8080. Сравни с прямым запросом на 9000. Для проверки размера тела пригодится client_max_body_size, где 1k означает 1024 байта. Перед автоматической проверкой останови свой экземпляр через kill -QUIT "$(cat nginx.pid)". Проверка сама запускает Nginx на том же порту.""",
    (
        'location = /ping {\n    default_type text/plain;\n    return 200 "pong";\n}',
        "Nginx сам вернёт pong для /ping и /ping?a=1. Запрос /ping/ не совпадает с точным правилом.",
    ),
    "Чем 502 отличается от 404 приложения?",
    "502 сообщает о проблеме прокси при получении корректного ответа от вышестоящего сервера. При 404 приложение или сам Nginx могли успешно обработать запрос, но не найти ресурс. Посмотри, кто сформировал ответ.",
    "python",
    boot,
)


def proxy(slug, title, goal, note, hint, answer, test):
    check = (
        """set -eu
nginx -t -q -e stderr -p "$PWD/" -c nginx.conf
nginx -e stderr -p "$PWD/" -c nginx.conf >proxy.log 2>&1 &
pid=$!
trap 'kill -QUIT "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for i in {1..40}; do curl -s http://127.0.0.1:8080/ >/dev/null && break; sleep .05; done
kill -0 "$pid" || { cat proxy.log; exit 1; }
python3 - <<'HTTP_CHECK'
import httpx,re
c=httpx.Client(base_url='http://127.0.0.1:8080',trust_env=False,timeout=2)
def read(url,**opts):
    r=c.get(url,**opts)
    assert r.status_code==200, (url,r.status_code)
    return r
"""
        + test
        + "\nHTTP_CHECK"
    )
    task(
        slug,
        title,
        goal,
        note,
        hint,
        answer,
        check,
        file="routes.conf",
        starter="# Вставь location внутри готового блока server\n",
    )


proxy(
    "health",
    "Быстрый ответ",
    "Только /health должен вернуть 200 и текст ok. Для /health/ и /healthz оставь 404.",
    "Точный маршрут не должен случайно поглощать похожие пути.",
    "Используй location = и return.",
    'location = /health { return 200 "ok"; }',
    """assert read('/health?x=1').text.strip()=='ok'
assert all(c.get(p).status_code==404 for p in ['/health/','/healthz'])""",
)
proxy(
    "prefix",
    "Путь без изменений",
    "Проксируй /api/ на 127.0.0.1:9000, сохраняя исходный путь, префикс и query. /outside должен дать 404.",
    "Наличие завершающего слеша у proxy_pass здесь изменит путь запроса.",
    "Оставь только схему, адрес и порт.",
    "location /api/ { proxy_pass http://127.0.0.1:9000; }",
    """for path in ['/api/v2/orders?limit=3','/api/x']:assert read(path).json()['path']==path
assert c.get('/outside').status_code==404""",
)
proxy(
    "rewrite",
    "Внешний префикс",
    "Проксируй /public/ на порт 9000 без префикса /public. Оставь вложенный путь, начальный / и параметры.",
    "Upstream может ничего не знать о публичной версии пути.",
    "Укажи / после номера порта.",
    "location /public/ { proxy_pass http://127.0.0.1:9000/; }",
    """for p in ['/orders/8?q=a','/v1/a','/']:assert read('/public'+p).json()['path']==p""",
)
proxy(
    "host",
    "Исходный хост",
    "Проксируй / на порт 9000. Передай имя исходного хоста через Host без номера порта.",
    "При отсутствии переопределения upstream обычно увидит адрес назначения прокси. Здесь разрешены только учебные имена.",
    "Примени proxy_set_header Host $host.",
    """location / {
    proxy_set_header Host $host;
    proxy_pass http://127.0.0.1:9000;
}""",
    """for name in ['shop.test','api.test']:
    assert read('/',headers={'Host':name+':8080'}).json()['host']==name""",
)
proxy(
    "request",
    "Общий идентификатор",
    "Проксируй / на порт 9000. Генерируй X-Request-ID из $request_id. Передай одинаковый ID в приложение и клиенту, независимо от входного заголовка.",
    "У ответа и исходящего запроса разные директивы настройки заголовков.",
    "Сочетай proxy_set_header и add_header.",
    """location / {
    proxy_set_header X-Request-ID $request_id;
    add_header X-Request-ID $request_id always;
    proxy_pass http://127.0.0.1:9000;
}""",
    """seen=set()
for _ in range(2):
    r=read('/',headers={'X-Request-ID':'client'})
    value=r.headers.get('x-request-id','')
    assert re.fullmatch('[a-f0-9]{32}',value) and value==r.json()['request']
    seen.add(value)
assert len(seen)==2""",
)
proxy(
    "client",
    "Адрес прямого клиента",
    "Проксируй / на порт 9000. Перезапиши X-Real-IP адресом TCP-клиента из переменной Nginx.",
    "Заголовок из исходного запроса может быть произвольным. Здесь TCP-клиентом всегда будет локальная проверка.",
    "Применяй $remote_addr.",
    """location / {
    proxy_set_header X-Real-IP $remote_addr;
    proxy_pass http://127.0.0.1:9000;
}""",
    """assert read('/',headers={'X-Real-IP':'example'}).json()['ip']=='127.0.0.1'
assert read('/hello').json()['ip']=='127.0.0.1'""",
)
proxy(
    "static",
    "Статика без приложения",
    "Отдавай /assets/build.txt из файла assets/build.txt, неизвестные файлы под /assets/ — 404. Остальные запросы отправляй на 9000 без изменения пути.",
    "root добавляет URI к корню. Текущий префикс Nginx уже указывает на рабочую директорию.",
    "Для /assets/ достаточно root .; а для / нужен proxy_pass.",
    """location /assets/ { root .; }
location / { proxy_pass http://127.0.0.1:9000; }""",
    """assert read('/assets/build.txt').text.strip()=='release-17'
assert c.get('/assets/missing').status_code==404
assert read('/checkout').json()['path']=='/checkout'""",
)
proxy(
    "body",
    "Ограничение тела",
    "Ограничь тело запроса к /upload до 1 КиБ. Проксируй допустимые запросы на 9000. Для 1025 байт ожидается 413, для 1024 байт ожидается 501, потому что учебный upstream не поддерживает POST.",
    "Две разные ошибки позволяют проверить, дошёл ли запрос до приложения. Ограничение у края уменьшает лишнюю передачу данных.",
    "Применяй client_max_body_size 1k в location.",
    """location = /upload {
    client_max_body_size 1k;
    proxy_pass http://127.0.0.1:9000;
}""",
    """assert c.post('/upload',content=b'a'*1025).status_code==413
assert c.post('/upload',content=b'a'*1024).status_code==501""",
)

proxy("entry", "Каталог и его версия",
      "В routes.conf настрой точный путь /release с кодом 200 и телом v8. Для /products без завершающего слеша верни 404. Весь префикс /products/ направляй на 127.0.0.1:9000, сохраняя исходный путь и параметры. На прочих путях нужен 404.",
      "Сравни точный путь и префикс.", "Проверь URI на стороне приложения.",
      """location = /release { return 200 "v8"; }
location = /products { return 404; }
location /products/ { proxy_pass http://127.0.0.1:9000; }""",
      """for url in ['/release', '/release?v=1']:
    assert read(url).text.strip()=='v8', 'Проверь локальный ответ'
for path in ['/products/42?currency=rub','/products/list?page=1&limit=2']:
    assert read(path).json()['path']==path, 'Приложение должно получить полный путь'
for url in ['/release/', '/release-old', '/other', '/products', '/products2/']:
    assert c.get(url).status_code==404, url""")

proxy("exam","Перенос внешнего API",
      "В routes.conf направь /mobile/ на 127.0.0.1:9000. Передавай вместо /mobile/ префикс /v2/ с тем же продолжением пути и параметрами. Приложение должно получать Host со значением catalog.internal и X-Real-IP с адресом прямого TCP-клиента. Запросы вне /mobile/ должны давать 404, кроме /mobile без слеша, который не проверяется.",
      "Проверь границу префикса.", "Сверь путь и заголовки на стороне приложения.",
      """location /mobile/ {
    proxy_set_header Host catalog.internal;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_pass http://127.0.0.1:9000/v2/;
}""",
      """for suffix in ['orders/7?view=short', 'items?tag=a&tag=b','']:
    data=read('/mobile/'+suffix,headers={'Host':'store.test','X-Real-IP':'192.0.2.35'}).json()
    assert data['path']=='/v2/'+suffix, 'Проверь замену префикса'
    assert data['host']=='catalog.internal', 'Проверь Host'
    assert data['ip']=='127.0.0.1', 'Передай адрес прямого клиента'
for path in ['/v2/orders','/mobile-extra/a','/']:
    assert c.get(path).status_code==404, path""")
