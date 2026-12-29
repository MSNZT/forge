"""Hands-on Redis inspection and PostgreSQL restore exercises."""
from .spec import module, task

module(98, "Данные сервиса", "Redis с первой команды",
       "Прочитай ключ, отличи отсутствие значения от нуля и обнови только нужную копию.",
       """Покупатель видит на странице цену 900 рублей. На кассе просят 1000. Оба экрана могут честно показывать то, что им вернули. Касса читает карточку из базы, а сайт берёт копию, сделанную до изменения цены. Такую временную копию называют кешем.

Открой терминал и выполни redis-cli PING. Ответ PONG означает, что Redis доступен. Теперь попробуй redis-cli GET price:42. В этой лаборатории цены в рублях. Двоеточие в price:42 помогает человеку разделить название и номер товара. Для Redis это один ключ. Попробуй redis-cli GET price:77 и сравни с запросом price:999. Ноль — настоящая цена бесплатного образца. Если терминал вывел пустую строку, уточни наличие ключа через EXISTS.

Сначала выясни тип значения командой TYPE. Строку читают через GET. У карточки типа hash есть отдельные поля, например name и available. Через HGET можно достать одно поле, через HSET изменить его, сохранив соседние. Ошибка WRONGTYPE означает, что команда не подходит к текущему типу. Сначала узнай, какой формат ожидает приложение.

Сколько ещё проживёт копия? TTL возвращает оставшиеся секунды, −1 для ключа без срока, −2 для отсутствующего. SET price:42 1000 EX 300 запишет значение сразу со сроком в пять минут. Обычный SET без EX или KEEPTTL снимает прежний срок. Если нужно сохранить запись для расследования, команда RENAME price:42 old:42 перенесёт её под другим именем. Убедись, что целевое имя свободно. Если известен только факт изменения, часто достаточно удалить конкретный ключ через DEL. Приложение с чтением из базы при промахе заполнит его снова.

Для счётчика есть INCRBY. Если два процесса читают 10, прибавляют один и оба записывают 11, одно событие потеряно. Два вызова INCRBY visits 1 дадут 12. Для записи только при отсутствии ключа используй SET с NX. Совмести NX и EX, если метка должна исчезнуть автоматически. Это полезно для подавления повторных уведомлений на короткое время. Полную историю платежей в такой метке хранить нельзя.""",
       ("redis-cli TYPE price:42\nredis-cli GET price:42\nredis-cli TTL price:42\nredis-cli --scan --pattern 'price:*'",
        "Сначала проверяем один известный ключ. Последняя команда перебирает подходящие имена. Кавычки передают звёздочку Redis. При изменениях во время обхода SCAN может вернуть имя повторно."),
       "После удаления кеша сайт снова показывает старую цену. Что проверять дальше?",
       "Сверь источник, из которого сайт заполняет ключ, имя базы и номер товара. Посмотри, не записывает ли другой процесс прежнюю копию поверх новой.",
       env="redis", setup="""redis-cli SET price:42 900 >/dev/null
redis-cli SET price:77 0 >/dev/null
redis-cli HSET card:42 name Tea available 5 >/dev/null
redis-cli SET visits 10 >/dev/null
redis-cli SET session:17 active >/dev/null""")

task("read","Сколько стоит образец",
     "Сохрани значение price:77 в price.txt, а результат EXISTS price:999 в exists.txt. По одному числу в каждом файле. Сами ключи оставь как есть.",
     "Значение 0 и результат проверки существования 0 отвечают на разные вопросы.",
     "Направь вывод redis-cli --raw в файл через >.",
     "redis-cli --raw GET price:77 > price.txt\nredis-cli EXISTS price:999 > exists.txt",
     'test "$(cat price.txt)" = 0 && test "$(cat exists.txt)" = 0 && test "$(redis-cli GET price:77)" = 0 && test "$(redis-cli EXISTS price:999)" = 0')

