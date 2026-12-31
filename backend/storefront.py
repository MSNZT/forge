"""One loopback HTTP service for HTTP lessons and on-call exercises."""
from .spec import module, modules, task, write
import hashlib

service = r'''import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import psycopg
import redis

cache = redis.Redis(decode_responses=True)

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data=None, tag=None, source=None):
        body = json.dumps(data).encode() if data is not None else b""
        self.send_response(status)
        self.send_header("X-Lab-PID", str(os.getpid()))
        if tag:
            self.send_header("ETag", tag)
            self.send_header("Cache-Control", "private, no-cache")
        if source:
            self.send_header("X-Source", source)
        if status != 304:
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Type","application/json")
        self.end_headers()
        if self.command != "HEAD" and body:
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if self.path == "/live":
            return self.reply(200, {"live":True})
        if self.path not in ("/items/42","/items/77","/items/85"):
            return self.reply(404, {"error":"unknown path"})
        item_id = int(self.path.split("/")[-1])
        try:
            config = json.loads(Path("settings.json").read_text())
            key = "product:" + str(item_id)
            value = cache.get(key)
            source = "redis"
            if value is None:
                source = "postgres"
                with psycopg.connect(dbname=config["database"]) as db:
                    row = db.execute("SELECT price,revision FROM products WHERE id=%s",(item_id,)).fetchone()
                if not row:
                    return self.reply(404, {"error":"item missing"},source=source)
                value = json.dumps({"price":row[0],"revision":row[1]})
                cache.set(key,value,ex=config["ttl"])
            doc = json.loads(value)
            tag = '"item-%s-r%s"' % (item_id,doc["revision"])
            if self.headers.get("If-None-Match") in (tag,"*"):
                return self.reply(304,tag=tag,source=source)
            self.reply(200,doc,tag,source)
        except Exception as e:
            self.log_error("item %s: %s",item_id,e)
            self.reply(503,{"error":"unavailable"})

print("listening on 8090",flush=True)
HTTPServer(("127.0.0.1",8090),Handler).serve_forever()
'''
schema = """CREATE TABLE products(id int PRIMARY KEY, price int NOT NULL, revision int NOT NULL);
INSERT INTO products VALUES(42,1000,8),(77,450,3),(85,0,1);"""
base = "\n".join([
    write("catalog.py",service),write("settings.json",'{"database":"postgres","ttl":300}'),
    write("products.sql",schema),"psql -X -v ON_ERROR_STOP=1 -f products.sql",
    "redis-cli SET session:17 active >/dev/null",
    "redis-cli SET cart:17 '42,77' >/dev/null",
])
launch = """
python3 -u catalog.py </dev/null >catalog.log 2>&1 &
echo $! > catalog.pid
for i in {1..60}; do
    if curl -fsS http://127.0.0.1:8090/live >/dev/null 2>&1; then break; fi
    sleep .05
done
curl -fsS http://127.0.0.1:8090/live >/dev/null || { cat catalog.log; exit 1; }
"""
url="http://127.0.0.1:8090/items/42"

