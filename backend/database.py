from .spec import fn, module, sql, task

schema = """В стенде уже запущен PostgreSQL. Введи psql, затем \\dt для списка таблиц, \\d orders для структуры и \\q для выхода. В schema.sql есть полное описание и данные. В clients лежат id и name. В orders находятся id, client_id, amount в копейках, status и day типа date. У некоторых клиентов нет заказов. В stock лежат id и qty. Все примеры относятся к учебной схеме этого курса."""
module(
    21,
    "PostgreSQL",
    "Запросы сервиса заказов",
    "Извлекай данные без дубликатов, потерь и случайной сортировки.",
    schema
    + """

В answer.sql нужен один запрос. Запусти его командой psql -f answer.sql. Перед тем как писать SELECT, закончи фразу «Одна строка в отчёте — это…». У Ады три заказа. В истории нужны все три строки, в отчёте по клиентам нужна одна. Если присоединить ещё и позиции, сумма каждого заказа повторится столько раз, сколько в нём позиций. Сначала сведи позиции к одной строке на заказ. DISTINCT по сумме здесь опасен. У Ады две настоящие оплаты по 100.

Кого считать? Начни с таблицы, чьи строки нельзя потерять. LEFT JOIN сохраняет каждого клиента. Чтобы при этом выбрать только оплаты, можно добавить условие в ON. В WHERE оно отсеет и тех, у кого справа получился NULL. Если по одной строке нужны разные показатели, задай условие внутри агрегата.

Иногда строк не хватает уже на входе. У заказа есть дата, а у пустого дня нет заказа. Получи все нужные даты отдельно, затем присоедини к ним заказы. Так у отчёта появится строка даже за день без продаж.

Когда рядом с каждым заказом нужно видеть его место в истории, GROUP BY уберёт нужные подробности. Оконная функция с OVER оставляет исходные строки. PARTITION BY начинает отдельный расчёт для каждого клиента. ORDER BY внутри окна задаёт очерёдность расчёта. Порядок выдачи задавай отдельно в конце запроса.

Даже в пределах одного дня у Ады два заказа. Сортируй по дате и id, чтобы однозначно определить предыдущую запись. Для суммы с начала истории укажи границы окна явно. Для разницы с предыдущей строкой достаточно знать порядок.

У рейтинга своя логика. Если места зависят от суммы оплат, сначала вычисли итог каждого клиента и только потом сравнивай итоги. Два одинаковых результата могут делить место. Отдельно реши, в каком порядке показать участников с равным результатом.

Клиент забирает историю страницами. Курсор хранит ключ последней выданной строки. Сравнение и сортировка должны использовать одни и те же поля в согласованном направлении. Проверь переход между страницами, когда день остаётся прежним. Проверка повторит запрос с другими данными.
""",
    (
        "SELECT client_id,id,\n row_number() OVER (PARTITION BY client_id ORDER BY day,id) AS pos\nFROM orders ORDER BY client_id,day,id;",
        "Порядковый номер начинается с 1 у каждого клиента. Заказы с одинаковым днём упорядочены по ID.",
    ),
    "Когда COUNT(*) даст 1 для клиента без заказов?",
    "После LEFT JOIN останется строка с NULL на правой стороне. Считай COUNT(o.id).",
    "pg",
)
sql(
    "missing",
    "Без оплаты",
    "Верни id клиентов без единого paid по возрастанию, включая клиентов без заказов.",
    "Отсутствие оплаты отличается от наличия неоплаченного заказа.",
    "Для каждого клиента проверь NOT EXISTS.",
    """SELECT c.id FROM clients c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.client_id=c.id AND o.status='paid')
ORDER BY c.id;""",
)
sql(
    "summary",
    "Сводка с нулём",
    "Выведи для каждого клиента его id, общее число заказов и сумму paid с нулём при отсутствии. Порядок по id.",
    "Условия для разных агрегатов могут различаться в одной строке.",
    "Сочетай LEFT JOIN, FILTER и COALESCE.",
    """SELECT c.id,count(o.id),coalesce(sum(o.amount) FILTER (WHERE o.status='paid'),0)
FROM clients c LEFT JOIN orders o ON o.client_id=c.id
GROUP BY c.id ORDER BY c.id;""",
)
sql(
    "last",
    "Последний статус",
    "Для каждого клиента с заказами выведи client_id, id и status последнего заказа по day, при равенстве по максимальному id. Сортируй по client_id.",
    "MAX(day) не определяет однозначно всю строку.",
    "В PostgreSQL подходит DISTINCT ON с соответствующим началом ORDER BY.",
    """SELECT DISTINCT ON (client_id) client_id,id,status
FROM orders ORDER BY client_id,day DESC,id DESC;""",
)
sql(
    "running",
    "Накопительная выручка",
    "Для каждого paid верни id и накопительную сумму всех оплат до этой строки включительно по day, id. Вывод в том же порядке.",
    "Окно без PARTITION охватывает все выбранные платежи.",
    "Добавь OVER к SUM.",
    """SELECT id,sum(amount) OVER (ORDER BY day,id ROWS UNBOUNDED PRECEDING)
FROM orders WHERE status='paid' ORDER BY day,id;""",
)
sql(
    "lag",
    "Разница с предыдущим",
    "Выведи id заказа и разность его amount с предыдущим заказом того же клиента. Первый получает NULL. Внутри клиента сортируй по day,id, итог по id.",
    "LAG возвращает значение из предыдущей строки окна без самостоятельного соединения.",
    "Вычти lag(amount) OVER (...).",
    """SELECT id,amount-lag(amount) OVER (PARTITION BY client_id ORDER BY day,id)
FROM orders ORDER BY id;""",
)
sql(
    "days",
    "Дни без продаж",
    "Покажи все дни с 1 по 5 января 2026 включительно как date и сумму paid за каждый, с нулями. По дате.",
    "Если в таблице нет строки с датой, GROUP BY не создаст её. Нужен отдельный календарь.",
    "Сгенерируй пять дат через generate_series и прибавление числа к date.",
    """WITH days AS (SELECT date '2026-01-01'+n AS day FROM generate_series(0,4) n)
SELECT d.day,coalesce(sum(o.amount),0)
FROM days d LEFT JOIN orders o ON o.day=d.day AND o.status='paid'
GROUP BY d.day ORDER BY d.day;""",
)
sql(
    "cursor",
    "Постраничный API",
    "Верни следующие три пары day,id строго после (2026-01-02,2) в общем порядке возрастания day,id.",
    "Сравнение пары в PostgreSQL лексикографическое. При сортировке в обратную сторону меняется и знак.",
    "Сравни две строки из двух полей в WHERE.",
    """SELECT day,id FROM orders WHERE (day,id) > (date '2026-01-02',2)
ORDER BY day,id LIMIT 3;""",
)
sql(
    "rank",
    "Лидеры продаж",
    "Выведи client_id, сумму paid и плотный ранг по убыванию этой суммы. Только клиенты с оплатой. При равенстве ранг общий. Вывод по рангу, затем client_id.",
    "Сначала сгруппируй суммы. DENSE_RANK не оставляет пропусков после одинаковых мест.",
    "Включи в окно только сумму, без id.",
    """WITH totals AS (SELECT client_id,sum(amount) total FROM orders WHERE status='paid' GROUP BY client_id)
SELECT client_id,total,dense_rank() OVER (ORDER BY total DESC) AS place
FROM totals ORDER BY place,client_id;""",
)

