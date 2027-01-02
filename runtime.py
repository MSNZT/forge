"""One disposable lab per local server. No user command runs in the host shell."""

import asyncio as a
import base64
import json
import os
import secrets
import shlex
from contextlib import suppress

import build_images
import live


class LabError(Exception):
    pass


async def docker(*args, timeout=30, strict=True, limit=3200, payload=None):
    try:
        p = await a.create_subprocess_exec(
            "docker",
            *args,
            # Terminal SIGINT must not interrupt removal during graceful shutdown.
            start_new_session=args[0] == "rm",
            stdin=a.subprocess.PIPE if payload is not None else None,
            stdout=a.subprocess.PIPE,
            stderr=a.subprocess.STDOUT,
        )
    except FileNotFoundError:
        raise LabError("Docker CLI не найден. Запусти проект через ./start.sh.")

    async def collect():
        if payload is not None:
            try:
                p.stdin.write(payload)
                await p.stdin.drain()
            except (BrokenPipeError, ConnectionResetError):
                # The CLI may have rejected the command before consuming stdin.
                pass
            finally:
                p.stdin.close()
        captured = bytearray()
        while chunk := await p.stdout.read(8192):
            if args[0] == "build":
                captured.extend(chunk)
                del captured[:-limit]
            else:
                captured.extend(chunk[: max(0, limit - len(captured))])
        await p.wait()
        return captured.decode(errors="replace").strip()

    try:
        output = await a.wait_for(collect(), timeout)
    except TimeoutError:
        raise LabError(
            "Истекло время ожидания Docker. Проверь движок или сбрось задачу."
        )
    finally:
        if p.returncode is None:
            with suppress(ProcessLookupError):
                p.kill()
            await p.wait()
    if strict and p.returncode:
        raise LabError(output or "Не удалось выполнить команду Docker.")
    return p.returncode, output


