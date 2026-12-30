"""Two independent PostgreSQL connections and a deterministic order of events."""
from .spec import module, modules, task, write
from .pg_demos import race_setup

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

module(94,"PostgreSQL","Изоляция транзакций и конкурентное списание",
    "Посмотри, как версии строк, блокировки и порядок запросов влияют на остаток.",
    """Транзакция объединяет команды до COMMIT или ROLLBACK. Изоляция определяет, какие изменения других транзакций доступны внутри неё. Снимок видимости задаёт набор видимых версий строк. Он не копирует таблицу целиком. В PostgreSQL при Read Committed обычный SELECT получает снимок на начало команды, поэтому следующий SELECT может увидеть данные, зафиксированные между чтениями.

При Repeatable Read снимок для запросов фиксируется первой командой, требующей снимка. Сам BEGIN ещё не читает таблицу. Если другая сессия завершит продажу до первого чтения, отчёт может сразу увидеть её. SET TRANSACTION ISOLATION LEVEL выбирает режим текущей транзакции до первого запроса к данным. Собственные изменения видны и при повторяемом чтении.

Запусти python3 observe.py и затем python3 observe.py repeat. Сессия А читает исходный остаток 5, сессия Б фиксирует уменьшение до 4. Второе чтение А в прежней транзакции даёт 4 при Read Committed и 5 при Repeatable Read. После COMMIT новый запрос А показывает 4 в обоих случаях. PostgreSQL хранит версии строк, поэтому отчёт может читать прежнее состояние без запрета продажи.

Если два обработчика прочитают остаток 5 и каждый решит продать 3, оба предварительных решения положительны. Перенеси проверку qty >= 3 в WHERE того же UPDATE, который уменьшает qty. При Read Committed второй UPDATE дождётся первого. После его фиксации PostgreSQL заново проверит условие на обновлённой версии. После отката первой продажи останется исходное количество. RETURNING возвращает изменённые строки. Пустой результат означает отсутствие подходящей строки.

SELECT … FOR UPDATE удерживает выбранные строки до завершения транзакции. SKIP LOCKED позволяет перейти к следующей доступной записи. Это удобно для независимых заданий очереди. Для покупки конкретного товара пропуск занятой строки не доказывает отсутствие товара. Когда нужны несколько строк, выбирай их по одному порядку во всех обработчиках, чтобы уменьшить риск взаимной блокировки.

В answer.sql оставь одну запрошенную команду. Если проверка уже открыла транзакцию, не добавляй BEGIN или COMMIT. Для задания с выдачей строк различай блокировку и изменение данных. Для продажи возвращай ровно запрошенные поля. При более строгой изоляции конкурентная запись может привести к ошибке сериализации. В таком случае решение принимают заново в новой транзакции.""",
    ("""SELECT id, qty FROM lab_stock ORDER BY id;""","В начале опыта на первой полке 5 коробок, на второй 2, на третьей 3. Практика работает с lab_stock. Для сравнения режимов чтения скрипт observe.py создаёт отдельную таблицу."),
    "Исчезнет ли конкуренция, если просто поднять уровень изоляции?",
    "Нет. Например, в Repeatable Read попытка обновить изменённую конкурентом строку может завершиться ошибкой сериализации. Тогда начни всю транзакцию заново.",
    env="pg",setup=race_setup+"\n"+write("observe.py",observe)+"\n"+write("stock.sql",lab_schema)+"\npsql -v ON_ERROR_STOP=1 -f stock.sql")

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
    "В answer.sql напиши одну команду для смены уровня изоляции текущей транзакции на Repeatable Read. Сессия А уже выполнила BEGIN, но не читала данные. Чтения, продажу из сессии Б и COMMIT выполнит проверка. Не открывай новую транзакцию.\nПример\nВ первом чтении было 5, другая сессия зафиксировала 4. Второе чтение в первой транзакции по-прежнему даёт 5. После её окончания новое чтение даёт 4.",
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
    "В answer.sql одним UPDATE уменьши qty на единицу только у строки lab_stock с id=1 и положительным остатком. Верни один столбец с новым qty. Если остаток равен нулю, верни пустой набор строк. Не завершай транзакцию самостоятельно.\nПример\nПри остатке 1 первая продажа возвращает строку со значением 0. Повторная продажа не возвращает ни одной строки.",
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
    "В открытой транзакции выбери из lab_stock только id одной доступной строки с qty > 0 и минимальным id. Заблокируй её для изменения до конца транзакции. Занятые строки пропускай. Не меняй данные.\nПример\nПолки 1 и 2 имеют запас. Другая транзакция удерживает 1. Верни только 2 и удерживай её до конца своей транзакции.",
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
    "Перед переносом остатков выбери из lab_stock строки 1 и 3. Верни их id по возрастанию и удерживай обе для изменения. Не изменяй данные. Другая касса должна свободно работать со строкой 2.\nПример\nРезультат состоит из двух строк со значениями 1 и 3. Из другой сессии обновление строки 2 остаётся возможным.",
    "Единый порядок снижает риск взаимных блокировок между операциями.",
    "Отфильтруй id через IN, затем ORDER BY id FOR UPDATE.",
    "SELECT id FROM lab_stock WHERE id IN (1,3) ORDER BY id FOR UPDATE;",
    """    a.execute("BEGIN")
    assert a.execute(source).fetchall()==[(1,),(3,)], "Нужны два номера по возрастанию"
    assert b.execute("SELECT id FROM lab_stock ORDER BY id FOR UPDATE SKIP LOCKED").fetchall()==[(2,)], "Другая касса должна получить только 2"
    assert a.execute("SELECT id,qty FROM lab_stock ORDER BY id").fetchall()==[(1,5),(2,2),(3,3)]
    a.execute("COMMIT")
    assert len(b.execute("SELECT id FROM lab_stock FOR UPDATE NOWAIT").fetchall())==3""")

