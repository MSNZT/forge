"""Definitions shared by the backend labs. Only the container executes shell text."""

import hashlib
import textwrap

modules = []
tasks = {}
PG = """initdb -D /tmp/forgepg -U student -A trust --encoding=UTF8 --locale=C >/dev/null
pg_ctl -D /tmp/forgepg -l /tmp/pg.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=16MB" -w start"""
REDIS = """redis-server --bind 127.0.0.1 --port 6379 --save '' --appendonly no --daemonize yes --logfile /tmp/redis.log --pidfile /tmp/redis.pid
for i in {1..30}; do redis-cli ping 2>/dev/null | grep -q PONG && break; sleep .1; done
redis-cli ping | grep -q PONG"""
SCHEMA = """CREATE TABLE clients(id int PRIMARY KEY, name text NOT NULL);
CREATE TABLE orders(id int PRIMARY KEY, client_id int NOT NULL REFERENCES clients, amount int NOT NULL CHECK(amount>0), status text NOT NULL, day date NOT NULL);
INSERT INTO clients VALUES(1,'Ada'),(2,'Lin'),(3,'Max'),(4,'Eva');
INSERT INTO orders VALUES(1,1,100,'paid','2026-01-01'),(2,2,200,'new','2026-01-02'),(3,1,300,'paid','2026-01-03'),(4,3,200,'paid','2026-01-03'),(5,3,200,'cancelled','2026-01-03'),(6,1,100,'paid','2026-01-03');
CREATE TABLE stock(id int PRIMARY KEY, qty int NOT NULL CHECK(qty>=0));
INSERT INTO stock VALUES(1,5),(2,0);
CREATE TABLE events(id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, order_id int UNIQUE REFERENCES orders, sent boolean DEFAULT false);
CREATE TABLE requests(key text PRIMARY KEY, amount int NOT NULL CHECK(amount>0));"""


def write(path, content):
    return "cat > " + path + " <<'FORGE_EOF'\n" + content.strip("\n") + "\nFORGE_EOF"


def module(
    num,
    section,
    title,
    summary,
    theory,
    example,
    question,
    answer,
    env="python",
    setup=":",
):
    program, explanation = example
    modules.append(
        {
            "id": str(num),
            "section": section,
            "title": title,
            "summary": summary,
            "theory": theory.strip(),
            "example": {
                "name": "Пример с разбором",
                "code": program,
                "why": explanation,
                "question": question,
                "answer": answer,
            },
            "engine": env == "docker",
            "backend": env not in ("docker", "linux"),
            "env": env,
            "items": [],
            "init": setup,
        }
    )


def publish(module, item, slug):
    """Reserve entry and exam for standalone problems outside normal progress."""
    if slug in ("entry", "exam"):
        public = {key: item[key] for key in ("id", "title", "goal", "file", "starter", "backend", "engine") if key in item}
        item["assessmentOnly"] = public["assessmentOnly"] = slug
        module.setdefault("assessments", []).append(public)
    else:
        module["items"].append(item)


def task(slug, title, goal, note, hint, answer, check, setup="", file="", starter="", *, lesson=None):
    m = modules[-1] if lesson is None else lesson
    uid = m["id"] + "-" + slug
    assert uid not in tasks and all([goal, note, hint, answer, check])
    t = {
        "id": uid,
        "title": title,
        "goal": goal,
        "note": note,
        "hint": hint,
        "answer": answer.strip("\n"),
        "engine": m["engine"],
        "backend": m["backend"],
        "file": file,
        "starter": starter,
    }
    publish(m, t, slug)
    boot = []
    if m["env"] in ("pg", "both"):
        boot += [
            PG,
            write("schema.sql", SCHEMA),
            "psql -X -v ON_ERROR_STOP=1 -f schema.sql >/dev/null",
        ]
    if m["env"] in ("redis", "both"):
        boot.append(REDIS)
    boot += [m["init"], setup]
    if file:
        boot.append(write(file, starter))
    tasks[uid] = {
        **t,
        "setup": "\n".join(boot),
        "check": check,
        "run": write(file, answer) if file else answer,
    }


def py(slug, title, goal, note, hint, starter, answer, tests, setup="", before=""):
    check = (
        "python3 - <<'PY_CHECK'\n"
        + before
        + "\nfrom solution import *\n"
        + tests.strip()
        + "\nPY_CHECK"
    )
    task(slug, title, goal, note, hint, answer, check, setup, "solution.py", starter)


