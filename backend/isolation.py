"""Two independent PostgreSQL connections and a deterministic order of events."""
from .spec import module, modules, task, write

lab_schema = """CREATE TABLE lab_stock(id int PRIMARY KEY,qty int NOT NULL CHECK(qty>=0));
INSERT INTO lab_stock VALUES(1,5),(2,2),(3,3);"""

observe = '''import sys
import psycopg

level = "REPEATABLE READ" if sys.argv[1:] == ["repeat"] else "READ COMMITTED"
with psycopg.connect(autocommit=True) as a, psycopg.connect(autocommit=True) as b:
    a.execute("CREATE TABLE demo_snapshot(qty int)")
    try:
        a.execute("INSERT INTO demo_snapshot VALUES(5)")
        a.execute("BEGIN ISOLATION LEVEL "+level)
        print(level, "• А до продажи",a.execute("SELECT qty FROM demo_snapshot").fetchone()[0])
        b.execute("UPDATE demo_snapshot SET qty=4")
        print("Б зафиксировал продажу, осталось 4")
        print("А в той же транзакции",a.execute("SELECT qty FROM demo_snapshot").fetchone()[0])
        a.execute("COMMIT")
        print("А после завершения",a.execute("SELECT qty FROM demo_snapshot").fetchone()[0])
    finally:
        if a.info.transaction_status: a.execute("ROLLBACK")
        a.execute("DROP TABLE demo_snapshot")
'''

module(94,"PostgreSQL","Две кассы и последний товар",
    "Посмотри, как версии строк, блокировки и порядок запросов влияют на остаток.",
    """На складе пять коробок. Пока сотрудник сверяет отчёт, касса продаёт одну. Что должен показать второй запрос сотрудника — пять или четыре? Оба ответа бывают полезны. Покупателю нужен свежий остаток. Для длинного отчёта важнее, чтобы все части описывали один момент.

Запусти в терминале python3 observe.py, затем python3 observe.py repeat. Обе команды открывают по два настоящих подключения к PostgreSQL. В режиме Read Committed новый SELECT получает свежий снимок. В Repeatable Read снимок для чтений сохраняется от первого запроса к данным до конца транзакции. Свои изменения транзакция видит. Сравни второй и третий вывод кассы А.

PostgreSQL хранит версии строк. Это основа MVCC. Пока одна касса меняет остаток, другая обычно может прочитать прежнюю зафиксированную версию без ожидания. Старый снимок может удерживать нужные ему версии. Обычный VACUUM освобождает место для повторного использования там, где старые версии уже никому не нужны. Не стоит держать транзакцию открытой, пока человек выбирает способ оплаты.

Для продажи удобно объединить проверку и уменьшение остатка в одном UPDATE с условием. В Read Committed конкурентный UPDATE может подождать, затем заново проверить условие на изменившейся строке. RETURNING вернёт только затронутые строки. Отсутствие строки отличается от остатка ноль после успешной продажи.

Если работники разбирают независимые задания, SELECT ... FOR UPDATE SKIP LOCKED позволяет взять следующее свободное. Для финансового отчёта такой пропуск исказит итог. Когда нужны сразу два товара, захватывай их в одном порядке во всех процессах. Иначе каждый может ждать второго, удерживая первый. При взаимной блокировке PostgreSQL прерывает одну транзакцию. При повторе нужно заново выполнить все её шаги, включая чтение.

Пиши решение в answer.sql. В проверке есть две сессии, А выполняет твой SQL, Б меняет данные или удерживает блокировку. Для первых опытов можешь повторять python3 observe.py. Сценарий использует отдельную таблицу. Проверка готовит свои данные заново.""",
    ("""UPDATE stock
SET qty = qty - 2
WHERE id = 1 AND qty >= 2
RETURNING id, qty;""","При остатке 2 результатом будет строка (1, 0). Если осталась только одна коробка, строк результата не будет. Сравни эти два случая перед написанием обработчика."),
    "Исчезнет ли конкуренция, если просто поднять уровень изоляции?",
    "Нет. Например, в Repeatable Read попытка обновить изменённую конкурентом строку может завершиться ошибкой сериализации. Тогда начни всю транзакцию заново.",
    env="pg",setup=write("observe.py",observe)+"\n"+write("stock.sql",lab_schema)+"\npsql -v ON_ERROR_STOP=1 -f stock.sql")

modules[-1]["extra_schema"] = lab_schema

prefix = """python3 - <<'CHECK'
from pathlib import Path
import psycopg
source=Path('answer.sql').read_text().strip()
with psycopg.connect(autocommit=True) as a, psycopg.connect(autocommit=True) as b:
    for c in (a,b):
        c.execute("SET lock_timeout='800ms'")
        c.execute("SET statement_timeout='2s'")
    a.execute("TRUNCATE lab_stock")
    a.execute("INSERT INTO lab_stock VALUES(1,5),(2,2),(3,3)")
"""


