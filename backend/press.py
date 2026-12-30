"""Final design project. Only the application's SQL interface has fixed names."""
from .spec import modules, task, write

lesson = next(m for m in modules if m["id"] == "111")
source = """CREATE TABLE legacy(
  bill int, client int, customer text, sku text, title text,
  price int, qty int, agreed int
);
INSERT INTO legacy VALUES
(10,1,'Вера','A','Плакат',250,2,190),
(10,1,'Вера','B','Открытка',80,3,80),
(11,2,'Вера','A','Плакат',250,1,210),
(12,1,'Вера','A','Плакат',250,1,250);"""

brief = [
    ("Правила типографии", [
        "Номер клиента постоянный, имена могут совпадать. У счёта один существующий клиент. Клиент может ещё ничего не купить. Счёт можно открыть до добавления первой позиции.",
        "Код услуги sku уникален. Услуги с разными кодами могут одинаково называться. В прайсе хранится текущая цена price в копейках. Услугу можно завести до первой продажи.",
        "В одном счёте одна строка на код услуги. В ней положительное целое количество qty и согласованная цена единицы agreed. Обе цены целые, ноль разрешён. Все значения обязательны.",
        "Смена прайса не меняет выставленные счета. Нельзя удалять клиента со счетами, счёт с позициями или использованную услугу."
    ]),
    ("Что сдать", [
        "Начни с эскиза. Как отличить двух клиентов с одинаковым именем? Что зависит от пары полей? Запиши обоснование ключей. Эскиз и пояснение остаются в браузере для самопроверки.",
        "В migration.sql создай свои таблицы в 3НФ и перенеси данные из legacy. Сохрани исходник. Не добавляй BEGIN и COMMIT. Проверка выполняет миграцию в своей транзакции.",
        "Свяжи схему с приложением через пять представлений ниже. Имена и порядок столбцов относятся только к представлениям. Первые четыре поддерживают запись. Для простого представления одной таблицы PostgreSQL умеет передавать изменения её строкам.",
        "Через invoice_totals верни сумму qty × agreed по каждому счёту, включая 0 для пустого. Перед сдачей объясни, что произойдёт при повторе позиции, смене цены и удалении занятого кода."
    ])
]
contract = """api_clients(client, customer)
api_catalog(sku, title, price)
api_bills(bill, client)
api_lines(bill, sku, qty, agreed)
invoice_totals(bill, amount)"""

solution = """CREATE TABLE customers(
  id int PRIMARY KEY, name text NOT NULL
);
CREATE TABLE services(
  code text PRIMARY KEY, label text NOT NULL,
  cents int NOT NULL CHECK(cents>=0)
);
CREATE TABLE invoices(
  id int PRIMARY KEY, owner_id int NOT NULL REFERENCES customers
);
CREATE TABLE positions(
  invoice_id int REFERENCES invoices, code text REFERENCES services,
  units int NOT NULL CHECK(units>0),
  cents int NOT NULL CHECK(cents>=0),
  PRIMARY KEY(invoice_id,code)
);
INSERT INTO customers SELECT DISTINCT client,customer FROM legacy;
INSERT INTO services SELECT DISTINCT sku,title,price FROM legacy;
INSERT INTO invoices SELECT DISTINCT bill,client FROM legacy;
INSERT INTO positions SELECT bill,sku,qty,agreed FROM legacy;

CREATE VIEW api_clients(client,customer) AS SELECT id,name FROM customers;
CREATE VIEW api_catalog(sku,title,price) AS SELECT code,label,cents FROM services;
CREATE VIEW api_bills(bill,client) AS SELECT id,owner_id FROM invoices;
CREATE VIEW api_lines(bill,sku,qty,agreed) AS
  SELECT invoice_id,code,units,cents FROM positions;
CREATE VIEW invoice_totals(bill,amount) AS
  SELECT b.bill,coalesce(sum(l.qty::bigint*l.agreed),0)
  FROM api_bills b LEFT JOIN api_lines l ON l.bill=b.bill GROUP BY b.bill;"""