task("expiry","Цена после переоценки",
     "Запиши в price:42 новую цену 1000 с ограниченным сроком жизни. При проверке должно оставаться от 1 до 300 секунд. Сохрани price:77.",
     "Срок лучше передать в той же команде, что и значение.",
     "Используй SET с EX. Перед повторной проверкой можно заново выполнить команду.",
     "redis-cli SET price:42 1000 EX 300",
     'ttl=$(redis-cli TTL price:42) && test "$ttl" -gt 0 && test "$ttl" -le 300 && test "$(redis-cli GET price:42)" = 1000 && test "$(redis-cli GET price:77)" = 0')

task("hash","Изменить остаток",
     "В card:42 установи available равным 3. Сохрани имя товара и остальные данные. Цена price:42 должна остаться 900.",
     "Одно поле можно изменить без перезаписи всей карточки.","Уточни TYPE и посмотри HGETALL.",
     "redis-cli HSET card:42 available 3",
     'test "$(redis-cli HGET card:42 available)" = 3 && test "$(redis-cli HGET card:42 name)" = Tea && test "$(redis-cli HLEN card:42)" = 2 && test "$(redis-cli GET price:42)" = 900')

task("invalidate","Отозвать одну копию",
     "Сайт при следующем запросе сам перечитает товар 42. Удали только price:42. Оставь цену образца, карточку, счётчик и сессию.",
     "На одном сервере могут жить и временные копии, и данные пользователей.","Передай в DEL точное имя.",
     "redis-cli DEL price:42",
     'test "$(redis-cli EXISTS price:42)" = 0 && test "$(redis-cli GET price:77)" = 0 && test "$(redis-cli GET session:17)" = active && test "$(redis-cli GET visits)" = 10 && test "$(redis-cli HGET card:42 available)" = 5 && test "$(redis-cli HGET card:42 name)" = Tea')

task("increment","Счётчик без потерь",
     "Напиши в /lab файл visit. Команда bash visit N должна прибавить положительное N к visits и вывести только новое число. Проверка запустит несколько копий одновременно и вернёт счётчик к стартовому значению 10.",
     "Разделение чтения и записи создаёт окно для потери данных.",
     'Используй redis-cli INCRBY с первым аргументом скрипта.',
     """echo 'redis-cli INCRBY visits "$1"' > visit""",
     """set -e
test -s visit
redis-cli SET visits 17 >/dev/null
trap 'redis-cli SET visits 10 >/dev/null' EXIT
test "$(bash visit 3)" = 20
pids=()
for i in 1 2 3 4 5 6 7 8; do bash visit 2 >/dev/null & pids+=("$!"); done
for pid in "${pids[@]}"; do wait "$pid"; done
test "$(redis-cli GET visits)" = 36 || { echo "Ожидается 36 после восьми параллельных прибавлений"; exit 1; }""")

task("once","Не прислать письмо повторно",
     "Напиши файл notify. При bash notify ID положи строку sent в notice:ID на 300 секунд только при отсутствии ключа. Выведи SEND при первой записи и SKIP при повторе. Существующее значение и его срок не меняй.",
     "SET с параметром NX вернёт OK только создателю ключа.",
     'Сравни ответ команды с OK в if. Составь имя ключа из notice: и "$1".',
     """cat > notify <<'END'
if [[ $(redis-cli --raw SET "notice:$1" sent NX EX 300) == OK ]]; then
  echo SEND
else
  echo SKIP
fi
END""",
     """set -e
test -s notify
redis-cli DEL notice:15 notice:16 >/dev/null
trap 'redis-cli DEL notice:15 notice:16 >/dev/null' EXIT
redis-cli SET notice:16 prior EX 600 >/dev/null
test "$(bash notify 15)" = SEND
test "$(bash notify 15)" = SKIP
test "$(redis-cli GET notice:15)" = sent
ttl=$(redis-cli TTL notice:15)
test "$ttl" -gt 0 && test "$ttl" -le 300 || exit 1
test "$(bash notify 16)" = SKIP
test "$(redis-cli GET notice:16)" = prior
test "$(redis-cli TTL notice:16)" -gt 300""")

