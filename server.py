import asyncio as a
import fcntl
import hashlib
import json
import os
import re
import secrets
import signal
import sqlite3
import shutil
import struct
import termios
import time
import tty
from contextlib import suppress
from pathlib import Path

from aiohttp import WSMsgType, web

from course import modules, tasks
from backend.sql_example import LESSONS as SQL_LESSONS
from live.dashboard import Dashboard
from roadmap import stages
from runtime import Lab, LabError, docker
from school import school

ROOT = Path(__file__).parent.resolve()
HOST = "127.0.0.1:7840"
TOKEN = secrets.token_urlsafe(32)
viewer = Dashboard()
lab = Lab(False)
lab.allow_kind = False
db = sqlite3.connect(ROOT / "progress.sqlite")
db.execute(
    "CREATE TABLE IF NOT EXISTS progress(id TEXT PRIMARY KEY, attempts INTEGER DEFAULT 0, done INTEGER DEFAULT 0)"
)
last = time.monotonic()
clients = set()


PAGE = r"/(?:tracks/[a-z0-9-]+|careers(?:/[a-z0-9-]+)?|learn/[A-Za-z0-9_-]+/(?:task|theory|notes|recap))/?"

@web.middleware
async def guard(req, handler):
    # Keep one origin for browser storage, the terminal and command requests.
    page_request = req.method in {"GET","HEAD"} and (
        req.path == "/" or re.fullmatch(PAGE, req.path)
    )
    if (
        page_request
        and req.host == "localhost:7840"
    ):
        raise web.HTTPFound("http://" + HOST + req.path_qs)
    if req.host != HOST or (
        req.headers.get("Sec-Fetch-Site") == "cross-site"
        and not page_request
    ):
        raise web.HTTPForbidden()
    if req.method == "POST" or req.path == "/term":
        auth = (
            req.headers.get("X-Forge") if req.method == "POST" else req.query.get("key")
        )
        if req.headers.get("Origin") != "http://" + HOST or auth != TOKEN:
            raise web.HTTPForbidden()
    try:
        response = await handler(req)
    except (LabError, TimeoutError, OSError) as exc:
        response = web.json_response(
            {"error": str(exc) or "Превышено время ожидания"}, status=503
        )
    atlas = req.path == "/static/atlas.html"
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Frame-Options": "SAMEORIGIN" if atlas else "DENY",
            "Content-Security-Policy": "default-src 'self'; font-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://"
            + HOST
            + ("; frame-ancestors 'self'" if atlas else "; frame-ancestors 'none'")
            + "; base-uri 'none'",
        }
    )
    return response


async def index(req):
    return web.FileResponse(ROOT / "static/index.html")


async def data(req):
    return web.json_response(
        {
            "reading": os.getenv("FORGE_READ") == "1",
            "modules": modules,
            "school": school(modules),
            "stages": stages,
            "token": TOKEN,
            "engine": True,
            "kind": True,
            "current": lab.uid,
            "run": lab.name if lab.uid else None,
            "progress": {k: [n, b] for k, n, b in db.execute("SELECT * FROM progress") if k in tasks},
        }
    )


async def disconnect():
    await viewer.close()
    await a.gather(*(ws.close() for ws in tuple(clients)), return_exceptions=True)


