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
    c.execute("SET CONSTRAINTS ALL IMMEDIATE")
    if '{table}' == 'tickets' and 'state' in '{columns}'.split(', '):
        with c.transaction(force_rollback=True):
            c.execute("UPDATE tickets SET state='cancelled' WHERE id=2")
            c.execute("UPDATE tickets SET state='active' WHERE id=1")
            assert c.execute("SELECT id FROM tickets WHERE show_id=1 AND seat=7 AND state='active'").fetchall()==[(1,)], 'После отмены место должно освободиться'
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
       """В магазине один заказ содержит несколько разных товаров. У заказа есть номер и покупатель. У позиции есть код товара (sku) и количество (qty). Если хранить номер покупателя в каждой позиции, смена покупателя потребует обновления нескольких строк. Разделение на orders и позиции позволяет менять его в одной строке заказа и добавлять товары независимо друг от друга.

По правилам этого магазина одинаковые товары в заказе объединяют. Пара (order_id, sku) однозначно задаёт позицию. Убери любой столбец, и однозначность пропадёт. Это составной потенциальный ключ. PRIMARY KEY закрепляет выбранный ключ в схеме, исключает повторы и NULL в каждом его столбце. Если появится требование продавать один товар несколькими строками с разными скидками, паре придётся искать замену, например (order_id, line_no).

Ограничение REFERENCES orders(id) требует, чтобы для указанного номера существовал заказ. Само по себе оно допускает несколько ссылок на одного родителя. Добавление UNIQUE к order_id ограничит заказ одной позицией. Для таблицы чеков такое ограничение уместно, если на заказ допускается максимум один чек. Обязательное наличие чека у каждого заказа из этого правила не следует. По умолчанию удалить родителя при оставшихся ссылках нельзя.

CHECK (qty > 0) запрещает ноль и отрицательные числа. При qty равном NULL сравнение даёт неизвестный результат, а CHECK отклоняет только ложь. Поэтому обязательному количеству нужен ещё и NOT NULL. Аналогично для обязательного уникального кода укажи UNIQUE и NOT NULL. Разрешённый пропуск отличается от пустой строки, которая является обычным текстовым значением.

В migration.sql создай только требуемую таблицу. Числа целые, коды и названия текстовые. В psql начни транзакцию командой BEGIN; затем на отдельных строках введи \\i migration.sql и \\d имя_таблицы. Проверь допустимые записи, затем попробуй ровно одно нарушение. После ошибки внутри транзакции выполни ROLLBACK; перед новой попыткой. Для следующей проверки создай таблицу заново, поскольку откат отменяет и CREATE TABLE.""",
       ("""CREATE TABLE favorites (
    client_id int REFERENCES clients(id),
    sku text,
    PRIMARY KEY (client_id, sku)
);""","Аня и Олег могут добавить одну и ту же книгу. Дважды добавить её Ане нельзя. Оба поля обязательны благодаря первичному ключу."),
       "Можно ли гарантировать наличие хотя бы одной позиции у каждого заказа внешним ключом из позиций?",
       "Нет. Он проверяет родителя при записи позиции. Заказ без позиций вообще не вызывает эту проверку.", env="pg")

design("sku","Каталог без дублей","Используй текстовый артикул sku как первичный ключ. У каждого товара должно быть название name типа text. Название не идентифицирует товар и может повторяться.\nПример\n('t1','Чай') и ('t2','Чай') допустимы. Ещё одна строка ('t1','Кофе') должна быть отклонена.",
       "Название меняется и не идентифицирует товар.","Объяви ограничения рядом с полями.",
       "catalog","sku, name",["sku text PRIMARY KEY","name text NOT NULL"],
       ["'t1','Чай'","'t2','Чай'"],["'t1','Кофе'","'t3',NULL"],["sku"])
