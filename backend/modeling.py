"""Model behaviour is checked with writes to a disposable PostgreSQL transaction."""
from .spec import module, task, modules


def design(slug, title, rule, note, hint, table, columns, ddl, valid, invalid, pk, before="", after=""):
    answer = f"CREATE TABLE {table} (\n    " + ",\n    ".join(ddl) + "\n);"
    if after:
        answer += "\n" + after
    check = f"""python3 - <<'CHECK'
from pathlib import Path
import psycopg
with psycopg.connect() as c:
    c.execute(Path('migration.sql').read_text())
    key = c.execute("SELECT a.attname FROM pg_constraint k JOIN pg_attribute a ON a.attrelid=k.conrelid AND a.attnum=ANY(k.conkey) WHERE k.contype='p' AND k.conrelid=%s::regclass", ('{table}',)).fetchall()
    assert sorted(x[0] for x in key)==sorted({pk!r}), 'Проверь состав первичного ключа'
    for row in {valid!r}:
        try:
            c.execute("INSERT INTO {table} ({columns}) VALUES ("+row+")")
        except psycopg.Error as error:
            raise AssertionError('Допустимая строка отклонена '+row) from error
    if '{table}' == 'sale_lines':
        c.execute("UPDATE products SET price=600 WHERE sku='a'")
        assert c.execute("SELECT sold_at_cents FROM sale_lines WHERE sku='a' ORDER BY order_id").fetchall()==[(400,),(0,)], 'Изменение каталога переписало чек'
    for statement in {invalid!r}:
        try:
            with c.transaction():
                c.execute(statement if statement.startswith(('UPDATE','DELETE')) else "INSERT INTO {table} ({columns}) VALUES ("+statement+")")
                c.execute("SET CONSTRAINTS ALL IMMEDIATE")
        except psycopg.IntegrityError:
            continue
        raise AssertionError('База приняла недопустимое изменение '+statement)
    c.rollback()
CHECK"""
    task(slug,title,f"Создай {table}({columns}). "+rule,note,hint,answer,check,
         setup=before,file="migration.sql",starter="-- CREATE TABLE. Проверка сама откатит транзакцию.\n")


module(89,"Проектирование БД","Что хранит одна строка",
       "Переведи правила магазина на язык ключей и ограничений.",
       """Сначала закончи предложение «Одна строка — это один …». В заказе есть два разных товара. Если строка означает целый заказ, для них придётся придумать колонки товар1, товар2. Что делать с третьим? Удобнее сохранить заказ один раз и отвести каждому товару отдельную строку в таблице позиций.

Как отличить две позиции? В этом магазине одинаковый товар в заказе объединяют в одну строку и увеличивают количество. Поэтому пары «заказ, товар» достаточно. Один номер заказа повторяется, как и код товара. Запретить нужно повтор целой пары. Если один товар разрешено разбить на несколько строк с разными скидками, понадобится другой ключ, например номер позиции внутри заказа.

Первичный ключ (PRIMARY KEY) однозначно определяет строку. Внешний ключ (REFERENCES) требует, чтобы указанная строка родителя существовала. Для одиночной необязательной ссылки допускается NULL. Если адрес всегда принадлежит клиенту, добавь NOT NULL. При обычном REFERENCES без каскада нельзя удалить родителя, пока на него ссылаются строки. А клиента без адресов удалить можно. Внешний ключ действует в одном направлении.

В migration.sql создай только запрошенную таблицу. Все числа целые, названия и коды текстовые. Для обязательного уникального атрибута укажи и NOT NULL, и UNIQUE. Проверь себя на двух допустимых строках с одним родителем. Если вторая должна пройти, уникальность ссылки помешает. В терминале набери psql, затем BEGIN;, на отдельных строках \\i migration.sql и \\d имя_таблицы, затем ROLLBACK; и \\q. Проверка пробует разрешённые и запрещённые записи. Каждый раз исходные данные остаются на месте.""",
       ("""CREATE TABLE favorites (
    client_id int REFERENCES clients(id),
    sku text,
    PRIMARY KEY (client_id, sku)
);""","Аня и Олег могут добавить одну и ту же книгу. Дважды добавить её Ане нельзя. Оба поля обязательны благодаря первичному ключу."),
       "Можно ли гарантировать наличие хотя бы одной позиции у каждого заказа внешним ключом из позиций?",
       "Нет. Он проверяет родителя при записи позиции. Заказ без позиций вообще не вызывает эту проверку.", env="pg")