task("entry","Две цены и одна карточка",
     "В prices запиши две строки вида номер|цена. Сначала товар 77, затем 42. У товара 42 в card:42 измени только поле name на Black Tea. Цены, остаток, сессию и счётчик сохрани.",
     "Цена хранится отдельно от имени.","Проверь тип ключа перед чтением.",
     """for id in 77 42; do
  echo "$id|$(redis-cli --raw GET "price:$id")"
done > prices
redis-cli HSET card:42 name 'Black Tea'""",
     r"""set -eu
diff -u <(printf '77|0\n42|900\n') prices
test "$(redis-cli --raw HGET card:42 name)" = 'Black Tea'
test "$(redis-cli HGET card:42 available)" = 5
test "$(redis-cli HLEN card:42)" = 2
test "$(redis-cli GET price:77)" = 0
test "$(redis-cli GET price:42)" = 900
test "$(redis-cli GET session:17)" = active
test "$(redis-cli GET visits)" = 10""")

task("exam","Стартовая квота",
     "Напиши quota. Вызов bash quota ID N должен одной командой Redis создать ключ quota:ID со значением N на 120 секунд, только если его нет. Выведи итоговое значение ключа. Существующую квоту, даже нулевую, и её срок менять нельзя. При одновременном запуске все должны увидеть значение первого создателя.",
     "После попытки создания прочитай итоговое значение.","В Redis ноль и отсутствие ключа различаются.",
     """cat > quota <<'END'
set -eu
redis-cli SET "quota:$1" "$2" NX EX 120 >/dev/null
redis-cli --raw GET "quota:$1"
END""",
     r"""set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"; redis-cli DEL quota:31 quota:32 quota:33 >/dev/null' EXIT
redis-cli DEL quota:31 quota:32 quota:33 >/dev/null
redis-cli SET quota:31 0 EX 600 >/dev/null
test "$(bash quota 31 50)" = 0
test "$(redis-cli GET quota:31)" = 0
test "$(redis-cli TTL quota:31)" -gt 500
test "$(bash quota 32 9)" = 9
test "$(bash quota 32 11)" = 9
test "$(redis-cli GET quota:32)" = 9
ttl=$(redis-cli TTL quota:32)
test "$ttl" -ge 110
test "$ttl" -le 120
for n in 3 6 8 15; do bash quota 33 "$n" > "$d/$n" & echo "$!" >> "$d/pids"; done
while read -r pid; do wait "$pid"; done < "$d/pids"
winner=$(redis-cli GET quota:33)
case "$winner" in 3|6|8|15) ;; *) exit 1 ;; esac
for n in 3 6 8 15; do test "$(cat "$d/$n")" = "$winner"; done
test "$(redis-cli TTL quota:33)" -gt 0
test "$(redis-cli GET session:17)" = active""")

module(99,"PostgreSQL","Восстановление без потери новых заказов",
       "Разверни копию в отдельной базе, сравни данные и верни одну пропавшую запись.",
       """В 10 утра сделали копию. В 10:05 приняли ещё один заказ. В 10:10 заметили, что старый заказ исчез. Если вернуть рабочую базу целиком к десяти часам, вместе с ошибкой пропадёт новая продажа. Поэтому сначала восстановим копию рядом и заберём только то, что действительно утрачено.

В лаборатории рабочая база называется postgres. Введи psql -d postgres -c 'SELECT current_database()'. Указывай имя базы в каждой команде, чтобы было видно, с какими данными работаешь. Здесь используется учебный PostgreSQL внутри контейнера. Все команды этого урока выполняй в его терминале.

Команда pg_dump -Fc -d postgres -f shop.dump создаёт логическую копию в архивном формате. В ней есть описания таблиц и данные. pg_restore -l shop.dump показывает оглавление. В нём TABLE обозначает структуру, TABLE DATA — строки. Наличие названия таблицы в оглавлении ещё не гарантирует, что строки получится прочитать.

Создай пустую базу через createdb recovery. Восстанови архив через pg_restore --exit-on-error --single-transaction -d recovery shop.dump. При ошибке изменения этой попытки откатятся. Если восстановление уже успешно прошло, повторный запуск в тех же таблицах может привести к конфликту. Проверь имя базы, числа строк и суммы, затем сравни конкретные заказы. Для простого текстового файла SQL вместо pg_restore используют psql -f.

Обычный запрос из одной базы PostgreSQL не видит таблицы соседней базы. Чтобы перенести строки, выведи нужные поля в CSV командой COPY (SELECT ...) TO STDOUT WITH CSV и направь их через канал в COPY ... FROM STDIN WITH CSV в другом подключении. Проверь порядок столбцов с обеих сторон. Включи set -o pipefail, чтобы не потерять ошибку первой команды.

Копия фиксирует состояние на момент снимка. Она сама не знает, что произошло позже. Если строку исправили после копирования, старое значение нельзя автоматически считать верным. Для восстановления на конкретный момент в эксплуатации нужны заранее подготовленная базовая копия и архив журнала изменений WAL. Здесь мы работаем с логическими копиями и точечным переносом.""",
       ("pg_restore -l shop.dump | grep 'TABLE DATA'\npsql -d recovery -c 'SELECT count(*),sum(amount) FROM orders'",
        "Первая команда осматривает уже созданный архив shop.dump. Вторую запускают после восстановления. Сумма помогает обнаружить часть ошибок, но одинаковые суммы не гарантируют одинаковые строки."),
       "В обеих базах шесть заказов. Можно считать их одинаковыми?",
       "Один заказ мог исчезнуть, а другой появиться. Сопоставь идентификаторы, затем сравни поля совпадающих записей.",
       env="pg")