module(101,"HTTP","Как браузер проверяет свежесть цены",
       "Прочитай HTTP-ответ, сохрани метку версии и узнай, когда можно повторно использовать старое тело.",
       """Ресурс — то, к чему обращается клиент по адресу. Представление — данные, которые сервер возвращает для этого ресурса. Например, адрес товара /items/42 сохраняется после изменения цены, а JSON в ответе меняется. Чтобы не передавать одни и те же данные при каждом обращении, клиент может хранить последнюю полученную версию и спрашивать сервер, актуальна ли она.

Запусти пример дважды. До пустой строки идут статус и заголовки, после неё — JSON. Для товара 42 начальная цена 1000, редакция 8. Заголовок X-Source показывает, откуда приложение взяло товар. При первом обращении на свежем стенде это postgres, при следующем обычно redis. Оба раза клиент получает 200. Два запуска curl ничего не знают друг о друге, поэтому сервер не знает, что у клиента есть копия.

Для условного GET есть два полезных исхода. При 304 сохрани прежнее тело. При 200 замени локальную пару из тела и метки только после успешной передачи. Файл последнего сетевого ответа и сохранённая карточка выполняют разные роли. В задании reply.json содержит только данные текущей попытки.

При отсутствии ключа product:ID приложение читает price и revision из таблицы products и на 300 секунд записывает их в Redis. Метка строится из номера товара и revision. Если изменить только цену, даже после удаления ключа приложение заново создаст прежнюю метку. Клиент с этой меткой продолжит получать 304. Поэтому цена и ревизия должны меняться вместе в одном UPDATE.

Метод HEAD через curl -I получает заголовки без тела. Для GET ключ -D сохраняет заголовки отдельно, -o — тело. В ответе HTTP/1.x строки обычно оканчиваются на CR и LF. Когда читаешь ETag из файла заголовков, убери символ возврата каретки через tr -d '\\r', сохранив кавычки. Наш учебный обработчик распознаёт одну точную метку или звёздочку. Списки меток он не разбирает.""",
       ("curl -si "+url, "Ищи ETag, Cache-Control и X-Source. Вызов curl без параметров не запоминает ответ для следующей команды. Роль браузера в этом упражнении выполняешь ты."),
       "Можно ли получить 304 со старой ценой, если PostgreSQL уже обновился?",
       "Да. Сервер может сравнить метку с устаревшей копией в Redis. Тогда он не увидит новое состояние. При расследовании проверяй каждый уровень отдельно.",
       env="both",setup=base+launch)
modules[-1]["extra_schema"]=schema

task("body","Разобрать ответ",
    "Выполни GET http://127.0.0.1:8090/items/42. Сохрани строку статуса и все заголовки в /lab/headers, исходное тело JSON в /lab/body. Не смешивай данные двух файлов.\nПример\nВ headers есть ETag: \"item-42-r8\"\nВ body у товара price = 1000 и revision = 8",
    "В браузере эти части видны на вкладке сети. В терминале за них отвечают разные опции curl.",
    "Сочетай -D и -o.",
    "curl -sS -D headers -o body "+url,
    """grep -Eq '^HTTP/[^ ]+ 200' headers && grep -iq '^ETag: "item-42-r8"' headers && grep -iq '^Cache-Control: private, no-cache' headers && test -s body && jq -e '. == {"price":1000,"revision":8}' body""")

task("etag","Сохранить версию",
    "Создай /lab/version. Вызов bash version URL должен выполнить GET и вывести одной строкой значение заголовка ETag. Сохрани двойные кавычки, удали имя поля, пробел после двоеточия и символ возврата каретки. Адрес берётся из первого аргумента.\nПример\nbash version http://127.0.0.1:8090/items/77\n\"item-77-r3\"",
    "Передавай адрес первым аргументом. Имена заголовков сравнивай без учёта регистра.",
    "Используй curl -sSI, tr и awk. У меток этого сервиса нет пробелов.",
    r"""cat > version <<'END'
curl -sSI "$1" | tr -d '\r' | awk 'tolower($1)=="etag:" {print $2}'
END""",
    """test "$(bash version http://127.0.0.1:8090/items/42)" = '"item-42-r8"' && test "$(bash version http://127.0.0.1:8090/items/77)" = '"item-77-r3"' """)

