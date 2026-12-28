"""Integration suite. Uses the same disposable containers as the UI."""

import asyncio
import os

from course import tasks
from runtime import Lab, LabError


async def main():
    lab = Lab(os.getenv("FORGE_ENGINE") == "1")
    errors = []
    requested = {
        x.strip().zfill(2)
        for x in os.getenv("FORGE_MODULES", "").split(",")
        if x.strip()
    }
    if requested:
        available = {
            uid[:2]
            for uid, t in tasks.items()
            if (not t["engine"] or lab.allow_engine)
            and (not t.get("kind") or lab.allow_kind)
        }
        if requested - available:
            raise SystemExit(
                "Неизвестный модуль или требуется --engine или --kind: "
                + str(sorted(requested - available))
            )
    smoke = os.getenv("FORGE_SMOKE") == "1"
    if requested and smoke:
        raise SystemExit(
            "Для выборочного прогона используй FORGE_MODULES с bash dev.sh test."
        )
    chosen = {
        "64-group",
        "65-dlx",
        "66-replay",
        "66-inbox",
        "67-board",
        "68-smoke",
        "69-buffer",
        "70-watch",
        "71-child",
        "73-handler",
        "74-mail",
        "75-policy",
    }
    if lab.allow_kind:
        chosen.add("72-service")
    if lab.allow_engine:
        chosen.add("63-exit")
    if not chosen.issubset(tasks):
        raise SystemExit("Нарушена конфигурация smoke")
    count = 0
    for uid, t in tasks.items():
        if smoke and uid not in chosen:
            continue
        if requested and uid[:2] not in requested:
            continue
        if (t["engine"] and not lab.allow_engine) or (
            t.get("kind") and not lab.allow_kind
        ):
            continue
        count += 1
        print(uid, flush=True, end=" ")
        try:
            await lab.start(t)
            if (await lab.check(t))[0]:
                raise ValueError("зачёт до решения")
            answer = t.get("run", t["answer"])
            if uid in ("07-bg", "07-env"):
                answer = answer.replace(" &", " </dev/null >/dev/null 2>&1 &")
            if t.get("file") and int(uid[:2]) >= 64:
                await lab.edit(t["file"], t["answer"])
                if await lab.edit(t["file"]) != t["answer"]:
                    raise ValueError("Редактор изменил решение")
                code, out = 0, ""
            else:
                code, out = await lab.shell(answer, strict=False, timeout=120)
            await asyncio.sleep(0.2)
            ok, detail = await lab.check(t)
            if not ok:
                raise ValueError(f"ответ завершился с {code}, {out}, {detail}")
            if smoke and t.get("file"):
                ok, detail = await lab.check(t)
                if not ok:
                    raise ValueError("Повторная проверка: " + detail)
            print("OK")
        except (LabError, ValueError, OSError) as e:
            errors.append(uid)
            print("FAIL", e)
        finally:
            await lab.stop()
    print("Пройдено", count - len(errors), "из", count, "Ошибки", errors)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