backup="pg_dump -Fc -d postgres -f shop.dump"
restore="createdb recovery\npg_restore --exit-on-error --single-transaction -d recovery shop.dump"
snapshot="""python3 - <<'CHECK'
import psycopg
def rows(db):
    with psycopg.connect(dbname=db) as c:
        return c.execute('SELECT id,client_id,amount,status,day::text FROM orders ORDER BY id').fetchall()
expected=[(1,1,100,'paid','2026-01-01'),(2,2,200,'new','2026-01-02'),(3,1,300,'paid','2026-01-03'),(4,3,200,'paid','2026-01-03'),(5,3,200,'cancelled','2026-01-03'),(6,1,100,'paid','2026-01-03')]
"""
task("dump","Копия магазина",
     "Сохрани всю базу postgres в shop.dump в формате custom. Проверка развернёт архив в отдельной базе и сравнит заказы с исходным снимком.",
     "Копия должна читаться через pg_restore без доступа к исходным таблицам.","Выбери формат -Fc.",
     backup,
     """set -e
test -s shop.dump
test "$(head -c 5 shop.dump)" = PGDMP
db="probe_$$"
createdb "$db"
trap 'dropdb "$db"' EXIT
pg_restore --exit-on-error -d "$db" shop.dump
export PROBE="$db"
"""+snapshot+"""import os
assert rows(os.environ['PROBE'])==expected, 'Проверь данные в копии'
with psycopg.connect(dbname=os.environ['PROBE']) as c:
    for name in ['clients','orders','stock','events','requests']:
        assert c.execute("SELECT to_regclass(%s)",(name,)).fetchone()[0], 'В архиве отсутствует '+name
CHECK""")

task("inventory","Проверить оглавление",
     "Не восстанавливая shop.dump, запиши в data.txt имена таблиц схемы public из записей TABLE DATA. По одному имени в строке, в алфавитном порядке.",
     "В архиве есть также индексы, ограничения и последовательности.",
     "Посмотри pg_restore -l. После TABLE DATA public находится имя таблицы.",
     """pg_restore -l shop.dump | awk '/ TABLE DATA public / {print $7}' | sort > data.txt""",
     """diff -u <(printf '%s\\n' clients events orders requests stock) data.txt""",backup)

task("restore","Второй экземпляр данных",
     "Архив shop.dump уже есть. Восстанови его в новую базу recovery. В рабочей базе после копирования появился заказ 7. Он должен остаться только там.",
     "Каждая команда подключения выбирает свою базу данных.","Создай пустую recovery и передай её имя через -d.",
     restore,snapshot+"""assert rows('recovery')==expected, 'Проверь восстановленные заказы'
assert rows('postgres')==expected+[(7,4,700,'paid','2026-01-05')], 'Сохрани новую покупку'
CHECK""",backup+"""\npsql -v ON_ERROR_STOP=1 -d postgres -c "INSERT INTO orders VALUES(7,4,700,'paid','2026-01-05')" """)