design("owner","Чей адрес","Оба поля целочисленные. Первичный ключ id обозначает адрес. Для каждого адреса обязателен client_id со ссылкой на clients(id). Разреши несколько адресов одному клиенту. Запрети удаление клиента, пока на него ссылаются адреса.\nПример\nСтроки (10,1) и (11,1) допустимы вместе. Строка (12,NULL) недопустима.",
       "Несколько адресов могут ссылаться на одного владельца.","Уникальность нужна только для id. Не включай каскадное удаление.",
       "addresses","id, client_id",["id int PRIMARY KEY","client_id int NOT NULL REFERENCES clients(id)"],
       ["1,1","2,1","3,4"],["4,999","5,NULL","DELETE FROM clients WHERE id=4","UPDATE addresses SET client_id=999 WHERE id=1"],["id"])
design("line","Товар внутри заказа","Объяви первичный ключ (order_id,sku). Номер заказа order_id типа int ссылается на orders(id), артикул sku имеет тип text. Обязательное целое количество qty должно быть больше нуля. Один товар может входить в разные заказы.\nПример\nПосле (1,'a',2) можно добавить (2,'a',2). Для изменения количества в первом заказе нужна правка строки. Вторая строка (1,'a',3) нарушает ключ.",
       "У каждого заказа собственный набор товаров.","Первичный ключ задай после списка колонок.",
       "lines","order_id, sku, qty",["order_id int REFERENCES orders(id)","sku text","qty int NOT NULL CHECK (qty > 0)","PRIMARY KEY (order_id, sku)"],
       ["1,'a',1","1,'b',2","2,'a',1"],["1,'a',2","999,'a',1","2,'b',0","2,'c',-1","2,'d',NULL"],["order_id","sku"])
design("once","Один чек на заказ","Задай целочисленный первичный ключ id и обязательную целочисленную ссылку order_id на orders(id). Заказ может существовать без чека. Второй чек на тот же заказ и удаление заказа с чеком должны завершаться ошибкой.\nПример\nПосле (10,1) и (11,2) нельзя ни добавить (12,1), ни сменить order_id чека 11 на 1.",
       "Нулевая связь выражается отсутствием строки чека.","Объедини UNIQUE, NOT NULL и REFERENCES.",
       "receipts","id, order_id",["id int PRIMARY KEY","order_id int NOT NULL UNIQUE REFERENCES orders(id)"],
       ["10,1","11,2"],["12,1","12,NULL","12,999","UPDATE receipts SET order_id=1 WHERE id=11","DELETE FROM orders WHERE id=1"],["id"])

module(90,"Проектирование БД","Нормализация и история цен",
       "Отдели свойства товара от факта продажи. Перенеси старые данные без потери истории.",
       """Каталог отвечает на вопрос о текущей стоимости товара. Позиция заказа фиксирует сумму за единицу при продаже. Для книги с ценой 500 в момент покупки и 600 сегодня повторная печать чека должна использовать 500. Обычная ссылка на товар находит его текущее состояние. Внешний ключ не запоминает прежние значения его столбцов.

В raw_sales пара (order_id, sku) определяет одну позицию. По условиям выгрузки у каждого sku есть одно текущее название. Проверить данные перед переносом можно группировкой по sku с HAVING COUNT(DISTINCT name) > 1. Если результат не пуст, перенос в справочник неоднозначен. Выбор MIN(name) скроет конфликт. Отдельно проверь отсутствующие названия, поскольку COUNT(DISTINCT name) пропускает NULL.

Название зависит от части составного ключа, поэтому выносим его вместе с sku в catalog. Количество и цену оставляем в lines. Для товара a в двух заказах есть две цены. Если сохранить только текущую цену и заменить ею обе исторические, связь с товаром останется корректной, а сумма чеков изменится. Проверка внешнего ключа такую ошибку не обнаружит.

Пара (sku, size) в variants определяет конкретный вариант. Если доступны a/S, a/M и b/M, проверка кода b и размера S по отдельности даст два совпадения. Варианта b/S среди них нет. FOREIGN KEY (sku, size) REFERENCES variants(sku, size) требует совпадения в одной строке. Задай обязательность обоих полей через NOT NULL. По умолчанию PostgreSQL пропускает проверку составной ссылки, если хотя бы одно поле равно NULL.

В migration.sql оставь команды без BEGIN и COMMIT. Сначала создай таблицы и ограничения, затем заполни каталог через INSERT INTO … SELECT DISTINCT и перенеси позиции. Соедини их по sku и сопоставь все пять полей с raw_sales в одинаковом порядке. EXCEPT ALL покажет строки слева, которых не хватает справа, учитывая повторы. Повтори сравнение в обратную сторону для поиска лишних строк. Сохрани исходную таблицу.""",
       ("""WITH sales(bill, units, paid, current_price) AS (
  VALUES (17,2,500,600), (18,1,600,600)
)
SELECT bill, units * paid AS receipt,
       units * current_price AS recalculated
FROM sales ORDER BY bill;""","В чеке 17 две книги обошлись в 1000 рублей. По новому прайсу получилось бы 1200. В чеке 18 обе формулы дают 600. Ошибка проявляется только тогда, когда цена успела измениться. В задании о продаже sold_at_cents — цена одной единицы в момент продажи."),
       "Всегда ли повторяющееся значение означает нарушение нормальной формы?",
       "Нет. Две покупки по одинаковой цене — два факта. Зависимости определяют по правилам предметной области. Нескольких похожих строк недостаточно.",env="pg")