module(
    22,
    "PostgreSQL",
    "Схема, индексы и миграции",
    "Спроектируй ограничения и измени работающую схему без потери данных.",
    schema
    + """

Миграция — файл с изменениями структуры базы. Представь, что веб-сервис проверяет количество товара, а ночная загрузка пишет напрямую в таблицу. Ограничение в базе действует для обоих путей. Начни с примера в psql. Временная таблица исчезнет при выходе из сеанса.

Старые строки тоже должны подходить под новое правило. При добавлении CHECK база обычно проверяет уже записанные данные. До изменения посмотри, какие значения существуют. Ограничение допустимых состояний ничего не говорит о том, из какого состояния разрешён переход.

Два процесса прочитали «активных записей нет» и одновременно вставляют по одной. Чтобы это правило выдержало конкуренцию, задай уникальность в базе. Сначала определи, какие строки участвуют в проверке. Затем выбери, что у них не должно повторяться.

Индекс B-tree хранит ключи в порядке, который можно использовать для поиска и сортировки. В ленте сначала найди диапазон одного клиента, затем читай записи в нужном порядке до LIMIT. Если даты совпадают, нужен ещё один ключ. За каждый индекс приходится платить местом и дополнительной работой при записи.

Отдельный запрос на каждый экран трудно поддерживать, если отчёты должны считать одинаково. Представление даёт имя запросу и фиксирует названия его колонок. Обычное представление пересчитывает результат при чтении.

В migration.sql запиши только изменения для текущей задачи. Проверка сама откроет транзакцию и откатит её. Команды для ручной пробы вводи в одном сеансе psql. На рабочей базе учитывай время блокировки. Если значения для старых строк нужно восстановить из истории, сначала добавь допускающий NULL столбец, обнови пишущие приложения, заполни данные порциями и только потом вводи NOT NULL.
""",
    (
        "EXPLAIN (ANALYZE, BUFFERS)\nSELECT id FROM orders WHERE client_id=1 ORDER BY day DESC,id DESC LIMIT 2;",
        "План показывает путь от источника данных к LIMIT. Оцени объём, реально обработанный до выдачи двух строк. План зависит от статистики и размера таблицы.",
    ),
    "Почему уникальный индекс на (user_id,active) неудобен для истории подписок?",
    "Он разрешает одну активную и только одну неактивную строку. Частичный уникальный индекс с WHERE active ограничит только активные.",
    "pg",
)