design("sku","Каталог без дублей","sku — текстовый первичный ключ. Название name обязательно, но у двух товаров оно может совпадать.",
       "Название меняется и не идентифицирует товар.","Объяви ограничения рядом с полями.",
       "catalog","sku, name",["sku text PRIMARY KEY","name text NOT NULL"],
       ["'t1','Чай'","'t2','Чай'"],["'t1','Кофе'","'t3',NULL"],["sku"])
design("owner","Чей адрес","id — первичный ключ. client_id обязательно указывает на clients(id). У клиента может быть несколько адресов. Удаление клиента с адресами запрещено.",
       "Несколько адресов могут ссылаться на одного владельца.","Уникальность нужна только для id. Не включай каскадное удаление.",
       "addresses","id, client_id",["id int PRIMARY KEY","client_id int NOT NULL REFERENCES clients(id)"],
       ["1,1","2,1","3,4"],["4,999","5,NULL","DELETE FROM clients WHERE id=4","UPDATE addresses SET client_id=999 WHERE id=1"],["id"])
design("line","Товар внутри заказа","Пара order_id и sku — первичный ключ. order_id ссылается на orders(id). Количество qty обязательно и строго положительно.",
       "У каждого заказа собственный набор товаров.","Первичный ключ задай после списка колонок.",
       "lines","order_id, sku, qty",["order_id int REFERENCES orders(id)","sku text","qty int NOT NULL CHECK (qty > 0)","PRIMARY KEY (order_id, sku)"],
       ["1,'a',1","1,'b',2","2,'a',1"],["1,'a',2","999,'a',1","2,'b',0","2,'c',-1","2,'d',NULL"],["order_id","sku"])
design("once","Один чек на заказ","id — первичный ключ. Каждый чек принадлежит существующему заказу orders(id). У заказа может быть ноль или один чек. Запрети удаление заказа с чеком.",
       "Нулевая связь выражается отсутствием строки чека.","Объедини UNIQUE, NOT NULL и REFERENCES.",
       "receipts","id, order_id",["id int PRIMARY KEY","order_id int NOT NULL UNIQUE REFERENCES orders(id)"],
       ["10,1","11,2"],["12,1","12,NULL","12,999","DELETE FROM orders WHERE id=1"],["id"])

module(90,"Проектирование БД","Нормализация и история цен",
       "Отдели свойства товара от факта продажи. Перенеси старые данные без потери истории.",
       """Вчера книга стоила 500 рублей. Сегодня издатель поднял цену до 600. Если чек за вчера строится по сегодняшнему каталогу, он внезапно подорожает. Числа могут совпадать при покупке, но отвечают на разные вопросы. Одно описывает нынешнее предложение, другое фиксирует условия сделки.

Начнём с одной строки raw_sales в задании о выгрузке. В заказе 1 купили чай за 90, а в заказе 2 — три упаковки того же чая по 100. Код товара a в обоих случаях означает чай. Почему не перенести в каталог сразу и название, и цену? Попробуй выбрать одну цену, при которой оба старых чека останутся верны.

Ключ строки в выгрузке — пара (order_id, sku). Текущее название зависит только от sku. По правилу 2НФ такое название выносим в каталог. Цена продажи зависит от всей пары. Перенос цены в каталог лишил бы нас истории. В другой модели у одного товара могут быть две цены даже в пределах заказа. Тогда пришлось бы уточнить, как различать позиции. Таких требований в этой задаче нет.

Во второй задаче код товара и размер вместе указывают на вариант. У товара b есть размер M. Размер S тоже существует, но только у a. Запретить сочетание b/S помогает составной внешний ключ. В таблице вариантов должна быть уникальна именно пара. В таблице остатков оба поля вместе ссылаются на эту пару в том же порядке.

Для переноса данных создай таблицы и ограничения в migration.sql без BEGIN и COMMIT. Сначала загрузи справочник. Убедись, что один код не получил два названия. Затем перенеси позиции. У них уже есть собственный ключ, и потеря строки при устранении повторов будет ошибкой. Для самопроверки соедини новые таблицы по sku. Сравни каждую строку с raw_sales, включая количество и цену. Исходная таблица нужна и после переноса.""",
       ("""WITH sales(bill, units, paid, current_price) AS (
  VALUES (17,2,500,600), (18,1,600,600)
)
SELECT bill, units * paid AS receipt,
       units * current_price AS recalculated
FROM sales ORDER BY bill;""","В чеке 17 две книги обошлись в 1000 рублей. По новому прайсу получилось бы 1200. В чеке 18 обе формулы дают 600. Ошибка проявляется только тогда, когда цена успела измениться. В задании о продаже sold_at_cents — цена одной единицы в момент продажи."),
       "Всегда ли повторяющееся значение означает нарушение нормальной формы?",
       "Нет. Две покупки по одинаковой цене — два факта. Зависимости определяют по правилам предметной области. Нескольких похожих строк недостаточно.",env="pg")

