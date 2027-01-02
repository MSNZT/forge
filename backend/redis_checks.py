"""Checks executed against the lesson's Redis, inside the disposable lab."""


def state_check(*, name="Tea", stock=5, price="900", expiring=False):
    return f"""python3 - <<'REDIS_STATE'
import redis
db = redis.Redis(decode_responses=True)
for key, value in {{"price:42": {price!r}, "price:77": "0", "session:17": "active", "visits": "10"}}.items():
    assert db.get(key) == value, f'Проверь значение {{key}}. Ожидается {{value!r}}'
    if key == "price:42" and {expiring}:
        assert 1 <= db.ttl(key) <= 300, 'Для price:42 нужен остаток TTL от 1 до 300 секунд'
    elif value is not None:
        assert db.ttl(key) == -1, f'Ключ {{key}} должен оставаться бессрочным'
assert not db.exists("price:999"), 'У товара 999 нет цены'
assert db.hgetall("card:42") == {{"name": {name!r}, "available": "{stock}"}}, 'Сверь оба поля card:42'
assert db.ttl("card:42") == -1, 'У карточки не было срока действия'
REDIS_STATE"""


def script_check(script):
    return "python3 - " + script + " <<'REDIS_SCRIPT'\n" + CONTRACT + "\nREDIS_SCRIPT"


CONTRACT = r'''
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import redis

script = sys.argv[1]
assert Path(script).is_file(), f'Создай файл /lab/{script}'
db = redis.Redis(decode_responses=True)


def call(*args):
    result = subprocess.run(["bash", script, *map(str, args)], text=True,
                            capture_output=True, timeout=4, stdin=subprocess.DEVNULL)
    assert result.returncode == 0, f'{script} {args} завершился с ошибкой. {result.stderr[:200]}'
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f'Ожидается одна строка ответа на вызов {script} {args}'
    return lines[0]


def race(args):
    gate = threading.Barrier(len(args), timeout=3)
    def run(values):
        gate.wait()
        return call(*values)
    with ThreadPoolExecutor(max_workers=len(args)) as pool:
        return list(pool.map(run, args))


def now():
    sec, usec = db.time()
    return sec * 1000 + usec // 1000


def deadline(key, before, seconds):
    after = now()
    end = db.pexpiretime(key)
    assert before + seconds*1000 <= end <= after + seconds*1000, (
        f'При создании {key} задай срок {seconds} секунд. Сейчас PTTL равен {db.pttl(key)} мс')
    return end


def counter():
    # Allow experimentation before grading. Restore the student's previous state.
    raw = redis.Redis()
    old = raw.dump("visits")
    expires = raw.pexpiretime("visits")
    try:
        for start, step in [(17, 2), (125, 7)]:
            db.set("visits", start)
            got = race([(step,)] * 8)
            expected = [str(start + step*i) for i in range(1, 9)]
            assert sorted(got) == sorted(expected), (
                f'Старт {start}, шаг {step}. Нужны ответы {expected} в любом порядке. Получено {got}')
            assert db.get("visits") == expected[-1], 'Потеряно обновление visits'
            assert call(3) == str(start + 8*step + 3), 'Используй переданный шаг N'
            assert db.get("visits") == str(start + 8*step + 3), 'Проверь итог visits'
    finally:
        if old is not None and (expires == -1 or expires > now()):
            raw.restore("visits", max(0, expires), old, replace=True, absttl=expires > 0)
        else:
            db.delete("visits")


def creation():
    quota = script == "quota"
    prefix, seconds = ("quota", 120) if quota else ("notice", 300)
    # Reserve unused IDs. Never delete a key that existed before this run.
    while True:
        start = 1000 + secrets.randbelow(900000)
        ids = range(start, start + 4)
        keys = [f"{prefix}:{n}" for n in ids]
        if not db.exists(*keys):
            break
    def invoke(i, value):
        return call(ids[i], value) if quota else call(ids[i])
    try:
        for i, ttl in [(0, 600), (1, None)]:
            value = "0" if quota else "prior"
            db.set(keys[i], value, ex=ttl)
            end = db.pexpiretime(keys[i])
            assert invoke(i, 50) == (value if quota else "SKIP"), 'Ключ уже существует'
            assert db.get(keys[i]) == value, 'Изменено ранее записанное значение'
            assert db.pexpiretime(keys[i]) == end, 'Изменён срок существующего ключа'
        before = now()
        assert invoke(2, 9) == ("9" if quota else "SEND"), 'Неверный ответ для нового ID'
        end = deadline(keys[2], before, seconds)
        assert invoke(2, 11) == ("9" if quota else "SKIP"), 'Неверный ответ при повторе'
        assert db.get(keys[2]) == ("9" if quota else "sent"), 'Повтор изменил значение'
        assert db.pexpiretime(keys[2]) == end, 'Повтор изменил срок действия'
        numbers = [3, 6, 8, 15, 23, 40, 51, 72]
        before = now()
        answers = race([(ids[3], n) if quota else (ids[3],) for n in numbers])
        winner = db.get(keys[3])
        if quota:
            assert winner in set(map(str, numbers)) and answers == [winner]*len(numbers), (
                f'Ожидалась одна общая квота. В Redis {winner}, ответы {answers}')
        else:
            assert winner == "sent" and sorted(answers) == ["SEND"] + ["SKIP"]*7, (
                f'Ожидался один SEND и семь SKIP. Ответы {answers}')
        deadline(keys[3], before, seconds)
        assert db.pexpiretime(keys[2]) == end, 'Затронут срок другого ID'
    finally:
        db.delete(*keys)


if script == "visit":
    counter()
else:
    creation()
assert db.get("session:17") == "active", "Затронута пользовательская сессия"
'''