def migration(slug, title, goal, note, hint, answer, test):
    check = (
        """python3 - <<'PY_CHECK'
import psycopg
from pathlib import Path
with psycopg.connect() as c:
    q=c.execute
    original=q('select id,client_id,amount,status,day from orders order by id').fetchall()
    q(Path('migration.sql').read_text())
    assert q('select id,client_id,amount,status,day from orders order by id').fetchall()==original, 'Изменены существующие заказы'
    def rejects(sql):
        try:
            with c.transaction():
                q(sql)
        except psycopg.IntegrityError:
            return
        raise AssertionError('База приняла недопустимую запись: '+sql)
"""
        + "\n".join("    " + s for s in test.splitlines())
        + "\n    c.rollback()\nPY_CHECK"
    )
    task(
        slug,
        title,
        goal,
        note,
        hint,
        answer,
        check,
        file="migration.sql",
        starter="-- Миграция внутри транзакции\n",
    )


migration(
    "qty",
    "Позиции заказа",
    "Создай lines(order_id,sku,qty) с целыми полями. Первичный ключ — пара order_id,sku. Ссылка на orders(id) обязательна. qty обязательно и строго положительно.",
    "Ограничение пары позволяет использовать один артикул в разных заказах.",
    "Используй PRIMARY KEY на уровне таблицы.",
    """CREATE TABLE lines(
 order_id int REFERENCES orders(id),
 sku int,
 qty int NOT NULL CHECK(qty>0),
 PRIMARY KEY(order_id,sku)
);""",
    """q('insert into lines values (1,1,1),(1,2,4),(2,1,3)')
assert q("select count(*) from pg_constraint where conrelid='lines'::regclass and contype in ('p','f')").fetchone()==(2,)
for s in ('1,1,3','99,1,1','2,2,0','2,2,-1','2,2,null','null,2,1','2,null,1'):rejects('insert into lines values ('+s+')')""",
)
migration(
    "status",
    "Допустимые статусы",
    "Разреши в orders.status только new, paid, cancelled, shipped. Сохрани данные.",
    "Проверка допустимого множества и проверка переходов между статусами решают разные задачи.",
    "Добавь CHECK с IN.",
    "ALTER TABLE orders ADD CONSTRAINT valid_status CHECK(status IN ('new','paid','cancelled','shipped'));",
    """q("update orders set status='shipped' where id=1")
rejects("update orders set status='unknown' where id=2")""",
)
migration(
    "currency",
    "Новая валюта",
    "Добавь столбец currency типа text. Существующим и новым заказам по умолчанию присвой RUB, запрети NULL. Разреши явный EUR.",
    "В реальной системе валюту исторической операции нужно подтвердить по источнику. Здесь для всех старых строк задан RUB.",
    "Используй DEFAULT и NOT NULL.",
    "ALTER TABLE orders ADD COLUMN currency text NOT NULL DEFAULT 'RUB';",
    """assert q("select distinct currency from orders").fetchall()==[('RUB',)]
q("insert into orders(id,client_id,amount,status,day) values(21,1,2,'paid',current_date)")
assert q('select currency from orders where id=21').fetchone()==('RUB',)
q("update orders set currency='EUR' where id=1")
rejects('update orders set currency=null where id=2')""",
)
migration(
    "idx",
    "Индекс ленты",
    "Создай B-tree feed для orders по client_id ASC, day DESC, id DESC. Без фильтра.",
    "Фильтрация клиента предшествует упорядочиванию. Такой индекс подходит для короткой страницы.",
    "Укажи DESC для двух последних ключей.",
    "CREATE INDEX feed ON orders(client_id, day DESC, id DESC);",
    """s=q("select indexdef from pg_indexes where tablename='orders' and indexname='feed'").fetchone()
assert s and 'using btree (client_id, day desc, id desc)' in s[0].lower() and ' where ' not in s[0].lower()""",
)
migration(
    "unique",
    "Единственная открытая корзина",
    "Разреши не больше одного заказа new на клиента. Оплаченных и отменённых может быть сколько угодно.",
    "Проверка SELECT перед INSERT допускает гонку конкурирующих запросов. Уникальность обеспечивает база.",
    "Создай уникальный индекс только для новых заказов.",
    "CREATE UNIQUE INDEX one_new ON orders(client_id) WHERE status='new';",
    """q("insert into orders values(20,1,2,'new',current_date),(21,1,5,'paid',current_date),(22,1,6,'paid',current_date)")
rejects("insert into orders values(23,1,5,'new',current_date)")
q("update orders set status='cancelled' where id=20")
q("insert into orders values(24,1,6,'new',current_date)")""",
)
migration(
    "view",
    "Контракт для отчёта",
    "Создай обычное представление paid_daily(day,revenue) с суммой paid по каждому дню оплат. Только дни с оплатой.",
    "Обычное представление хранит запрос. Новая оплата отразится при следующем чтении.",
    "Сгруппируй по day после WHERE.",
    "CREATE VIEW paid_daily AS SELECT day,sum(amount) AS revenue FROM orders WHERE status='paid' GROUP BY day;",
    """for i in [1,2]:
    assert q("select day,revenue from paid_daily order by day").fetchall()==q("select day,sum(amount) from orders where status='paid' group by day order by day").fetchall()
    q("update orders set status='paid' where id=2")""",
)