products="psql -v ON_ERROR_STOP=1 -c \"CREATE TABLE products(sku text PRIMARY KEY, price int NOT NULL); INSERT INTO products VALUES ('a',500),('b',900);\""
design("snapshot","Цена в момент продажи","Есть products(sku, price) с кодами a и b. Ключ — пара заказа и товара. Ссылки на orders(id) и products(sku) обязательны. Менять каталог после продажи можно без изменения чека. Количество qty положительное, цена sold_at_cents неотрицательная. Оба поля обязательны.",
       "Подарок стоит ноль. Пустая цена означает неизвестную стоимость.","Храни цену в самой позиции, отдельным целым числом.",
       "sale_lines","order_id, sku, qty, sold_at_cents",["order_id int REFERENCES orders(id)","sku text REFERENCES products(sku)","qty int NOT NULL CHECK(qty>0)","sold_at_cents int NOT NULL CHECK(sold_at_cents>=0)","PRIMARY KEY(order_id,sku)"],
       ["1,'a',2,400","2,'a',1,0","1,'b',1,800"],["1,'a',1,500","3,'x',1,1","999,'a',1,1","3,'a',0,50","3,'a',1,-1","3,'a',NULL,50","3,'a',1,NULL"],["order_id","sku"],products)
design("pair","Правильный вариант товара","Есть variants(sku, size) с парами a/S, a/M и b/M. Создай таблицу остатков. Ключ — пара sku и size. Принимай только существующие пары. qty обязателен, ноль допустим, отрицательные значения запрещены.",
       "Оба значения b и S по отдельности известны. Их сочетания в каталоге нет.","Задай FOREIGN KEY (sku,size) REFERENCES variants(sku,size).",
       "availability","sku, size, qty",["sku text","size text","qty int NOT NULL CHECK(qty>=0)","PRIMARY KEY(sku,size)","FOREIGN KEY(sku,size) REFERENCES variants(sku,size)"],
       ["'a','S',0","'a','M',2","'b','M',1"],["'b','S',1","UPDATE availability SET qty=-1","UPDATE availability SET qty=NULL","DELETE FROM variants WHERE sku='a'"],["sku","size"],
       """psql -v ON_ERROR_STOP=1 -c "CREATE TABLE variants(sku text,size text,PRIMARY KEY(sku,size)); INSERT INTO variants VALUES ('a','S'),('a','M'),('b','M');" """)