class Lab:
    def __init__(self, allow_engine):
        self.allow_engine = allow_engine
        self.stage = ""
        self.name = None
        self.uid = None
        self.parts = []
        self.lock = a.Lock()
        self.kind = False
        self.allow_kind = os.getenv("FORGE_KIND") == "1"

    async def cluster(self, op):
        p = await a.create_subprocess_exec(
            "bash",
            str(live.root / "cluster.sh"),
            op,
            self.name,
            stdout=a.subprocess.PIPE,
            stderr=a.subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            out, _ = await a.wait_for(p.communicate(), 900 if op == "start" else 180)
        finally:
            if p.returncode is None:
                with suppress(ProcessLookupError):
                    os.killpg(p.pid, 15)
                await p.wait()
        if p.returncode:
            raise LabError(
                "kind " + self.name + " · " + out.decode(errors="replace")[-1400:]
            )

    async def stop(self):
        for name in self.parts[::-1] + ([self.name] if self.name else []):
            code, out = await docker("rm", "-fv", name, strict=False)
            if code and "No such container" not in out and "No such object" not in out:
                raise LabError(f"{name}: {out}")
            if name in self.parts:
                self.parts.remove(name)
        if self.kind:
            self.uid = None
            await self.cluster("stop")
            self.kind = False
        self.name = self.uid = None

    async def companion(self, key):
        spec = live.services[key]
        name = self.name + "-" + key
        image = spec.image
        rc, _ = await docker("image", "inspect", image, strict=False)
        if rc:
            try:
                await docker("pull", image, timeout=1500)
            except LabError as e:
                raise LabError(
                    f"Не загрузился {image}. Проверь docker pull {image}. {e}"
                ) from e
        env = [v for arg in spec.env for v in ("-e", arg)]
        self.parts.append(name)
        await docker(
            "create",
            "--pull=never",
            "--name",
            name,
            "--label",
            "forge.lab=1",
            "--label",
            "forge.owner=" + self.name,
            "--network=container:" + self.name,
            "--memory=" + str(spec.memory) + "m",
            "--cpus=1",
            "--pids-limit=512",
            "--log-opt",
            "max-size=5m",
            *env,
            image,
            *spec.command,
        )
        if spec.probe == "binary":
            # Copy the image's k6 executable through a pipe. Never execute it on the host.
            await self.transfer(
                ["cp", name + ":/usr/bin/k6", "-"], ["cp", "-", self.name + ":/tmp/"]
            )
            await self.shell("test -x /tmp/k6 && /tmp/k6 version")
            await docker("rm", "-v", name)
            self.parts.remove(name)
            return
        if key == "keycloak":
            await docker(
                "cp", "-a", "-", name + ":/opt/keycloak/", payload=live.realm_archive()
            )
        if key == "signals":
            await docker("cp", str(live.root / "workshop-rules.yml"), name + ":/tmp/workshop-rules.yml")
        if spec.config:
            await docker(
                "cp", str(live.root / spec.config), name + ":/tmp/" + spec.config
            )
        await docker("start", name)
        try:
            await docker(
                "exec",
                self.name,
                "python3",
                "-c",
                (live.root / "probe.py").read_text(),
                spec.probe,
                timeout=130,
            )
        except LabError as e:
            _, logs = await docker("logs", "--tail", "10", name, strict=False)
            raise LabError(
                spec.title + " не отвечает. " + logs[-1100:] + str(e)[-280:]
            ) from e

    async def overview(self, t):
        names = [self.name, *self.parts]
        if self.kind:
            names.append(self.name + "-control-plane")
        rows = []
        for name in names:
            rc, out = await docker(
                "inspect",
                "--type",
                "container",
                "--format",
                "{{.State.Status}}|{{.Config.Image}}|{{.State.StartedAt}}",
                name,
                strict=False,
            )
            status, image, started = (
                out.split("|", 2)
                if not rc and out.count("|") == 2
                else ("missing", "", "")
            )
            rows.append(
                {"name": name, "status": status, "image": image, "started": started}
            )
        return rows

    async def shell(self, script, **opts):
        return await docker(
            "exec", "-w", "/lab", self.name, "bash", "-c", script, **opts
        )

    async def sql_example(self, query):
        from backend.spec import SCHEMA
        from backend.sql_example import PREVIEW
        payload = json.dumps(dict(schema=SCHEMA, query=query)).encode()
        _, output = await docker(
            "exec", "-i", "-w", "/tmp", self.name, "python3", "-c", PREVIEW,
            payload=payload, timeout=18, limit=128000,
        )
        try:
            return json.loads(output)
        except ValueError as exc:
            raise LabError("Не удалось прочитать результат PostgreSQL.") from exc

    async def go_example(self, source):
        # The file goes over stdin, never through shell interpolation or /lab.
        return await docker(
            "exec", "-i", "-w", "/tmp", self.name, "bash", "-ec",
            """dir=$(mktemp -d /tmp/forge-example.XXXXXXXX)
trap 'rm -rf -- "$dir"' EXIT
cd "$dir"
cat > main.go
printf 'module example.test/demo\\n\\ngo 1.24\\n' > go.mod
GOWORK=off timeout -k 2 15 go run main.go""",
            payload=source, strict=False, timeout=23, limit=8192,
        )

    async def prepare_image(self, name):
        tag = build_images.SPECS[name][0]
        self.stage = f"Проверяю образ {tag}"
        rc, _ = await docker("image", "inspect", tag, strict=False)
        if not rc:
            return
        parent = {"go": "backend", "backend": "linux"}.get(name)
        if parent:
            await self.prepare_image(parent)
        if name == "linux":
            base = os.getenv("FORGE_BASE") or "debian:bookworm-slim"
            await self.ensure_pull(base)
        self.stage = f"Собираю образ {tag}. Первая сборка может занять несколько минут."
        try:
            tar = build_images.context(name)
            await docker(*build_images.args(name), payload=tar, timeout=1800)
        except (ValueError, LabError) as err:
            raise LabError(f"Не удалось собрать {tag}. {err}") from err

    async def ensure_pull(self, image):
        rc, _ = await docker("image", "inspect", image, strict=False)
        if not rc:
            return
        self.stage = f"Загружаю {image}"
        for delay in (1, 2, 0):
            try:
                await docker("pull", image, timeout=1500)
                return
            except LabError as exc:
                if not delay:
                    raise LabError(
                        f"Не удалось загрузить {image}. Проверь соединение и настройки Docker. {exc}"
                    ) from exc
                await a.sleep(delay)

    async def start(self, t):
        engine = t["engine"]
        kind = t.get("kind", False)
        if (kind and not self.allow_kind) or (engine and not self.allow_engine):
            raise LabError("Запуск с повышенными правами не подтверждён.")
        await self.stop()
        backend = t.get("backend", False)
        go = t.get("go", False) or t.get("sdk", False)
        image = "engine" if engine else "go" if go else "backend" if backend else "linux"
        await self.prepare_image(image)
        if engine:
            await self.ensure_pull("busybox:1.36")
        self.stage = "Создаю учебный контейнер"
        self.name = "forge-" + secrets.token_hex(8)
        flags = (
            ["--privileged", "--cgroupns=private"]
            if engine
            else ["--init", "--cap-drop=ALL", "--security-opt=no-new-privileges"]
        )
        try:
            if kind:
                await docker(
                    "network",
                    "create",
                    "--internal",
                    "--label",
                    "forge.lab=1",
                    self.name + "-api",
                )
                self.kind = True
                flags += [
                    "-e",
                    "PATH=/tmp:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                    "-e",
                    "KUBECONFIG=/tmp/forge-lab.yaml",
                ]
            await docker(
                "run",
                "-d",
                "--pull=never",
                "--label",
                "forge.lab=1",
                "--name",
                self.name,
                "--network=" + self.name + "-api" if kind else "--network=none",
                "--cpus=1",
                "--pids-limit=256",
                "--memory="
                + (
                    "1536m"
                    if go
                    else "1g"
                    if engine
                    else ("768m" if backend else "384m")
                ),
                "--log-opt",
                "max-size=5m",
                *flags,
                build_images.SPECS[image][0],
            )
            if kind:
                self.stage = "Поднимаю кластер Kubernetes в kind"
                await self.cluster("start")
            for key in t.get("services", []):
                self.stage = f"Подготавливаю сервис {key}"
                await self.companion(key)
            if engine:
                await self.shell(
                    "for i in {1..100}; do docker info >/dev/null 2>&1 && exit 0; sleep .25; done; exit 1",
                    timeout=40,
                )
                await self.seed()
            self.stage = "Подготавливаю файлы и данные задания"
            await self.shell("set -e\n" + t["setup"], timeout=160 if kind or go else 60)
            self.uid = t["id"]
        except BaseException:
            with suppress(LabError):
                await self.stop()
            raise

    async def edit(self, file, text=None, *, allow_missing=False):
        # The path is determined exclusively by the server's task catalogue.
        if file not in {
            "solution.py",
            "solution.go",
            "candidate_test.go",
            "query.prom",
            "source.json",
            "board.json",
            "load.js",
            "answer.sql",
            "migration.sql",
            "test_service.py",
            "pipeline.sh",
            "routes.conf",
            "nginx.conf",
            "deploy",
            "verify",
            "preflight",
            "switch-safe",
        }:
            raise LabError("Для этого задания редактор недоступен.")
        args = ("exec", "-w", "/lab", self.name, "python3", "-c")
        if text is not None:
            data = text.encode()
            if len(data) > 48000:
                raise LabError("Файл больше 48 000 байт.")
            code = "import base64,sys,os,tempfile; f=tempfile.NamedTemporaryFile(dir='.',delete=False); f.write(base64.b64decode(sys.argv[2])); f.close(); os.replace(f.name,sys.argv[1])"
            await docker(*args, code, file, base64.b64encode(data).decode())
            return text
        code = "import base64,sys,pathlib; p=pathlib.Path(sys.argv[1]); assert p.is_file() and p.stat().st_size<=48000; print(base64.b64encode(p.read_bytes()).decode())"
        if allow_missing:
            code = "import os,sys; os.path.exists(sys.argv[1]) or sys.exit(44); " + code
        rc, out = await docker(*args, code, file, limit=65536, strict=False)
        if allow_missing and rc == 44:
            return None
        if rc:
            raise LabError(
                "Не удалось прочитать файл. Проверь имя, права и размер до 48 000 байт. "
                + out[-300:]
            )
        return base64.b64decode(out).decode("utf-8", errors="replace")

    async def seed(self):
        await self.transfer(
            ["image", "save", "busybox:1.36"],
            ["exec", "-i", self.name, "docker", "load"],
        )

    async def transfer(self, source, dest):
        src = await a.create_subprocess_exec(
            "docker", *source, stdout=a.subprocess.PIPE
        )
        dst = await a.create_subprocess_exec("docker", *dest, stdin=a.subprocess.PIPE)
        try:
            async with a.timeout(60):
                while block := await src.stdout.read(65536):
                    dst.stdin.write(block)
                    await dst.stdin.drain()
                dst.stdin.close()
                if await dst.wait() or await src.wait():
                    raise LabError("Не удалось передать данные между контейнерами.")
        finally:
            for p in (src, dst):
                if p.returncode is None:
                    with suppress(ProcessLookupError):
                        p.kill()
                    await p.wait()

    async def check(self, t):
        seconds = (
            110
            if t.get("go") or t.get("kind") or t.get("sdk") or t.get("physical_backup")
            else 30
            if t.get("services")
            else 15
        )
        rc, out = await self.shell(
            f"timeout {seconds} bash -c " + shlex.quote(t["check"]),
            strict=False,
            timeout=seconds + 7,
        )
        if rc in (124, 137):
            raise LabError(
                "Проверка превысила лимит. Останови зависшие процессы или сбрось задачу."
            )
        if (
            rc
            and (
                await docker(
                    "inspect", "-f", "{{.State.Running}}", self.name, strict=False
                )
            )[1]
            != "true"
        ):
            raise LabError("Контейнер остановлен. Нажми «Сбросить».")
        return rc == 0, out[:1400]