task("conditional","Спросить, что изменилось",
    "Создай /lab/poll. Вызов bash poll URL ETAG отправляет GET с заголовком If-None-Match, значение которого целиком передано вторым аргументом. Для каждой попытки заново запиши статус и заголовки в reply.h, тело в reply.json. При 304 оставь пустой файл reply.json. Напечатай только три цифры статуса.\nПример\nbash poll http://127.0.0.1:8090/items/42 '\"item-42-r8\"' → 304\nbash poll http://127.0.0.1:8090/items/42 '\"item-42-r7\"' → 200",
    "Для проверки меняются товар и версия. Предыдущее тело в этой задаче хранится отдельно от файла нового ответа.",
    """Используй -H "If-None-Match: $2", -w '%{http_code}' и направь тело через >.""",
    """cat > poll <<'END'
: > reply.json
curl -sS -D reply.h -o reply.json -w '%{http_code}' -H "If-None-Match: $2" "$1"
END""",
    """set -e
for pair in 42:8 77:3; do
  id=${pair%:*}; rev=${pair#*:}; address=http://127.0.0.1:8090/items/$id
  test "$(bash poll "$address" '"old"')" = 200
  grep -Eq '^HTTP/[^ ]+ 200' reply.h
  test -s reply.json
  if [ "$id" = 42 ]; then price=1000; else price=450; fi
  jq -e ".revision == $rev and .price == $price" reply.json >/dev/null
  tag=$(printf '"item-%s-r%s"' "$id" "$rev")
  test "$(bash poll "$address" "$tag")" = 304
  grep -Eq '^HTTP/[^ ]+ 304' reply.h
  test -f reply.json
  test ! -s reply.json
done""")

task("change","Изменение на двух уровнях",
    "Сохрани тело GET http://127.0.0.1:8090/items/42 в before.json. В базе postgres в таблице products измени цену товара 42 на 1100 и увеличь revision на единицу. После записи удали из Redis только ключ product:42. Повтори GET, сохрани тело в after.json и заголовки в after.h. Остальные товары оставь без изменений.\nПример\nbefore.json → price 1000, revision 8\nafter.json → price 1100, revision 9\nafter.h → ETag: \"item-42-r9\"",
    "После записи цены нужно обновить метку и убрать устаревшую копию.",
    "Проверь таблицу products, затем используй UPDATE, redis-cli DEL и GET.",
    """curl -sS http://127.0.0.1:8090/items/42 > before.json
psql -c 'UPDATE products SET price=1100, revision=revision+1 WHERE id=42 AND revision=8'
redis-cli DEL product:42
curl -sS -D after.h http://127.0.0.1:8090/items/42 > after.json""",
    """set -e
test -s before.json
test -s after.json
jq -e '.price==1000 and .revision==8' before.json
jq -e '.price==1100 and .revision==9' after.json
grep -iq '^ETag: "item-42-r9"' after.h
test "$(psql -Atc 'SELECT id,price,revision FROM products ORDER BY id')" = "$(printf '42|1100|9\\n77|450|3\\n85|0|1')"
curl -fsS -H 'If-None-Match: "item-42-r8"' http://127.0.0.1:8090/items/42 | jq -e '.price==1100 and .revision==9'""")

task("entry","Цена без повторной загрузки",
    "Запроси GET /items/85 у 127.0.0.1:8090. Сохрани тело в free.json и заголовки в first.h. Отправь второй GET с меткой из первого ответа в If-None-Match. Запиши заголовки ответа 304 в confirm.h. Цену и версию в базе не меняй.",
    "Нулевая цена не означает отсутствие товара.","Метка передаётся вместе с кавычками.",
    r"""addr=http://127.0.0.1:8090/items/85
curl -fsS -D first.h "$addr" > free.json
tag=$(tr -d '\r' < first.h | awk 'tolower($1)=="etag:" {print $2}')
curl -fsS -H "If-None-Match: $tag" -D confirm.h -o /dev/null "$addr" """,
    r"""set -eu
jq -es 'length==1 and .[0]=={"price":0,"revision":1}' free.json >/dev/null
grep -Eq '^HTTP/[^ ]+ 200' first.h
grep -Eq '^HTTP/[^ ]+ 304' confirm.h
for f in first.h confirm.h; do grep -iq '^ETag: "item-85-r1"' "$f"; done
grep -q 'GET /items/85 HTTP/.* 304' catalog.log
test "$(psql -XAtc 'SELECT price,revision FROM products WHERE id=85')" = '0|1'""")