def sql(slug,title,goal,note,hint,answer,check):
    task(slug,title,goal,note,hint,answer,prefix+check+"\nCHECK",
        file="answer.sql",starter="-- Таблица lab_stock(id int PRIMARY KEY, qty int NOT NULL)\n")


sql("snapshot","Стабильный отчёт",
    "А уже выполнила BEGIN. Задай Repeatable Read одной командой до первого чтения. Проверка прочитает остаток дважды, между чтениями Б продаст единицу. После COMMIT новая версия должна стать видна.",
    "Уровень задают до чтения таблицы.","Начни с SET TRANSACTION ISOLATION LEVEL.",
    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ;",
    """    a.execute("BEGIN")
    a.execute(source)
    assert a.execute("SHOW transaction_isolation").fetchone()==('repeatable read',), "Проверь уровень этой транзакции"
    assert a.execute("SELECT qty FROM lab_stock WHERE id=1").fetchone()==(5,)
    b.execute("UPDATE lab_stock SET qty=4 WHERE id=1")
    assert a.execute("SELECT qty FROM lab_stock WHERE id=1").fetchone()==(5,), "Снимок изменился"
    a.execute("COMMIT")
    assert a.execute("SELECT qty FROM lab_stock WHERE id=1").fetchone()==(4,)""")

sql("sell","Две продажи подряд",
    "Одним UPDATE продай одну единицу товара 1 из lab_stock при положительном остатке. Верни только новый qty. При нехватке не меняй строки. Обе кассы выполнят твой запрос по очереди.",
    "Касса, получившая ноль, продала последний товар.","Объедини id и qty в WHERE.",
    "UPDATE lab_stock SET qty=qty-1 WHERE id=1 AND qty>0 RETURNING qty;",
    """    for start in [1,0,4]:
        a.execute("UPDATE lab_stock SET qty=%s WHERE id=1",(start,))
        for c in (a,b):
            got=c.execute(source).fetchall()
            expected=[(start-1,)] if start>0 else []
            assert got==expected, f"Остаток {start}, ожидалось {expected}, получено {got}"
            start=max(0,start-1)
            assert c.execute("SELECT id,qty FROM lab_stock ORDER BY id").fetchall()==[(1,start),(2,2),(3,3)], "Проверь, что изменился только нужный товар" """)

sql("claim","Свободная ячейка",
    "В открытой транзакции выбери из lab_stock только id одной доступной строки с qty > 0 и минимальным id. Заблокируй её для изменения до конца транзакции. Занятые строки пропускай. Не меняй данные.",
    "Другой работник должен получить другую строку даже до COMMIT первого.",
    "После ORDER BY и LIMIT 1 добавь FOR UPDATE SKIP LOCKED.",
    "SELECT id FROM lab_stock WHERE qty>0 ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED;",
    """    for held,want in [(1,2),(2,1),(3,2)]:
        a.execute("UPDATE lab_stock SET qty=%s WHERE id=1",(0 if held==3 else 5,))
        b.execute("BEGIN")
        b.execute("SELECT id FROM lab_stock WHERE id=%s FOR UPDATE",(held,))
        a.execute("BEGIN")
        assert a.execute(source).fetchall()==[(want,)], "Выбери первую свободную строку"
        assert b.execute("SELECT id FROM lab_stock ORDER BY id FOR UPDATE SKIP LOCKED").fetchall()==[(i,) for i in (1,2,3) if i!=want], "Удерживай только выбранную строку"
        a.execute("ROLLBACK")
        b.execute("ROLLBACK")""")

sql("guard","Только нужные блокировки",
    "Перед переносом остатков выбери из lab_stock строки 1 и 3. Верни их id по возрастанию и удерживай обе для изменения. Не изменяй данные. Другая касса должна свободно работать со строкой 2.",
    "Единый порядок снижает риск взаимных блокировок между операциями.",
    "Отфильтруй id через IN, затем ORDER BY id FOR UPDATE.",
    "SELECT id FROM lab_stock WHERE id IN (1,3) ORDER BY id FOR UPDATE;",
    """    a.execute("BEGIN")
    assert a.execute(source).fetchall()==[(1,),(3,)], "Нужны два номера по возрастанию"
    assert b.execute("SELECT id FROM lab_stock ORDER BY id FOR UPDATE SKIP LOCKED").fetchall()==[(2,)], "Другая касса должна получить только 2"
    assert a.execute("SELECT id,qty FROM lab_stock ORDER BY id").fetchall()==[(1,5),(2,2),(3,3)]
    a.execute("COMMIT")
    assert len(b.execute("SELECT id FROM lab_stock FOR UPDATE NOWAIT").fetchall())==3""")