sql("entry","Витрина после пополнения",
    "Сессия А только что выполнила BEGIN с уровнем REPEATABLE READ и ещё не читала данные. Настрой только эту транзакцию так, чтобы два обычных SELECT видели разные зафиксированные остатки, если между ними касса Б пополнила склад. Транзакцию не закрывай.",
    "Важна видимость изменений между командами.","Установи уровень до чтения.",
    "SET TRANSACTION ISOLATION LEVEL READ COMMITTED;",
    """    a.execute('BEGIN ISOLATION LEVEL REPEATABLE READ')
    a.execute(source)
    assert a.info.transaction_status==psycopg.pq.TransactionStatus.INTRANS, "Сохрани открытую транзакцию"
    assert a.execute('SHOW transaction_isolation').fetchone()==('read committed',)
    for previous,n in [(2,7),(7,11)]:
        b.execute('BEGIN')
        b.execute('UPDATE lab_stock SET qty=%s WHERE id=2',(n,))
        assert a.execute('SELECT qty FROM lab_stock WHERE id=2').fetchone()==(previous,)
        b.execute('COMMIT')
        assert a.execute('SELECT qty FROM lab_stock WHERE id=2').fetchone()==(n,), "Изменение не видно после фиксации"
    a.execute('ROLLBACK')""")

sql("exam","Последние три коробки",
    "Одним UPDATE в answer.sql спиши 3 единицы из lab_stock с id=1, только если хватит остатка. Верни одну строку (id, новый qty) при успехе и ни одной при нехватке. Первая касса уже меняет остаток. Дождись её завершения. Проверка воспроизводит фиксацию и откат первой продажи, а также свободный склад.",
    "Проверь, какое число увидит второй продавец.","Учитывай нижнюю границу при записи.",
    "UPDATE lab_stock SET qty=qty-3 WHERE id=1 AND qty>=3 RETURNING id,qty;",
    """    import time
    from concurrent.futures import ThreadPoolExecutor
    b.execute("SET lock_timeout='4s'")
    b.execute("SET statement_timeout='5s'")
    with ThreadPoolExecutor(1) as pool:
        for start,taken,finish in [(5,3,'COMMIT'),(6,3,'COMMIT'),(7,3,'ROLLBACK'),(9,1,'COMMIT')]:
            a.execute("UPDATE lab_stock SET qty=%s WHERE id=1",(start,))
            a.execute("BEGIN")
            a.execute("UPDATE lab_stock SET qty=qty-%s WHERE id=1",(taken,))
            pid=b.info.backend_pid
            job=pool.submit(b.execute,source)
            try:
                deadline=time.monotonic()+2
                while not a.execute("SELECT pg_backend_pid()=ANY(pg_blocking_pids(%s))",(pid,)).fetchone()[0]:
                    if job.done():
                        job.result()
                        raise AssertionError("Вторая продажа не дождалась первой")
                    if time.monotonic()>deadline: raise AssertionError("Не обнаружено ожидание строки")
                    time.sleep(.02)
            except BaseException:
                a.execute("ROLLBACK")
                raise
            a.execute(finish)
            available=start-taken if finish=='COMMIT' else start
            final=available-3 if available>=3 else available
            got=job.result(timeout=3).fetchall()
            assert got==([(1,final)] if available>=3 else []), "Сверь RETURNING после "+finish
            assert a.execute('SELECT * FROM lab_stock ORDER BY id').fetchall()==[(1,final),(2,2),(3,3)], "Проверь итог склада"
    for start in [0,2,3]:
        a.execute('UPDATE lab_stock SET qty=%s WHERE id=1',(start,))
        assert b.execute(source).fetchall()==([(1,0)] if start==3 else [])
        assert a.execute('SELECT qty FROM lab_stock WHERE id=1').fetchone()==(0 if start==3 else start,)""")