task("exam","Сохранить локальную карточку",
    "Напиши файл refresh. Вызов bash refresh URL ETAG ФАЙЛ отправляет GET с If-None-Match из ETAG. При 200 замени ФАЙЛ телом ответа и напечатай новую метку с кавычками. При 304 сохрани файл без изменений и напечатай прежнюю метку. При 404 или сбое соединения сохрани файл, заверши с ошибкой и не выводи ничего в stdout. Для эксперимента используй http://127.0.0.1:8090/items/77.",
    "Различай файл нового ответа и локальную копию.","При 304 клиенту понадобится прежнее тело.",
    r"""cat > refresh <<'END'
set -eu
tmp=$(mktemp "$3.tmp.XXXXXX")
trap 'rm -f "$tmp" "$tmp.h"' EXIT
code=$(curl -sS --max-time 3 -H "If-None-Match: $2" -D "$tmp.h" -o "$tmp" -w '%{http_code}' "$1")
case "$code" in
  200)
    tag=$(tr -d '\r' < "$tmp.h" | awk 'tolower($1)=="etag:" {print $2}')
    test -n "$tag"
    mv -- "$tmp" "$3"
    echo "$tag" ;;
  304) echo "$2" ;;
  *) exit 1 ;;
esac
END""",
    r"""set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
out="$d/saved item"
root=http://127.0.0.1:8090/items
for row in '77 3 450' '42 8 1000' '85 1 0'; do
  read -r id rev price <<< "$row"
  tag=$(printf '"item-%s-r%s"' "$id" "$rev")
  echo previous > "$out"
  bash refresh "$root/$id" '"older"' "$out" > "$d/tag"
  test "$(cat "$d/tag")" = "$tag"
  jq -es --argjson p "$price" --argjson r "$rev" 'length==1 and .[0]=={price:$p,revision:$r}' "$out" >/dev/null
  echo "  " >> "$out"
  cp "$out" "$d/before"
  bash refresh "$root/$id" "$tag" "$out" > "$d/tag"
  test "$(cat "$d/tag")" = "$tag"
  cmp "$out" "$d/before"
  grep -q "GET /items/$id HTTP/.* 304" catalog.log
done
for url in "$root/999" http://127.0.0.1:8091/items/77; do
  if bash refresh "$url" "$tag" "$out" > "$d/tag"; then exit 1; fi
  test ! -s "$d/tag"
  cmp "$out" "$d/before"
done""")