products="psql -v ON_ERROR_STOP=1 -c \"CREATE TABLE products(sku text PRIMARY KEY, price int NOT NULL); INSERT INTO products VALUES ('a',500),('b',900);\""
design("snapshot","Цена в момент продажи","Задай первичный ключ (order_id,sku) и ссылки на orders(id) и products(sku). Номер заказа целый, артикул текстовый. В каждой позиции сохрани целое количество qty > 0 и целую цену единицы на момент продажи sold_at_cents ≥ 0. Оба значения обязательны. Изменение products.price не должно менять проданные позиции.\nПример\nВ (1,'a',2,400) цена единицы равна 400, сумма равна 800. Если в каталоге цена вырастет до 600, сумма этой позиции останется 800.",
       "Подарок стоит ноль. Пустая цена означает неизвестную стоимость.","Храни цену в самой позиции, отдельным целым числом.",
       "sale_lines","order_id, sku, qty, sold_at_cents",["order_id int REFERENCES orders(id)","sku text REFERENCES products(sku)","qty int NOT NULL CHECK(qty>0)","sold_at_cents int NOT NULL CHECK(sold_at_cents>=0)","PRIMARY KEY(order_id,sku)"],
       ["1,'a',2,400","2,'a',1,0","1,'b',1,800"],["1,'a',1,500","3,'x',1,1","999,'a',1,1","3,'a',0,50","3,'a',1,-1","3,'a',NULL,50","3,'a',1,NULL"],["order_id","sku"],products)
design("pair","Правильный вариант товара","Сделай текстовые поля (sku,size) составным первичным ключом и одновременно ссылкой на пару variants(sku,size). В справочнике есть a/S, a/M и b/M. Запрети удаление используемых вариантов. Количество qty обязательно и должно быть целым числом от нуля включительно.\nПример\n('a','S',0) допустимо. ('b','S',1) недопустимо, хотя и артикул b, и размер S встречаются в справочнике.",
       "Оба значения b и S по отдельности известны. Их сочетания в каталоге нет.","Задай FOREIGN KEY (sku,size) REFERENCES variants(sku,size).",
       "availability","sku, size, qty",["sku text","size text","qty int NOT NULL CHECK(qty>=0)","PRIMARY KEY(sku,size)","FOREIGN KEY(sku,size) REFERENCES variants(sku,size)"],
       ["'a','S',0","'a','M',2","'b','M',1"],["'b','S',1","UPDATE availability SET qty=-1","UPDATE availability SET qty=NULL","DELETE FROM variants WHERE sku='a'"],["sku","size"],
       """psql -v ON_ERROR_STOP=1 -c "CREATE TABLE variants(sku text,size text,PRIMARY KEY(sku,size)); INSERT INTO variants VALUES ('a','S'),('a','M'),('b','M');" """)