task("split","Разобрать выгрузку",
     "В raw_sales(order_id,sku,name,qty,price) товар имеет одно текущее название. Создай catalog(sku,name) и lines(order_id,sku,qty,price) с ключами sku и (order_id,sku). Свяжи lines.sku с catalog.sku. Все поля обеих таблиц обязательны. Перенеси все данные, сохрани raw_sales. Цена принадлежит покупке.",
     "Перед переносом проверь, нет ли у одного sku разных названий.",
     "Заполни справочник через SELECT DISTINCT, затем перенеси позиции. Все поля обязательны.",
     """CREATE TABLE catalog(sku text PRIMARY KEY, name text NOT NULL);
CREATE TABLE lines(order_id int, sku text REFERENCES catalog(sku), qty int NOT NULL, price int NOT NULL, PRIMARY KEY(order_id,sku));
INSERT INTO catalog SELECT DISTINCT sku,name FROM raw_sales;
INSERT INTO lines SELECT order_id,sku,qty,price FROM raw_sales;""",
     """python3 - <<'CHECK'
from pathlib import Path
import psycopg
with psycopg.connect() as c:
    c.execute("INSERT INTO raw_sales VALUES (4,'c','Сок',2,80),(5,'c','Сок',1,90)")
    original=c.execute("SELECT * FROM raw_sales ORDER BY 1,2").fetchall()
    c.execute(Path('migration.sql').read_text())
    assert c.execute("SELECT * FROM raw_sales ORDER BY 1,2").fetchall()==original, 'Исходные данные изменились'
    assert c.execute("SELECT order_id,sku,name,qty,price FROM lines JOIN catalog USING(sku) ORDER BY 1,2").fetchall()==original, 'Соединение должно вернуть исходные продажи'
    assert c.execute("SELECT count(*) FROM catalog").fetchone()[0]==3
    assert not c.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('catalog','lines') AND is_nullable='YES'").fetchall(), 'Сделай поля обязательными'
    for table,names in [('catalog',{'sku'}),('lines',{'order_id','sku'})]:
        keys=c.execute("SELECT a.attname FROM pg_constraint k JOIN pg_attribute a ON a.attrelid=k.conrelid AND a.attnum=ANY(k.conkey) WHERE k.contype='p' AND k.conrelid=%s::regclass",(table,)).fetchall()
        assert {k[0] for k in keys}==names, 'Состав ключа '+table
    try:
        with c.transaction():
            c.execute("INSERT INTO lines(order_id,sku,qty,price) VALUES (9,'x',1,5)")
    except psycopg.errors.ForeignKeyViolation:
        pass
    else:
        raise AssertionError('Нет ссылки на товар')
    c.rollback()
CHECK""",
     setup="""psql -v ON_ERROR_STOP=1 -c "CREATE TABLE raw_sales(order_id int,sku text,name text,qty int,price int); INSERT INTO raw_sales VALUES (1,'a','Чай',1,90),(1,'b','Кофе',2,200),(2,'a','Чай',3,100);" """,
     file="migration.sql",starter="-- Сначала создай таблицы, затем перенеси данные\n")

