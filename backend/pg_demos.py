"""Small programs copied into the existing PostgreSQL containers by lesson setup."""
from .spec import write

race = '''import argparse
import time
from concurrent.futures import ThreadPoolExecutor
import psycopg

cli = argparse.ArgumentParser(description="Две продажи в Read Committed")
cli.add_argument("stock", type=int, choices=range(2, 10))
cli.add_argument("action", choices=["commit", "rollback"])
args = cli.parse_args()
with psycopg.connect(autocommit=True) as a, psycopg.connect(autocommit=True) as b:
    # Both clients need the same relation. Do not edit the practice table.
    table = "sale_demo_" + str(a.info.backend_pid)
    a.execute(f"CREATE TABLE {table}(qty int NOT NULL CHECK(qty>=0))")
    try:
        a.execute(f"INSERT INTO {table} VALUES(%s)", (args.stock,))
        sell = f"UPDATE {table} SET qty=qty-%s WHERE qty>=%s RETURNING qty"
        b.execute("SET statement_timeout='5s'")
        a.execute("BEGIN")
        print("А списала 2. Пока только А видит", a.execute(sell,(2,2)).fetchone()[0])
        print("Б читает до записи", b.execute(f"SELECT qty FROM {table}").fetchone()[0])
        pid = b.info.backend_pid
        with ThreadPoolExecutor(1) as pool:
            try:
                future = pool.submit(b.execute, sell, (4,4))
                end = time.monotonic()+3
                while not future.done():
                    blockers = a.execute("SELECT pg_blocking_pids(%s)",(pid,)).fetchone()[0]
                    if a.info.backend_pid in blockers:
                        print("Касса Б с PID", pid, "ждёт кассу А с PID", a.info.backend_pid)
                        break
                    if time.monotonic()>end:
                        raise RuntimeError("Не удалось наблюдать ожидание")
                    time.sleep(.02)
                if future.done():
                    print("Команда Б уже завершилась. До продажи не хватало четырёх коробок.")
                a.execute(args.action)
                print("А", args.action.upper())
            finally:
                if a.info.transaction_status:
                    a.execute("ROLLBACK")
            row = future.result().fetchone()
            print("Б списала 4" if row else "Б не продала товар")
        print("Итог", a.execute(f"SELECT qty FROM {table}").fetchone()[0])
    finally:
        if a.info.transaction_status:
            a.execute("ROLLBACK")
        a.execute(f"DROP TABLE {table}")
'''

snapshots = '''import psycopg

with psycopg.connect(autocommit=True) as observer, psycopg.connect(autocommit=True) as reader:
    def show(label):
        state, bound = observer.execute(
            "SELECT state,backend_xmin::text FROM pg_stat_activity WHERE pid=%s",
            (reader.info.backend_pid,)
        ).fetchone()
        print(label, "·", state, "· backend_xmin =", bound or "NULL")
    for level in ("READ COMMITTED", "REPEATABLE READ"):
        print(level)
        reader.execute("BEGIN ISOLATION LEVEL "+level)
        show("До запроса")
        reader.execute("SELECT qty FROM shelf").fetchall()
        show("Прочитали полки")
        reader.execute("COMMIT")
        show("После COMMIT")
'''

race_setup = write("race.py", race)
snapshot_setup = write("snapshots.py", snapshots)