check = """python3 - <<'PRESS'
from collections import Counter
from pathlib import Path
import psycopg

sql = Path("migration.sql").read_text()
if not any(s.strip() and not s.lstrip().startswith('--') for s in sql.splitlines()):
    raise SystemExit("Начни с таблиц. Условие и формат представлений находятся слева.")

queries = {
    "api_clients": ("client,customer", "SELECT DISTINCT client,customer FROM legacy"),
    "api_catalog": ("sku,title,price", "SELECT DISTINCT sku,title,price FROM legacy"),
    "api_bills": ("bill,client", "SELECT DISTINCT bill,client FROM legacy"),
    "api_lines": ("bill,sku,qty,agreed", "SELECT bill,sku,qty,agreed FROM legacy"),
    "invoice_totals": ("bill,amount", "SELECT bill,sum(qty*agreed) FROM legacy GROUP BY bill")
}
def compare(db, view, expected):
    got=Counter(db.execute("SELECT "+queries[view][0]+" FROM "+view).fetchall())
    missing,extra=expected-got,got-expected
    if missing or extra:
        raise SystemExit(f"{view}. Не хватает {list(missing.elements())[:2]}. Лишние строки {list(extra.elements())[:2]}")

for more in (False, True):
    with psycopg.connect() as db:
        db.execute("SET LOCAL statement_timeout='3s'")
        if more:
            db.execute("INSERT INTO legacy VALUES (25,9,'Маяк','C','Плакат',0,4,0),(25,9,'Маяк','A','Плакат',250,5,170)")
        rows=Counter(db.execute("TABLE legacy").fetchall())
        expected={view:Counter(db.execute(query).fetchall()) for view,(_,query) in queries.items()}
        db.execute(sql)
        db.execute("SET CONSTRAINTS ALL IMMEDIATE")
        assert Counter(db.execute("TABLE legacy").fetchall())==rows, "Сохрани legacy целиком"
        for name,values in expected.items():
            cols=db.execute("SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=%s ORDER BY ordinal_position",(name,)).fetchall()
            assert [v[0] for v in cols]==queries[name][0].split(','), "Проверь поля "+name
            assert db.execute("SELECT relkind FROM pg_class WHERE oid=%s::regclass",(name,)).fetchone()==('v',), "Нужно представление "+name
            compare(db,name,values)
        db.execute("UPDATE api_catalog SET price=900 WHERE sku='A'")
        assert db.execute("SELECT price FROM api_catalog WHERE sku='A'").fetchall()==[(900,)]
        compare(db,"invoice_totals",expected["invoice_totals"])
        compare(db,"api_lines",expected["api_lines"])
        db.execute("INSERT INTO api_clients VALUES (31,'Вера'),(32,'Пётр')")
        db.execute("INSERT INTO api_catalog VALUES ('Z','Плакат',0),('F','Фольга',30)")
        db.execute("INSERT INTO api_bills VALUES (80,31),(81,31)")
        db.execute("INSERT INTO api_lines VALUES (80,'A',3,90),(80,'Z',1,0)")
        expected["invoice_totals"].update([(80,270),(81,0)])
        compare(db,"invoice_totals",expected["invoice_totals"])
        db.execute("UPDATE api_lines SET qty=4 WHERE bill=80 AND sku='A'")
        expected["invoice_totals"].subtract([(80,270)])
        expected["invoice_totals"].update([(80,360)])
        compare(db,"invoice_totals",expected["invoice_totals"])
        for bad in [
            "INSERT INTO api_clients VALUES (31,'Другой')",
            "INSERT INTO api_catalog VALUES ('F','Копия',30)",
            "INSERT INTO api_bills VALUES (80,32)",
            "INSERT INTO api_bills VALUES (82,777)",
            "INSERT INTO api_lines VALUES (80,'A',9,120)",
            "INSERT INTO api_lines VALUES (81,'X',1,0)",
            "INSERT INTO api_lines VALUES (777,'A',1,0)",
            "DELETE FROM api_clients WHERE client=31",
            "DELETE FROM api_catalog WHERE sku='A'",
            "DELETE FROM api_bills WHERE bill=80"
        ] + ["INSERT INTO api_lines VALUES (81,'A',"+pair+")" for pair in ("0,5","-1,5","1,-1","1,NULL","NULL,5")] + [
            f"UPDATE {name} SET {col}=NULL" for name,(fields,_) in queries.items()
            if name!="invoice_totals" for col in fields.split(',')
        ] + ["UPDATE api_catalog SET price=-1 WHERE sku='Z'"]:
            try:
                with db.transaction(force_rollback=True):
                    db.execute(bad)
                    db.execute("SET CONSTRAINTS ALL IMMEDIATE")
            except psycopg.IntegrityError:
                continue
            raise SystemExit("Схема разрешила нарушение правила. Попробуй "+bad)
        db.rollback()
PRESS"""

task("press","Проект · счета типографии",
     "В migration.sql перенеси заказы типографии из legacy в связанные таблицы по правилам проекта. Сохрани legacy. Через представления api_clients, api_catalog, api_bills и api_lines приложение должно читать и менять данные. В invoice_totals верни сумму каждого счёта по согласованным ценам, включая ноль для счёта без позиций. Имена внутренних таблиц выбери самостоятельно.\nПример\nДве единицы по 190 и три по 80 дают 620. В прайсе первая услуга уже стоит 250. Если взять эту цену, получится 740 вместо 620.",
     "В счёте 10 две позиции, но один клиент и один номер счёта. Услугу A продавали по трём разным ценам. Какое значение описывает услугу сегодня?",
     "Определи ключ каждого факта. Загрузку начни с таблиц, на которые ведут ссылки. Для пустых счетов проверь LEFT JOIN и COALESCE. Простое представление может переименовать поля без копирования данных.",
     solution,check,setup=write("legacy.sql",source)+"\npsql -X -v ON_ERROR_STOP=1 -f legacy.sql",
     file="migration.sql",starter="-- 1. Таблицы и ограничения\n\n-- 2. Загрузка legacy\n\n-- 3. Представления для приложения\n",lesson=lesson)
lesson["items"][-1].update(inputSchema=source,brief=brief,contract=contract)