module(
    23,
    "PostgreSQL",
    "Конкуренция и транзакции",
    "Свяжи Python с PostgreSQL и защити остатки от гонок.",
    schema
    + """На складе пять единиц товара, восемь человек одновременно нажали «Купить». Правильная проверка должна увидеть пять успешных ответов и ноль на складе. Если все восемь получили успех, один только нулевой остаток не доказывает правильности продажи.

PostgreSQL хранит строки в таблицах. В заданиях соединение conn уже передано в функцию. Метод execute выполняет SQL. Для значения используй %s в тексте запроса и передай параметры отдельно вторым аргументом. Одиночный параметр в кортеже записывают как (name,) с запятой. Тогда апостроф в имени останется частью данных. Метод fetchone возвращает кортеж или None, если строк нет. Отличай отсутствие строки от (0,). Когда имена совпадают, получить минимальный id поможет ORDER BY id с LIMIT 1.

Представь остаток 1. Два клиента могут прочитать его до любого изменения. Поэтому условие достаточного остатка должно участвовать в самом UPDATE. В обычном режиме Read Committed вторая запись в ту же строку дождётся первой транзакции. После её успешной фиксации PostgreSQL повторно проверит условие на новой версии. Если остатка уже нет, изменится ноль строк. Число изменённых строк доступно в rowcount. Для получения нового значения прямо из запроса нужен RETURNING.

У запроса на списание есть ключ операции. В таблице requests он уникален. INSERT с ON CONFLICT DO NOTHING позволяет одному запросу создать запись, а остальным заметить конфликт без замены суммы. Если вставки не было, сравни сохранённую сумму с полученной. Одинаковый ключ на 100 и на 200 обозначает конфликт намерений. Считать второе обращение подтверждённым опасно.

Завершением общей транзакции управляет вызывающий код. Не делай commit внутри функции. Если SQL нарушил ограничение, одного except недостаточно. В уже открытой транзакции блок with conn.transaction() создаёт точку сохранения. Помести одну попытку внутрь, а psycopg.IntegrityError перехватывай снаружи блока. Тогда при ошибке блок успеет откатить только эту попытку. Работа, сделанная вызывающим кодом до неё, сохранится.

Два обработчика хотят взять старейшее событие. Первый захватывает строку через FOR UPDATE. Другой с SKIP LOCKED пропустит её и сможет обработать следующую. При выборе нужны и условие по sent, и порядок по id. Если все подходящие записи заняты, результат пуст, хотя работа в очереди есть. В psql посмотри структуру через команду \\d events. После эксперимента с BEGIN закончи транзакцию через ROLLBACK, чтобы не оставить блокировки.""",
    (
        "import psycopg\nwith psycopg.connect() as conn:\n    row = conn.execute('SELECT qty FROM stock WHERE id=%s',(1,)).fetchone()\n    print(row)",
        "В исходной базе получишь (5,). Выход из блока соединения фиксирует успешную транзакцию или откатывает её при исключении.",
    ),
    "Почему сеть внутри транзакции может замедлить соседние запросы?",
    "Блокировки остаются до завершения транзакции. Медленный внешний ответ продлевает ожидание конкурентов и занимает соединение.",
    "pg",
)