module(105,"Проектирование БД","От правил кинотеатра к связям",
       "Определи, какие связи обязательны, и запрети двойную продажу места на один сеанс.",
       """Кинотеатр продаёт билеты. В субботу и воскресенье показывают один фильм. Место 7 можно продать в оба дня. Что именно должно быть уникально? Если запретить повтор номера места, после первой продажи это кресло навсегда исчезнет из продажи. Если запретить повтор фильма, в зал попадёт только один зритель.

Начни со слов владельца. «У фильма может не быть показов. У каждого сеанса ровно один фильм». Здесь две сущности — фильм и конкретный показ. У фильма есть название. У показа есть время начала. Фильм сохраняет свой номер, даже если изменилось расписание. Для каждой связи спроси о минимуме и максимуме в обе стороны. Может ли фильм существовать до публикации расписания? Можно ли добавить сеанс, пока фильм неизвестен? У фильма от нуля до многих показов, у показа от одного до одного фильма.

На схеме связей, или ER-диаграмме, такая связь называется «один ко многим». В таблицах идентификатор фильма хранится на стороне множества, в строке сеанса. Ограничение REFERENCES проверяет существование фильма, NOT NULL делает ссылку обязательной. Для необязательного покупателя у гостевого билета ссылку на клиента можно оставить пустой.

Теперь правило «у билета не более одного штрихкода, а каждый штрихкод принадлежит одному билету». Для отдельной таблицы штрихкодов номер билета можно сделать её первичным ключом и одновременно ссылкой на билет. Пока код не выпущен, строки ещё нет. Это вариант связи «один к одному» с необязательной стороной. Выделять отдельную таблицу стоит, когда у записи есть собственная жизнь или особый порядок доступа.

Клиент может посетить много показов. На один показ придёт много клиентов. Связь «многие ко многим» раскрывается через билет. Теперь можно хранить место и цену конкретной покупки. Один клиент вправе купить два места на тот же сеанс, поэтому пара клиент и сеанс не подходит для ограничения продажи. Уникальной должна быть пара сеанс и место.

Если сделать уникальной тройку «сеанс, место, статус», первая отмена освободит место. Но при второй отмене появятся две строки с одним статусом cancelled для этого кресла. База отвергнет вторую отмену. Нам нужно запретить совпадение только среди действующих билетов. В PostgreSQL для этого подходит частичный уникальный индекс. Он применяет проверку к строкам, которые подходят под условие WHERE. При изменении статуса запись может выйти из этого набора или вернуться в него. Проверь оба перехода.

Во всех заданиях создавай только указанную таблицу и её ограничения в migration.sql. Идентификаторы и номера мест целые. Коды и состояния текстовые. Данные для каждого задания подготовлены отдельно. Удалять родительские записи с зависимыми строками нельзя. В условии последнего задания отменённые билеты сохраняются.""",
       ("""CREATE TEMP TABLE passes (
  visitor_id int NOT NULL, state text NOT NULL
);
CREATE UNIQUE INDEX one_current_pass
ON passes (visitor_id) WHERE state = 'active';
INSERT INTO passes VALUES (5,'expired'), (5,'expired'), (5,'active');""",
        "Временная таблица в psql позволяет проверить правило на пропусках. Из трёх строк в индекс вошла только последняя. Попробуй добавить ещё один active для посетителя 5. Затем измени старый active на expired и повтори вставку. Сколько старых пропусков разрешено хранить?"),
       "Если у билета уже есть уникальный id, почему можно случайно продать место дважды?",
       "Два разных номера билетов прекрасно уживаются в таблице. Проверить нужно ещё одно правило — совпадение сеанса и места у действующих билетов.",env="pg")

films = """psql -v ON_ERROR_STOP=1 -c "CREATE TABLE films(id int PRIMARY KEY); INSERT INTO films VALUES(1),(2);" """
shows = """psql -v ON_ERROR_STOP=1 -c "CREATE TABLE shows(id int PRIMARY KEY); INSERT INTO shows VALUES(1),(2);" """
design("shows","Кто хранит номер фильма",
       "Каждый сеанс обязательно ссылается на один films(id). У фильма может быть несколько сеансов или ни одного. Первичный ключ сеанса — id. Есть фильмы 1 и 2.",
       "Значение film_id может повторяться.","Добавь NOT NULL REFERENCES films(id).",
       "shows","id, film_id",["id int PRIMARY KEY","film_id int NOT NULL REFERENCES films(id)"],
       ["10,1","11,1"],["12,NULL","13,99","DELETE FROM films WHERE id=1"],["id"],films)
design("guest","Билет без регистрации",
       "Первичный ключ id. Каждый билет относится к существующему shows(id). Клиента из clients(id) можно указать или оставить NULL. Один клиент вправе взять два билета на сеанс. Есть сеансы 1 и 2.",
       "Пустая ссылка и ссылка на несуществующего человека имеют разный смысл.","Не добавляй NOT NULL к client_id.",
       "tickets","id, show_id, client_id",["id int PRIMARY KEY","show_id int NOT NULL REFERENCES shows(id)","client_id int REFERENCES clients(id)"],
       ["10,1,NULL","11,1,1","12,1,1","13,2,1"],["14,99,1","14,NULL,1","14,1,999","DELETE FROM shows WHERE id=1"],["id"],shows)
