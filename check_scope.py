"""Plan Docker checks from actual lab inputs. No historical Git code is executed."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import build_images

STATE = Path(".forge-check.json")
DEFAULT = set("01,02,03,04,05,06,07,08,09,10,11,17,31,32,34,35,36,37,38,39,42,43,44,45,46,47,48,49,50,51,73,76,77,78,79,80,81,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,121,122,123,124,125,126,127,128,129,130,131,132,133,134,135,136,137,138,139,140,141,142,143,144,145,146,147,148,149,150,151,152,153,155,156".split(","))
IMAGES = ("linux", "backend", "go")  # Each successive image extends the previous one.
FIELDS = ("setup", "file", "starter", "answer", "run", "check", "backend", "go",
          "sdk", "physical_backup", "services", "engine", "kind")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def files(paths):
    return digest({str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})


def image(task):
    if task.get("go") or task.get("sdk"):
        return "go"
    return "backend" if task.get("backend") else "linux"


def snapshot(tasks):
    common = files(map(Path, ("runtime.py", "verify.py", "requirements.txt")))
    live = files(p for p in Path("live").rglob("*") if p.is_file()
                 and "__pycache__" not in p.parts and not p.name.startswith("."))
    parent = digest([os.getenv("FORGE_BASE") or "debian:bookworm-slim",
                     files([Path("build_images.py")])])
    images = {}
    for name in IMAGES:
        parent = digest([parent, build_images.SPECS[name][0],
                         hashlib.sha256(build_images.context(name)).hexdigest()])
        images[name] = parent
    stamps = {}
    for uid, task in tasks.items():
        inputs = {k: task.get(k) for k in FIELDS}
        stamps[uid] = digest([common, images[image(task)], inputs,
                              live if task.get("services") else None])
    return {"images": images, "tasks": stamps}


def select(scope, tasks, groups, current, previous):
    if scope == "changed":
        if previous is None:
            raise SystemExit("Нет точки сравнения. Сначала выполни bash dev.sh check linux "
                             "или bash dev.sh check для обычной выборки.")
        return {uid for uid, stamp in current["tasks"].items()
                if previous["tasks"].get(uid) != stamp}
    if scope is None:
        lessons = DEFAULT
    elif scope in groups:
        lessons = groups[scope]
    elif scope.isdecimal():
        lessons = {scope.zfill(2)}
    elif scope in tasks:
        return {scope}
    else:
        raise SystemExit("Укажи changed, ID задания, номер урока или направление: "
                         + ", ".join(groups))
    chosen = {uid for uid in tasks if uid.partition("-")[0] in lessons}
    if not chosen:
        raise SystemExit("Нет доступных заданий. Для вложенного Docker и kind нужен отдельный прогон.")
    return chosen


def read_state():
    if not STATE.exists():
        return None
    try:
        state = json.loads(STATE.read_text())
        if all(isinstance(state.get(k), dict) for k in ("images", "tasks")):
            return state
    except (ValueError, AttributeError):
        pass
    raise SystemExit("Повреждён .forge-check.json. Удали его и повтори исходную проверку.")


def remember(previous, current, chosen, built=()):
    # The first snapshot is a reference for changes, never proof that every task passed.
    if previous is None:
        return current
    stamps = {uid: value for uid, value in previous["tasks"].items()
              if uid in current["tasks"]}
    stamps.update({uid: current["tasks"][uid] for uid in chosen})
    images = dict(previous["images"])
    images.update({name: current["images"][name] for name in built})
    return {"images": images, "tasks": stamps}


def save(state):
    with tempfile.NamedTemporaryFile("w", dir=STATE.parent, delete=False) as f:
        json.dump(state, f, sort_keys=True)
    os.replace(f.name, STATE)


def selection(scopes, tasks, groups, current, previous):
    if "changed" in scopes and len(scopes) != 1:
        raise SystemExit("Используй changed отдельно от явной выборки.")
    chosen = set()
    for scope in scopes or [None]:
        chosen.update(select(scope, tasks, groups, current, previous))
    return chosen


def ui_pages(scopes, lessons, groups):
    # Rendering a lesson never starts its privileged infrastructure.
    if not scopes or "changed" in scopes:
        return []
    pages = set(lessons)
    for scope in scopes:
        pages.update(groups.get(scope, ()))
    return sorted(pages, key=int)


def run(scopes):
    from course import modules, tasks
    from school import school
    import verify

    groups = {t["key"]: set(t["ids"]) for t in school(modules)["tracks"]}
    ordinary = {uid: t for uid, t in tasks.items() if not t["engine"] and not t.get("kind")}
    previous = read_state()
    current = snapshot(ordinary)
    chosen = selection(scopes, ordinary, groups, current, previous)
    if not scopes:
        missing = DEFAULT - {uid.partition("-")[0] for uid in chosen}
        if missing:
            raise SystemExit("Недоступны уроки стандартной проверки: " + str(sorted(missing)))
    for scope in set(scopes).intersection(groups):
        excluded = {uid.partition("-")[0] for uid in tasks.keys() - ordinary.keys()
                    if uid.partition("-")[0] in groups[scope]}
        if excluded:
            print("Отдельно проверяются привилегированные уроки:", ", ".join(sorted(excluded)))
    print("Docker · выбрано заданий:", len(chosen), flush=True)
    lessons = sorted({uid.partition("-")[0] for uid in chosen}, key=int)
    if chosen:
        print("Уроки:", ", ".join(lessons), flush=True)
    print("[1/3] Каталог и сервер", flush=True)
    subprocess.run(["bash", "dev.sh", "audit"], check=True)
    print("[2/3] Интерфейс в Chrome", flush=True)
    # Text and UI changes do not affect task hashes. In automatic mode check every page.
    pages = ui_pages(scopes, lessons, groups)
    subprocess.run([sys.executable, "check_ui.py", *pages], check=True)
    built = set()
    if chosen:
        print("[3/3] Задания в Docker", flush=True)
        subprocess.run(["docker", "info", "--format", "{{.OSType}}"], check=True)
        required = {image(ordinary[uid]) for uid in chosen}
        for name in IMAGES:
            if name not in required:
                continue
            if previous and previous["images"].get(name) != current["images"][name]:
                # Lab.prepare_image otherwise reuses the same tag after a recipe edit.
                for parent in IMAGES[:IMAGES.index(name)+1]:
                    if parent not in built:
                        subprocess.run([sys.executable, "build_images.py", parent], check=True)
                        built.add(parent)
        if asyncio.run(verify.main(only_ids=chosen)):
            return 1
    else:
        print("[3/3] Условия запуска заданий не изменились. Docker пропущен.")
    save(remember(previous, current, chosen, built))
    if previous is None:
        print("Сохранена точка сравнения для bash dev.sh check changed. "
              "Проверены только выбранные задания.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run(sys.argv[1:]))
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from None
    except KeyboardInterrupt:
        raise SystemExit(130) from None