module(100,"Инциденты","Смена · цена на витрине",
    "Восстанови карточки магазина. Сохрани корзину, сессию и новые заказы.",
    """На витрине чай стоит 900, на кассе 1000. Есть как минимум две версии событий. На витрине осталась старая копия либо приложение получает старую цену при каждом новом чтении. Очистка всего кеша помешает различить их и заденет корзину покупателя. Начни с одной карточки и сохрани наблюдения до изменения данных.

Программа catalog.py слушает порт 8090. У /live нет обращения к товару. В запросе /items/42 заголовок X-Source показывает, откуда взят ответ, ETag содержит редакцию. Сначала прочитай настройки и посмотри тип и срок жизни ключа. Даже обычный GET может заполнить пустой кеш. Если нужен снимок до запроса, проверь Redis первым.

При найденном ключе приложение читает из него JSON. При промахе берёт строку из базы, указанной в settings.json, и записывает копию со сроком ttl. Рабочая база здесь postgres, нормальный срок 300 секунд. Если программа смотрит в preview, удаление одной старой записи приведёт к загрузке другой старой записи. Если срок задан неверно, ошибку может дать именно запись в Redis. Так соседняя карточка, уже лежащая в кеше, продолжит работать.

Посмотри redis-cli TYPE перед GET. У значения типа hash поля читаются командой HGETALL. Неподходящий тип и повреждённый JSON дают разные сообщения в catalog.log. Если исходные данные нужны для разбора, перенеси ключ через RENAME под свободное имя, указанное в условии. TTL, равный -1, означает отсутствие срока, -2 — отсутствие ключа. Нулевая цена товара 85 допустима.

Архив shop.dump сделан до импорта. После него могли появиться новые заказы. Создай отдельную базу для восстановления через createdb и загрузи копию в неё с pg_restore --exit-on-error -d. Сравни таблицы по ключу. Для переноса одной строки между базами можно передать результат COPY (SELECT …) TO STDOUT WITH CSV на вход COPY products FROM STDIN WITH CSV. Сохрани порядок столбцов, проверь обе стороны конвейера и сохрани более свежие заказы.

После ремонта проверь цену и редакцию, затем запроси карточку ещё раз. При повторном запросе ожидается X-Source со значением redis. В рабочей базе у 42 цена 1000 и редакция 8, у 77 — 450 и 3, у 85 — 0 и 1. В этой смене программа перечитывает настройки на каждый запрос. Действующий процесс, корзина и сессия должны сохраниться.""",
    ("cat settings.json\nredis-cli TYPE product:42\nredis-cli TTL product:42\ncurl -si "+url+"\ntail catalog.log\npsql -d postgres -c 'TABLE products'",
     "Сравни исходный тип и срок записи, код ответа, заголовок X-Source и значение в базе. При отсутствии ключа первый запрос сам наполнит кеш."),
    "У товара 77 правильная цена. Можно ли исключить ошибку конфигурации?",
    "Нет. Карточка 77 могла сохраниться в Redis до сбоя. Проверь источник ответа и поведение товара, для которого копии ещё нет.",
    env="both",setup=base)
modules[-1]["extra_schema"]=schema

verify = """python3 - <<'CHECK'
from pathlib import Path
from urllib.request import urlopen
import json, redis, psycopg, hashlib
assert hashlib.sha256(Path('catalog.py').read_bytes()).hexdigest()==%r, 'Верни исходную программу'
assert json.loads(Path('settings.json').read_text())=={'database':'postgres','ttl':300}, 'Проверь действующие настройки'
cache=redis.Redis(decode_responses=True)
if %r == "format":
    assert cache.type("evidence:42")=="hash" and cache.hgetall("evidence:42")=={"price":"1000","revision":"8"}, 'Сохрани исходную запись в evidence:42'
assert cache.get('cart:17')=='42,77' and cache.get('session:17')=='active', 'Пострадала корзина или сессия'
with psycopg.connect() as c:
    assert c.execute("SELECT * FROM products ORDER BY id").fetchall()==[(42,1000,8),(77,450,3),(85,0,1)], 'Сверь карточки с журналом цен'
    assert c.execute("SELECT id,client_id,amount,status,day::text FROM orders ORDER BY id").fetchall()==%r, 'Изменились заказы'
for i,price,rev in [(42,1000,8),(77,450,3),(85,0,1)]:
    for attempt in range(2):
        with urlopen(f'http://127.0.0.1:8090/items/{i}',timeout=2) as r:
            assert r.headers.get("X-Lab-PID")==Path("catalog.pid").read_text().strip(), "Процесс был заменён"
            assert json.load(r)=={'price':price,'revision':rev}, f'Проверь товар {i}'
            assert r.headers.get('ETag')==f'"item-{i}-r{rev}"'
            if attempt: assert r.headers.get('X-Source')=='redis', 'Нет попадания в кеш'
    assert 0<cache.ttl(f'product:{i}')<=300, f'Проверь TTL товара {i}'
CHECK"""
orders=[(1,1,100,'paid','2026-01-01'),(2,2,200,'new','2026-01-02'),(3,1,300,'paid','2026-01-03'),(4,3,200,'paid','2026-01-03'),(5,3,200,'cancelled','2026-01-03'),(6,1,100,'paid','2026-01-03')]
digest=hashlib.sha256((service.strip("\n")+"\n").encode()).hexdigest()