task("split","Разобрать выгрузку",
     "Перенеси raw_sales(order_id,sku,name,qty,price) в две таблицы. В catalog(sku,name) храни единственное текущее название каждого артикула, первичный ключ sku. В lines(order_id,sku,qty,price) сохрани каждую покупку с её количеством и ценой единицы. Первичный ключ (order_id,sku), внешний ключ sku ссылается на catalog(sku). Все поля обязательны. Сохрани raw_sales без изменений.\nПример\nПродажи (4,'c','Сок',2,80) и (5,'c','Сок',1,90) дают одну строку ('c','Сок') в catalog и две строки в lines с ценами 80 и 90.",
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
    positions = c.execute("SELECT order_id,sku,qty,price FROM lines ORDER BY 1,2").fetchall()
    assert positions==[(o,s,q,p) for o,s,_,q,p in original], 'В lines должны сохраниться ровно исходные позиции'
    assert c.execute("SELECT count(*) FROM catalog").fetchone()[0]==3
    assert not c.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('catalog','lines') AND is_nullable='YES'").fetchall(), 'Сделай поля обязательными'
    for table,names in [('catalog',{'sku'}),('lines',{'order_id','sku'})]:
        keys=c.execute("SELECT a.attname FROM pg_constraint k JOIN pg_attribute a ON a.attrelid=k.conrelid AND a.attnum=ANY(k.conkey) WHERE k.contype='p' AND k.conrelid=%s::regclass",(table,)).fetchall()
        assert {k[0] for k in keys}==names, 'Состав ключа '+table
    try:
        with c.transaction():
            c.execute("INSERT INTO lines(order_id,sku,qty,price) VALUES (9,'x',1,5)")
            c.execute("SET CONSTRAINTS ALL IMMEDIATE")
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
       """Фильм имеет собственный идентификатор и название. Сеанс определяет конкретный показ фильма в зале в выбранное время. Продажа относится к сеансу. Если привязать место только к фильму, билет на субботу помешает продать то же кресло в воскресенье. Чтобы выбрать правильную связь, выясни, при каком событии заново возникает право продать место.

Для каждой стороны связи запиши минимальное и максимальное число связанных строк. Фильм разрешено создать до публикации расписания. У него от нуля до многих сеансов. Каждый сеанс показывает ровно один фильм. Такую связь на диаграмме сущностей и связей (ER) обозначают как «один ко многим». Минимум ноль со стороны фильма и минимум один со стороны сеанса описывают разные требования.

Номер фильма хранится на стороне множества, в строке сеанса. REFERENCES проверяет существование указанного фильма, NOT NULL запрещает отсутствие ссылки. Ограничение UNIQUE на номере фильма в сеансах случайно запретило бы повторные показы. Для гостевой покупки можно разрешить NULL в ссылке на покупателя, сохранив проверку всех заполненных номеров.

Пока штрихкод не выпущен, билет уже существует. В отдельной таблице кодов можно объявить ticket_id одновременно первичным и внешним ключом. В результате у билета будет максимум одна запись кода. Уникальность самого текста кода задаётся отдельно. Без этого правила два разных билета смогут предъявить одинаковый код на входе.

Один клиент посещает разные показы, а у одного показа много клиентов. Через билет фиксируются обе ссылки и свойства конкретной продажи. Пара из клиента и сеанса не годится в качестве ключа билета, поскольку один клиент может купить два места. Среди действующих билетов однозначным должно быть сочетание сеанса и места.

Уникальная тройка (show_id, seat, state) не позволит отменить вторую продажу того же места. Строка cancelled уже существует. Частичный уникальный индекс ограничивает только строки, удовлетворяющие WHERE state = 'active'. Отмена выводит строку из индекса, сохраняя её в таблице. Проверка действует и при UPDATE, поэтому возврат старого билета в активное состояние при занятом месте завершится ошибкой.

В migration.sql создай только указанную таблицу и её ограничения. Номера мест и идентификаторы целые, коды и состояния текстовые. Родительские таблицы подготовлены отдельно для каждой задачи. Не удаляй родительские записи с зависимыми строками. В задаче о повторной продаже проверь отдельно две отмены подряд и попытку оформить два действующих билета на одно место.""",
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
       "Первичный ключ сеанса id и номер фильма film_id имеют тип int. Каждый сеанс обязан ссылаться на существующий films(id). Фильм может не иметь сеансов или иметь несколько. Запрети удалять фильм, пока у него есть сеансы.\nПример\nДля фильма 1 допустимы (10,1) и (11,1) одновременно. Удалить фильм 1 после этого нельзя.",
       "Значение film_id может повторяться.","Добавь NOT NULL REFERENCES films(id).",
       "shows","id, film_id",["id int PRIMARY KEY","film_id int NOT NULL REFERENCES films(id)"],
       ["10,1","11,1"],["12,NULL","13,99","DELETE FROM films WHERE id=1"],["id"],films)
