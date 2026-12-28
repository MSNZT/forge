"""Model behaviour is checked with writes to a disposable PostgreSQL transaction."""
from .spec import module, task


def design(slug, title, rule, note, hint, table, columns, ddl, valid, invalid, pk, before=""):
    answer = f"CREATE TABLE {table} (\n    " + ",\n    ".join(ddl) + "\n);"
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

Первичный ключ (PRIMARY KEY) однозначно определяет строку. Внешний ключ (REFERENCES) требует, чтобы указанная строка родителя существовала. Сам по себе внешний ключ допускает NULL. Для обязательного поля добавь NOT NULL. CHECK (qty > 0) тоже пропускает NULL, потому что результат сравнения неизвестен.

Здесь уже работает PostgreSQL. В migration.sql создай только запрошенную таблицу. Все числа целые, названия и коды текстовые. UNIQUE запрещает повтор значения. Например, order_id int NOT NULL UNIQUE REFERENCES orders(id) требует номер существующего заказа и не допускает вторую строку с тем же номером. В терминале набери psql, затем BEGIN;, на отдельных строках \\i migration.sql и \\d имя_таблицы, затем ROLLBACK; и \\q. Проверка пробует разрешённые и запрещённые записи. Каждый раз исходные данные остаются на месте.""",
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

Возьмём выгрузку продаж, где одна строка соответствует паре «заказ, товар». В первой нормальной форме (1НФ) каждая ячейка хранит одно значение своего типа. Если нужно отдельно учитывать количество каждой книги, строка с перечнем названий через запятую мешает этой задаче. Выдели позиции.

Вторая нормальная форма (2НФ) требует, чтобы неключевые атрибуты не зависели от части какого-либо кандидатного ключа. Кандидатный ключ — минимальный набор полей, определяющий строку. Название книги определяется одним кодом товара. Вынеси его в каталог. Количество относится ко всей паре и остаётся в позиции.

Для 3НФ проверь ещё одну цепочку. Номер заказа определяет клиента, а клиент — текущее имя. Если имя записано в каждом заказе, исправлять опечатку придётся много раз. Храни имя в clients. В общем случае для каждой нетривиальной зависимости X → A либо X однозначно определяет строку, либо A входит хотя бы в один кандидатный ключ.

В каждой задаче свои исходные таблицы. Для переноса строк используй INSERT INTO новая_таблица SELECT поля FROM старая_таблица. Добавь DISTINCT после SELECT, если нужны только разные сочетания значений. Сверь исходные данные с результатом обратного соединения таблиц. Посмотри их через \\d в psql. Пиши DDL в migration.sql без BEGIN и COMMIT. Обновляй текущую цену и проверяй старый чек отдельно.""",
       ("""SELECT l.order_id, sum(l.qty * l.sold_at_cents)
FROM sale_lines l
GROUP BY l.order_id;""","В этом примере предполагаем, что таблица sale_lines уже создана. Здесь sold_at_cents означает цену единицы в момент продажи. Для расчёта старого чека каталог вообще не нужен."),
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
     "В raw_sales(order_id,sku,name,qty,price) товар имеет одно текущее название. Создай catalog(sku,name) и lines(order_id,sku,qty,price) с ключами sku и (order_id,sku). Свяжи lines.sku с catalog.sku. Перенеси все данные, сохрани raw_sales. Цена принадлежит покупке.",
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