def fn(slug, title, goal, note, hint, sig, body, tests, imports="", **kwargs):
    top = (
        (imports + "\n\n" if imports else "")
        + ("async def " + sig[6:] if sig.startswith("async ") else "def " + sig)
        + ":\n"
    )
    py(
        slug,
        title,
        goal,
        note,
        hint,
        top + "    raise NotImplementedError\n",
        top + textwrap.indent(body.strip("\n"), "    "),
        tests,
        **kwargs,
    )


def sql(slug, title, goal, note, hint, query, *, snapshots=()):
    lesson = modules[-1]["id"]
    variants = 5 if lesson in ("21", "91", "92", "102", "103") else 2
    # Equal totals on distinct customers, plus a row on the cursor date.
    extra = ",(26,6,700,'paid','2026-01-04'),(27,4,50,'new','2026-01-02')" if lesson == "21" else ""
    # Keep generated checks byte-for-byte unchanged for lessons without extra datasets.
    load_snapshot = ""
    if snapshots:
        load_snapshot = f"""
        if variant >= {variants}:
            c.execute({snapshots!r}[variant - {variants}])"""
    tests = f"""import psycopg
from pathlib import Path
with psycopg.connect() as c:
    for variant in range({variants + len(snapshots)}):{load_snapshot}
        if variant == 2:
            c.execute("INSERT INTO orders VALUES (20,1,300,'paid','2026-01-02'),(21,1,300,'paid','2026-01-02'),(22,4,50,'paid','2026-01-06'),(23,3,45,'new','2026-01-05')")
        if variant == 2 and {lesson in ("21", "102", "103")}:
            c.execute("INSERT INTO clients VALUES(5,'Ada'),(6,'Max')")
            c.execute("INSERT INTO orders VALUES(24,5,700,'paid','2026-01-04'),(25,6,400,'cancelled','2026-01-02'){extra}")
        if variant == 3:
            c.execute("DELETE FROM orders WHERE status='paid'")
        if variant == 4:
            c.execute("DELETE FROM orders")
            c.execute("DELETE FROM clients")
        if variant == 1:
            c.execute("INSERT INTO orders VALUES (12,2,50,'paid','2026-01-02'),(15,1,700,'paid','2026-01-04'),(16,3,70,'new','2026-01-06')")
        expected=c.execute({query!r}).fetchall()
        actual=c.execute(Path('answer.sql').read_text()).fetchall()
        assert actual==expected, f'Выборка {{variant+1}}. Ожидалось {{expected[:6]}}, получено {{actual[:6]}}'
    c.rollback()"""
    task(
        slug,
        title,
        goal,
        note,
        hint,
        query,
        "python3 - <<'SQL_CHECK'\n" + tests + "\nSQL_CHECK",
        file="answer.sql",
        starter="-- Напиши один запрос SELECT\n",
    )


def api(slug, title, goal, note, hint, code, tests, base=None, **kwargs):
    start = (
        base
        or """from fastapi import FastAPI, HTTPException, Response, Query, Header
from pydantic import BaseModel, Field

app = FastAPI()
orders = {1: {"id": 1, "amount": 500}, 2: {"id": 2, "amount": 300}}
"""
    )
    py(
        slug,
        title,
        goal,
        note,
        hint,
        start + "\n# Добавь обработчик\n",
        start + "\n" + code,
        "from fastapi.testclient import TestClient\nclient = TestClient(app)\n" + tests,
        **kwargs,
    )


def chapter(number, title, summary, start, prediction, worked, sections, recall, case, *, subject, env, setup=":"):
    module(number, subject, title, summary,
           "\n\n".join(text for _, text in sections), worked, *recall, env=env, setup=setup)
    title, story, example, walk = start
    prompt, answer, alternative, why = prediction
    position = hashlib.sha256(prompt.encode()).digest()[0] % 2
    modules[-1].update(
        intro=dict(title=title, story=story, example=example, walk=walk,
                   prompt=prompt, options=[alternative, answer] if position else [answer, alternative],
                   correct=position, why=why),
        caseStudy=dict(title=case[0], prompt=case[1], explanation=case[2]),
        readingSections=sections, extra_schema="",
    )