reset = """import psycopg
with psycopg.connect() as seed:
    seed.execute("TRUNCATE events,requests,orders,stock RESTART IDENTITY")
    seed.execute("INSERT INTO stock VALUES(1,5),(2,0); INSERT INTO orders VALUES(1,1,100,'paid',current_date),(2,2,200,'new',current_date)")
"""


def dbfn(slug, title, goal, note, hint, sig, body, tests):
    fn(
        slug,
        title,
        goal,
        note,
        hint,
        sig,
        body,
        "import psycopg\nwith psycopg.connect() as c:\n    q=c.execute\n"
        + "\n".join("    " + s for s in tests.splitlines()),
        "import psycopg",
        before=reset,
    )


dbfn(
    "lookup",
    "Поиск по имени",
    "lookup(conn,name) возвращает id клиента с точным именем или None. Имя может содержать апостроф. При совпадениях выбери наименьший id.",
    "Параметр передаёт значение отдельно от текста запроса.",
    "Используй fetchone и проверь отсутствие результата.",
    "lookup(conn, name)",
    """row=conn.execute("SELECT id FROM clients WHERE name=%s ORDER BY id LIMIT 1",(name,)).fetchone()
return row[0] if row else None""",
    """q("insert into clients values (17,%s),(18,%s)",("O'Neil","O'Neil"))
assert lookup(c,"O'Neil")==17 and lookup(c,'Ada')==1 and lookup(c,'Nobody') is None
c.rollback()""",
)
dbfn(
    "reserve",
    "Списание остатка",
    "reserve(conn,sku,n) уменьшает qty на положительное n и возвращает остаток. При нехватке, отсутствии или n ≤ 0 верни None без изменений. Не фиксируй транзакцию.",
    "Возврат нуля означает успешную продажу последней единицы. None означает отказ.",
    "Обнови строку только при qty >= n и получи RETURNING qty.",
    "reserve(conn, sku, n)",
    """if n<=0: return None
row=conn.execute("UPDATE stock SET qty=qty-%s WHERE id=%s AND qty>=%s RETURNING qty",(n,sku,n)).fetchone()
return row[0] if row else None""",
    """assert reserve(c,1,2)==3 and reserve(c,1,4) is None and reserve(c,1,-1) is None
assert reserve(c,99,1) is None and reserve(c,1,3)==0
assert q('select qty from stock where id=1').fetchone()==(0,)
c.rollback()
assert q('select qty from stock where id=1').fetchone()==(5,)""",
)
dbfn(
    "race",
    "Гонка покупателей",
    "buy(conn) пытается списать 1 единицу stock.id=1. Верни bool успеха. Из восьми конкурентных вызовов при пяти единицах ровно пять должны пройти. Commit оставь вызывающему коду.",
    "Проверка создаёт восемь независимых соединений и выпускает потоки одновременно. Инвариант важнее конкретного порядка.",
    "Примени условный UPDATE и проверь rowcount.",
    "buy(conn)",
    """return conn.execute("UPDATE stock SET qty=qty-1 WHERE id=1 AND qty>0").rowcount==1""",
    """from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
b=Barrier(8,timeout=5)
def run(i):
    with psycopg.connect() as db:
        b.wait()
        return buy(db)
with ThreadPoolExecutor(8) as pool:
    values=list(pool.map(run,range(8)))
assert sum(x is True for x in values)==5 and sum(x is False for x in values)==3, values
assert q('select qty from stock where id=1').fetchone()==(0,)""",
)
dbfn(
    "key",
    "Идемпотентная запись",
    "record(conn,key,amount) работает с requests(key,amount). Верни 'new' при первом сохранении, 'same' для точного повтора, 'conflict' для того же ключа с другой суммой. Не меняй исходное значение.",
    "Один ключ связывается с одним содержимым. Простое игнорирование конфликта не позволяет отличить разные запросы.",
    "INSERT ON CONFLICT DO NOTHING, затем чтение по ключу.",
    "record(conn, key, amount)",
    '''cur=conn.execute("INSERT INTO requests VALUES (%s,%s) ON CONFLICT DO NOTHING",(key,amount))
if cur.rowcount: return "new"
old=conn.execute("SELECT amount FROM requests WHERE key=%s",(key,)).fetchone()[0]
return "same" if old==amount else "conflict"''',
    """assert [record(c,'a',x) for x in (4,4,8)]==['new','same','conflict']
assert record(c,'b',8)=='new' and q('select * from requests order by key').fetchall()==[('a',4),('b',8)]""",
)
dbfn(
    "savepoint",
    "Частичный отказ",
    "insert_many(conn,pairs) вставляет пары (key,amount) в requests по очереди. Пропускай дубли ключа и неположительные суммы. Верни число добавленных. Сохрани предшествующую работу вызывающего кода.",
    "Вложенная транзакция ограничивает область отката. Перехвати IntegrityError снаружи вложенного блока.",
    "Используй with conn.transaction() для каждой пары.",
    "insert_many(conn, pairs)",
    """count=0
for key,value in pairs:
    try:
        with conn.transaction():
            conn.execute("INSERT INTO requests VALUES (%s,%s)",(key,value))
        count+=1
    except psycopg.IntegrityError:
        continue
return count""",
    """q("insert into requests values('old',1)")
assert insert_many(c,[('a',2),('old',4),('b',0),('c',7)])==2
assert q("select * from requests order by key").fetchall()==[('a',2),('c',7),('old',1)]
c.rollback()
assert q('select count(*) from requests').fetchone()==(0,)""",
)
dbfn(
    "lock",
    "Занятая работа",
    "claim(conn) возвращает id самого раннего незаблокированного неотправленного события events по id и удерживает на нём блокировку до завершения транзакции. Если нет доступных, верни None.",
    "SKIP LOCKED удобен для очереди. В обычной отчётности он может дать неполную картину.",
    "Выбери LIMIT 1 FOR UPDATE SKIP LOCKED.",
    "claim(conn)",
    """row=conn.execute("SELECT id FROM events WHERE NOT sent ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
return row[0] if row else None""",
    """q("insert into events(order_id) values(1),(2)")
c.commit()
with psycopg.connect() as other:
    other.execute("set lock_timeout='500ms'")
    assert claim(c)==1 and claim(other)==2
    other.rollback()
    c.rollback()
    q('update events set sent=true')
    assert claim(c) is None""",
)