def revision(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def preparation(req):
    return web.json_response({"stage": lab.stage})


async def check_host(t):
    if not shutil.which("docker"):
        raise LabError(
            "Docker CLI не найден. Установи Docker для практики. Уроки и задания уже доступны."
        )
    if t.get("kind") and not shutil.which("kind"):
        raise LabError(
            "Для этого задания нужен kind. На Mac установи его командой brew install kind и повтори запуск лаборатории."
        )
    ctx = os.getenv("DOCKER_CONTEXT")
    if not ctx and not os.getenv("DOCKER_HOST"):
        _, ctx = await docker("context", "show", timeout=10)
    target = ctx or "DOCKER_HOST"
    try:
        _, info = await docker("info", "--format", "{{.OSType}}|{{.ID}}", timeout=15)
    except LabError as e:
        hint = (
            "Запусти Colima командой colima start"
            if shutil.which("colima")
            else "Запусти Docker Desktop или Docker Engine"
        )
        if target.startswith("colima-"):
            hint = "Запусти профиль Colima " + target[7:]
        raise LabError(
            f"Docker недоступен ({target}). {hint} и повтори попытку здесь. Перезапуск сайта не нужен. {e}"
        ) from e
    os_type, _, identifier = info.partition("|")
    if os_type != "linux":
        raise LabError("Для лаборатории нужен Docker в режиме Linux.")
    # Keep terminal, helper containers and cleanup on the same daemon.
    if ctx:
        os.environ["DOCKER_CONTEXT"] = ctx
    if t["engine"] or t.get("kind"):
        kind = "кластер Kubernetes (kind)" if t.get("kind") else "вложенный Docker"
        approval = revision(
            "|".join((TOKEN, t["id"], target, identifier, lab.name or ""))
        )
        return {
            "approval": approval,
            "message": f"Задание запустит {kind} с повышенными правами в контексте {target}. Используй отдельную учебную виртуальную машину. Подтверждаешь запуск в этом окружении?",
        }
    return None


async def action(req):
    if os.getenv("FORGE_READ") == "1":
        raise LabError("Для терминала запусти bash start.sh.")
    global last
    uid = req.match_info["uid"]
    op = req.match_info["op"]
    if uid not in tasks:
        raise web.HTTPNotFound()
    t = tasks[uid]
    async with lab.lock:
        supplied = req.headers.get("X-Run", "")
        # A stale tab must never replace a different or a newly reset laboratory.
        if lab.uid is not None and (uid != lab.uid or supplied != lab.name):
            return web.json_response(
                {
                    "error": "Лаборатория уже изменилась в другой вкладке. Обнови страницу."
                },
                status=409,
            )
        if lab.uid is None and op not in ("start", "stop"):
            return web.json_response(
                {"error": "Срок лаборатории истёк. Запусти её снова.", "expired": True},
                status=409,
            )
        last = time.monotonic()
        if op == "example":
            source = await req.read()
            if not source or len(source) > 48000:
                raise LabError("Пример должен занимать от 1 до 48 000 байт.")
            if uid.partition("-")[0] in SQL_LESSONS and t.get("file") == "answer.sql":
                try:
                    query = source.decode("utf-8")
                except UnicodeDecodeError:
                    raise LabError("Сохрани запрос в кодировке UTF-8.") from None
                return web.json_response(await lab.sql_example(query))
            if not t.get("go") or t["engine"] or t.get("kind"):
                raise LabError("В этой лаборатории запуск примеров недоступен.")
            code, output = await lab.go_example(source)
            if code == 124:
                output = "Пример не завершился за 15 секунд. Проверь циклы и ожидание данных.\n" + output
            return web.json_response({"ok": code == 0, "output": output})
        if op in ("check", "submit", "save", "load", "overview"):
            if op == "overview":
                return web.json_response({"containers": await lab.overview(t)})
            if op == "load":
                text = await lab.edit(t.get("file"))
                return web.json_response({"text": text, "revision": revision(text)})
            # A terminal check has no editor body. An empty editor file is still
            # a write. Keep revision check, save and grading under one lab lock.
            editor_check = op == "submit"
            if op == "save" or editor_check:
                text = await req.text()
                current = await lab.edit(t.get("file"), allow_missing=True)
                if current is not None and current != text and req.headers.get("X-Revision") != revision(current):
                    return web.json_response(
                        {"error": "Файл в контейнере изменился.", "conflict": True,
                         "revision": revision(current)}, status=409,
                    )
                if current != text:
                    await lab.edit(t.get("file"), text)
                if op == "save":
                    return web.json_response({"revision": revision(text)})
            ok, out = await lab.check(t)
            with db:
                db.execute(
                    "INSERT INTO progress VALUES(?,1,?) ON CONFLICT(id) DO UPDATE SET attempts=attempts+1,done=max(done,excluded.done)",
                    (uid, int(ok)),
                )
            result = {"ok": ok, "detail": "" if ok else out}
            result["progress"] = db.execute(
                "SELECT attempts,done FROM progress WHERE id=?", (uid,)
            ).fetchone()
            if editor_check:
                result["revision"] = revision(text)
            if ok and uid == "60-reserve":
                with suppress(LabError, OSError):
                    result["solution"] = await lab.edit(t["file"])
            return web.json_response(result)
        initial = None
        if op == "stop":
            await disconnect()
            await lab.stop()
        elif op == "reset" or uid != lab.uid:
            lab.stage = "Проверяю Docker и выбранное окружение"
            try:
                permission = await check_host(t)
                if (
                    permission
                    and req.headers.get("X-Approval") != permission["approval"]
                ):
                    return web.json_response(permission, status=428)
                await disconnect()
                lab.allow_engine = bool(t["engine"])
                lab.allow_kind = bool(t.get("kind"))
                await lab.start(t)
                if "grafana" in t.get("services", []):
                    try:
                        await viewer.open(lab.name, "signals" in t["services"])
                    except BaseException:
                        await lab.stop()
                        raise
            finally:
                lab.allow_engine = lab.allow_kind = False
                lab.stage = ""
            if t.get("file"):
                with suppress(LabError, OSError):
                    initial = await lab.edit(t["file"])
        last = time.monotonic()
        return web.json_response(
            {
                "run": lab.name,
                "dashboard": viewer.url,
                "revision": revision(initial) if initial is not None else "",
            }
        )


def resize(fd, cols, rows):
    fcntl.ioctl(
        fd,
        termios.TIOCSWINSZ,
        struct.pack("HHHH", max(2, min(200, rows)), max(10, min(500, cols)), 0, 0),
    )


async def terminal(req):
    if not lab.uid or not lab.name or req.query.get("run") != lab.name:
        raise web.HTTPConflict()
    name = lab.name
    ws = web.WebSocketResponse(max_msg_size=65536, heartbeat=25)
    await ws.prepare(req)
    if name != lab.name or not lab.uid:
        await ws.close()
        return ws
    clients.add(ws)
    master, slave = os.openpty()
    tty.setraw(slave)
    resize(slave, 90, 25)
    loop = a.get_running_loop()
    p = None

    async def output():
        while True:
            ready = loop.create_future()
            loop.add_reader(
                master,
                lambda ready=ready: None if ready.done() else ready.set_result(True),
            )
            try:
                await ready
            finally:
                loop.remove_reader(master)
            try:
                b = os.read(master, 16384)
            except BlockingIOError:
                continue
            except OSError:
                break
            if not b:
                break
            await ws.send_bytes(b)

    async def input_stream():
        global last
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                break
            data = json.loads(msg.data)
            last = time.monotonic()
            if "cols" in data:
                resize(master, int(data["cols"]), int(data["rows"]))
                with suppress(ProcessLookupError):
                    p.send_signal(signal.SIGWINCH)
            elif "input" in data:
                buf = data["input"].encode(errors="replace")
                while buf:
                    try:
                        buf = buf[os.write(master, buf) :]
                    except BlockingIOError:
                        await a.sleep(0.01)

    try:
        p = await a.create_subprocess_exec(
            "docker",
            "exec",
            "-it",
            "-w",
            "/lab",
            "-e",
            r"PS1=\[\e[1;36m\]\u\[\e[0m\] \w \$ ",
            name,
            "bash",
            "--noprofile",
            "--norc",
            "-i",
            stdin=slave,
            stdout=slave,
            stderr=slave,
            start_new_session=True,
        )
        os.close(slave)
        slave = None
        os.set_blocking(master, False)
        jobs = [a.create_task(output()), a.create_task(input_stream())]
        try:
            await a.wait(jobs, return_when=a.FIRST_COMPLETED)
        finally:
            for job in jobs:
                job.cancel()
            await a.gather(*jobs, return_exceptions=True)
    finally:
        clients.discard(ws)
        if slave is not None:
            os.close(slave)
        os.close(master)
        if p and p.returncode is None:
            with suppress(ProcessLookupError):
                p.kill()
            await p.wait()
        await ws.close()
    return ws


async def watchdog():
    while True:
        await a.sleep(30)
        async with lab.lock:
            if lab.name and time.monotonic() - last > 3600:
                await disconnect()
                with suppress(LabError):
                    await lab.stop()


async def startup(app):
    app["watch"] = a.create_task(watchdog())


async def shutdown(app):
    app["watch"].cancel()
    await a.gather(app["watch"], return_exceptions=True)
    await disconnect()
    async with lab.lock:
        try:
            await lab.stop()
        except LabError as e:
            print("Проверь оставшийся контейнер", lab.name, e)
    db.close()


app = web.Application(middlewares=[guard], client_max_size=65536)
app.add_routes(
    [
        web.get("/", index),
        web.get("/{front:" + PAGE[1:] + "}", index),
        web.get("/data", data),
        web.get("/preparation", preparation),
        web.get("/term", terminal),
        web.post("/{op:start|reset|check|submit|stop|save|load|overview|example}/{uid}", action),
        web.static("/static", ROOT / "static"),
    ]
)
app.on_startup.append(startup)
app.on_shutdown.append(shutdown)
if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=7840, access_log=None)