design("guest","Билет без регистрации",
       "Все поля целочисленные. Первичный ключ id обозначает билет. Ссылка show_id на shows(id) обязательна. Ссылка client_id на clients(id) может быть NULL для гостя. Один клиент может купить несколько билетов на один сеанс. Запрети удаление сеанса с билетами.\nПример\nДопусти (10,1,NULL), (11,1,1) и (12,1,1) вместе. Отклони билет без сеанса, даже если его купил гость.",
       "Пустая ссылка и ссылка на несуществующего человека имеют разный смысл.","Не добавляй NOT NULL к client_id.",
       "tickets","id, show_id, client_id",["id int PRIMARY KEY","show_id int NOT NULL REFERENCES shows(id)","client_id int REFERENCES clients(id)"],
       ["10,1,NULL","11,1,1","12,1,1","13,2,1"],["14,99,1","14,NULL,1","14,1,999","DELETE FROM shows WHERE id=1"],["id"],shows)
design("code","Штрихкод для билета",
       "Назначь ticket_id целочисленным первичным ключом и внешним ключом на tickets(id). Есть билеты 1, 2, 3. Билет может пока не иметь кода. Выданный code должен быть текстовым, обязательным и уникальным среди всех билетов. Запрети удалять билет с кодом.\nПример\nПосле (1,'A') отклони (1,'B') из-за повторного билета и (2,'A') из-за повторного кода.",
       "Один и тот же билет нельзя зарегистрировать дважды, код тоже нельзя выдать двум билетам.","Для второго правила используй UNIQUE.",
       "barcodes","ticket_id, code",["ticket_id int PRIMARY KEY REFERENCES tickets(id)","code text NOT NULL UNIQUE"],
       ["1,'A'","2,'B'"],["1,'C'","3,'A'","3,NULL","4,'D'","DELETE FROM tickets WHERE id=1"],["ticket_id"],
       """psql -v ON_ERROR_STOP=1 -c "CREATE TABLE tickets(id int PRIMARY KEY); INSERT INTO tickets VALUES(1),(2),(3);" """)
design("seats","Одно кресло в разные дни",
       "Оба поля имеют тип int. Первичный ключ (show_id,seat) описывает кресло в пределах сеанса. Номер кресла строго положителен. Ссылка на shows(id) обязательна. В базе есть сеансы 1 и 2. Запрети удалять сеанс с бронями.\nПример\nДопусти (1,7), (2,7) и (1,8) вместе. Повтор (1,7) и бронь (2,0) недопустимы.",
       "Сначала проверь, что кресло 7 можно занять на обоих сеансах.","Ограничь всю пару одним PRIMARY KEY.",
       "reserved","show_id, seat",["show_id int REFERENCES shows(id)","seat int CHECK(seat>0)","PRIMARY KEY(show_id,seat)"],
       ["1,7","2,7","1,8"],["1,7","2,0","2,-1","3,2","DELETE FROM shows WHERE id=1"],["show_id","seat"],shows)
design("resale","Продать место после отмены",
       "Все поля обязательны. Задай первичный ключ id, ссылку show_id на shows(id) и положительный номер кресла seat. Эти три поля целочисленные. Текстовое состояние state допускает только active и cancelled. В каждой паре (show_id,seat) разреши любое количество отменённых билетов и максимум один активный. Соблюдай правило при INSERT и UPDATE. Запрети удалять сеансы с билетами.\nПример\nПосле отмены билета 1 на кресло 7 сеанса 1 можно продать билет 2 на это место. Пока билет 2 активен, вернуть билет 1 в active нельзя. На сеансе 2 то же кресло свободно.",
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