task("repair","Возврат одного заказа",
     "В recovery есть вчерашняя копия. Из postgres случайно удалён заказ 3. Верни его целиком из recovery. В рабочей базе изменился статус заказа 2 и добавился заказ 7. Сохрани обе правки и не меняй копию.",
     "Сначала сравни обе версии заказа 2. Заменять таблицу целиком опасно.",
     "Через COPY передай только строку с id=3 из recovery в postgres.",
     """set -o pipefail
psql -X -v ON_ERROR_STOP=1 -d recovery -c 'COPY (SELECT * FROM orders WHERE id=3) TO STDOUT WITH CSV' | psql -X -v ON_ERROR_STOP=1 -d postgres -c 'COPY orders FROM STDIN WITH CSV'""",
     snapshot+"""assert rows('recovery')==expected, 'Не меняй резервную копию'
expected[1]=(2,2,200,'paid','2026-01-02')
expected.append((7,4,700,'paid','2026-01-05'))
assert rows('postgres')==expected, 'Проверь заказ 3 и изменения после снимка'
CHECK""",backup+"\n"+restore+"""\npsql -v ON_ERROR_STOP=1 -d postgres -c "DELETE FROM orders WHERE id=3; UPDATE orders SET status='paid' WHERE id=2; INSERT INTO orders VALUES(7,4,700,'paid','2026-01-05')" """)

task("entry","Проверить спорную продажу",
     "Восстанови shop.dump в базу archive. В amounts запиши две строки без подписей. Сначала сумма оплаченных заказов в archive, затем в postgres. Рабочие данные и архив оставь без изменений.",
     "Одинаковое число строк не гарантирует равную сумму.","Укажи базу при каждом подключении.",
     """createdb archive
pg_restore --exit-on-error --single-transaction -d archive shop.dump
for db in archive postgres; do
  psql -X -At -d "$db" -c "SELECT SUM(amount) FROM orders WHERE status='paid'"
done > amounts""",
     snapshot+"""from pathlib import Path
assert rows('archive')==expected, 'Проверь содержимое archive'
expected[1]=(2,2,200,'paid','2026-01-02')
assert rows('postgres')==expected, 'Рабочая база изменилась'
assert Path('amounts').read_text().splitlines()==['700','900'], 'Сверь обе суммы'
CHECK""",backup+"""\npsql -v ON_ERROR_STOP=1 -c "UPDATE orders SET status='paid' WHERE id=2" """)

task("exam","Две пропавшие продажи",
     "В postgres пропали заказы 1 и 4. Восстанови shop.dump в отдельную базу recovery и верни из неё только эти заказы. Не потеряй новую продажу и изменения других строк. В recovery оставь исходный снимок.",
     "Сравни два набора по идентификаторам.","Убедись, что обе утраченные строки есть в архиве.",
     restore+"""
set -o pipefail
psql -X -v ON_ERROR_STOP=1 -d recovery -c 'COPY (SELECT id,client_id,amount,status,day FROM orders WHERE id IN (1,4)) TO STDOUT WITH CSV' |
psql -X -v ON_ERROR_STOP=1 -d postgres -c 'COPY orders(id,client_id,amount,status,day) FROM STDIN WITH CSV'""",
     snapshot+"""assert rows('recovery')==expected, 'Проверь снимок'
expected[2]=(3,1,320,'paid','2026-01-03')
expected[4]=(5,3,200,'new','2026-01-03')
expected.append((8,4,50,'paid','2026-01-06'))
assert rows('postgres')==expected, 'Сверь все поля восстановленных и изменённых заказов'
CHECK""",backup+"""\npsql -v ON_ERROR_STOP=1 -d postgres -c "DELETE FROM orders WHERE id IN (1,4); UPDATE orders SET amount=320 WHERE id=3; UPDATE orders SET status='new' WHERE id=5; INSERT INTO orders VALUES(8,4,50,'paid','2026-01-06')" """)