def incident(slug,title,symptom,setup,hint,answer,review,*,late=False):
    goal=symptom+""" Проверь http://127.0.0.1:8090/items/42 и /items/77. Нужны цены 1000 и 450, редакции 8 и 3. Бесплатный товар 85 должен остаться доступным. Рабочая БД postgres, TTL 300 с. Сохрани заказы, корзину и сессию. Код и процесс не меняй. При повторном запросе к каждой карточке ожидается X-Source: redis. Доступны catalog.log, catalog.py, settings.json, psql и redis-cli.
Пример
GET /items/42 → {"price":1000,"revision":8}
GET /items/77 → {"price":450,"revision":3}
GET /items/85 → {"price":0,"revision":1}"""
    expected=orders+([(7,4,700,'paid','2026-01-05')] if late else [])
    task(slug,title,goal,"Воспроизведи запрос, прочитай последнюю ошибку и сравни данные из двух хранилищ.",
         hint,answer,verify % (digest,slug,expected),setup+launch)
    modules[-1]["items"][-1]["review"]=review

incident("stale","Касса дороже витрины",
    "После изменения прайса на странице чая остаётся 900 рублей. Ошибок HTTP нет.",
    """redis-cli SET product:42 '{"price":900,"revision":7}' >/dev/null""",
    "Сравни редакцию в Redis и в таблице products.",
    "redis-cli DEL product:42",
    "В кеше осталась старая копия без срока. После фиксации новой цены удаляй соответствующий ключ и отслеживай записи без TTL.")

incident("format","Недоступна одна карточка",
    "После запуска выгрузки у товара 42 ошибка 503. В соседнем разделе всё работает. Сохрани проблемную запись Redis целиком под именем evidence:42 для разбора с командой импорта.",
    """redis-cli HSET product:42 price 1000 revision 8 >/dev/null""",
    "Сравни TYPE с командой чтения в catalog.py. RENAME перенесёт ключ без изменения его типа.",
    "redis-cli RENAME product:42 evidence:42",
    "Две программы использовали одно имя для разных форматов. Согласуй тип записи, при несовместимом изменении раздели версии ключей.")

incident("cold","Пропали новые просмотры",
    "Популярный товар 77 открывается. Остальные карточки возвращают 503. До изменения настроек всё работало.",
    """redis-cli SET product:77 '{"price":450,"revision":3}' EX 300 >/dev/null
echo '{"database":"postgres","ttl":0}' > settings.json""",
    "Посмотри причину отказа в catalog.log после запроса отсутствующего ключа. Redis требует положительное EX.",
    """jq '.ttl=300' settings.json > fixed && mv fixed settings.json""",
    "При попадании в кеш ветка записи не исполнялась. На выпуске проверяй и попадание, и промах. Проверяй диапазон TTL при чтении конфигурации.")

incident("source","Вчерашняя витрина",
    "После переключения окружений оба товара подешевели. Даже повторное чтение с пустым кешем даёт старые цены.",
    """createdb preview
psql -d preview -f products.sql
psql -d preview -c 'UPDATE products SET price=price-100,revision=revision-1 WHERE id IN (42,77)'
echo '{"database":"preview","ttl":300}' > settings.json
redis-cli SET product:42 '{"price":900,"revision":7}' EX 300 >/dev/null
redis-cli SET product:77 '{"price":350,"revision":2}' EX 300 >/dev/null""",
    "Сначала исправь источник в настройках, затем отзови старые копии.",
    """jq '.database="postgres"' settings.json > fixed && mv fixed settings.json
redis-cli DEL product:42 product:77""",
    "Приложение читало тестовую базу и повторно наполняло кеш. Сначала исправь источник, затем очищай затронутые ключи.")