design("code","Штрихкод для билета",
       "В tickets есть билеты 1, 2, 3. Для каждого билета разрешён максимум один штрихкод. Используй ticket_id как первичный ключ и ссылку на tickets(id). code обязателен и уникален во всей системе.",
       "Один и тот же билет нельзя зарегистрировать дважды, код тоже нельзя выдать двум билетам.","Для второго правила используй UNIQUE.",
       "barcodes","ticket_id, code",["ticket_id int PRIMARY KEY REFERENCES tickets(id)","code text NOT NULL UNIQUE"],
       ["1,'A'","2,'B'"],["1,'C'","3,'A'","3,NULL","4,'D'","DELETE FROM tickets WHERE id=1"],["ticket_id"],
       """psql -v ON_ERROR_STOP=1 -c "CREATE TABLE tickets(id int PRIMARY KEY); INSERT INTO tickets VALUES(1),(2),(3);" """)
design("seats","Одно кресло в разные дни",
       "Есть сеансы 1 и 2 в shows. Номер кресла seat положителен. Составной ключ из show_id и seat допускает повтор номера кресла на другом сеансе. Обязательна ссылка на shows(id).",
       "Сначала проверь, что кресло 7 можно занять на обоих сеансах.","Ограничь всю пару одним PRIMARY KEY.",
       "reserved","show_id, seat",["show_id int REFERENCES shows(id)","seat int CHECK(seat>0)","PRIMARY KEY(show_id,seat)"],
       ["1,7","2,7","1,8"],["1,7","2,0","2,-1","3,2","DELETE FROM shows WHERE id=1"],["show_id","seat"],shows)
design("resale","Продать место после отмены",
       "Первичный ключ id. Обязательны show_id со ссылкой на shows(id), положительный seat и state со значением active или cancelled. Сохрани любое число отменённых билетов, но максимум один активный на место и сеанс. Есть сеансы 1 и 2.",
       "Проверь, что попытка снова активировать старый билет тоже нарушит правило.","Создай таблицу и отдельный UNIQUE INDEX с WHERE state='active'.",
       "tickets","id, show_id, seat, state",["id int PRIMARY KEY","show_id int NOT NULL REFERENCES shows(id)","seat int NOT NULL CHECK(seat>0)","state text NOT NULL CHECK(state IN ('active','cancelled'))"],
       ["1,1,7,'cancelled'","2,1,7,'active'","3,1,7,'cancelled'","4,2,7,'active'","5,1,8,'active'"],
       ["6,1,7,'active'","6,1,9,'other'","6,1,9,NULL","6,3,1,'active'","6,2,0,'cancelled'","6,2,NULL,'active'","6,NULL,3,'active'","UPDATE tickets SET state='active' WHERE id=1","DELETE FROM shows WHERE id=1"],
       ["id"],shows,after="CREATE UNIQUE INDEX active_seat ON tickets(show_id,seat) WHERE state='active';")

# Only show the inputs relevant to this migration, never the full shop fixture.
clients = "clients(id int PRIMARY KEY, name text NOT NULL)"
orders = "orders(id int PRIMARY KEY, …)"
sessions = "shows(id int PRIMARY KEY)  —  1, 2"
sources = {
    "89-sku": "",
    "89-owner": clients,
    "89-line": orders,
    "89-once": orders,
    "90-snapshot": orders + "\nproducts(sku text PRIMARY KEY, price int NOT NULL)",
    "90-pair": "variants(sku text, size text, PRIMARY KEY(sku,size))",
    "90-split": "raw_sales(order_id int, sku text, name text, qty int, price int)",
    "105-shows": "films(id int PRIMARY KEY)  —  1, 2",
    "105-guest": sessions + "\n" + clients,
    "105-code": "tickets(id int PRIMARY KEY)  —  1, 2, 3",
    "105-seats": sessions,
    "105-resale": sessions,
}
for chapter in modules:
    for exercise in chapter["items"]:
        if exercise["id"] in sources:
            exercise["inputSchema"] = sources[exercise["id"]]