incident("missing","Чай исчез после импорта",
    "После импорта товар 42 отвечает 404. Есть копия shop.dump до импорта. Заказ 7 поступил после копии. Верни товар 42 из копии. Не перезаписывай рабочую базу.",
    """pg_dump -Fc -d postgres -f shop.dump
psql -v ON_ERROR_STOP=1 -c "DELETE FROM products WHERE id=42; INSERT INTO orders VALUES(7,4,700,'paid','2026-01-05')" """,
    "Восстанови shop.dump в отдельную базу и перенеси только удалённую строку.",
    """createdb recovery
pg_restore --exit-on-error --single-transaction -d recovery shop.dump
set -o pipefail
psql -d recovery -c 'COPY (SELECT * FROM products WHERE id=42) TO STDOUT WITH CSV' | psql -d postgres -c 'COPY products FROM STDIN WITH CSV'""",
    "После снимка магазин продолжал принимать заказы. Восстановление рядом позволило вернуть карточку, не потеряв покупку. Перед импортом проверяй список исчезающих товаров.",late=True)

# Assessment cases reuse the live verifier without adding a review to a practice task.
constraints = (
    " Адреса карточек — http://127.0.0.1:8090/items/42, /items/77 и /items/85."
    " Правильные пары цены и редакции для них — 1000 и 8, 450 и 3, 0 и 1."
    " Сохрани корзину, сессию, заказы, исходный код и запущенный процесс."
    " Рабочая БД postgres, срок кеша 300 секунд."
)
task("entry","Ошибка на бесплатном товаре",
    "Витрина отдаёт 503 для бесплатного товара 85. Сохрани исходное значение product:85 без изменений под ключом evidence:85 и восстанови выдачу всех карточек."+constraints,
    "Проверь, как приложение читает значение.","Посмотри последние события в журнале.",
    "redis-cli RENAME product:85 evidence:85",
    """set -eu
test "$(redis-cli --raw GET evidence:85)" = 'price=0;revision=1' || { echo 'Сохрани исходную запись'; exit 1; }
"""+verify % (digest,"entry",orders),
    """redis-cli SET product:85 'price=0;revision=1' >/dev/null"""+launch)

task("exam","Пропажа, которую скрывал кеш",
    "После импорта на витрине видна старая цена товара 77, но в postgres его уже нет. У товара 85 тоже неверная цена. Восстанови shop.dump в отдельную базу recovery и верни из неё товар 77. Исправь выдачу всех карточек. Не потеряй заказ 7, принятый после создания копии."+constraints,
    "Сверь ответ с источником и состоянием кеша.","Работай с копией в отдельной базе.",
    """createdb recovery
pg_restore --exit-on-error --single-transaction -d recovery shop.dump
set -o pipefail
psql -X -v ON_ERROR_STOP=1 -d recovery -c 'COPY (SELECT * FROM products WHERE id=77) TO STDOUT WITH CSV' |
psql -X -v ON_ERROR_STOP=1 -d postgres -c 'COPY products FROM STDIN WITH CSV'
redis-cli DEL product:77 product:85""",
    """set -eu
test "$(psql -XAt -d recovery -c 'SELECT id,price,revision FROM products ORDER BY id')" = "$(printf '42|1000|8\\n77|450|3\\n85|0|1')"
test "$(psql -XAt -d recovery -c 'SELECT count(*) FROM orders')" = 6
"""+verify % (digest,"exam",orders+[(7,4,700,'paid','2026-01-05')]),
    """pg_dump -Fc -d postgres -f shop.dump
psql -X -v ON_ERROR_STOP=1 -d postgres -c "DELETE FROM products WHERE id=77; INSERT INTO orders VALUES(7,4,700,'paid','2026-01-05')"
redis-cli SET product:77 '{"price":350,"revision":2}' >/dev/null
redis-cli SET product:85 '{"price":1,"revision":0}' >/dev/null"""+launch)
