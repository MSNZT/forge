"""Integration suite. Uses the same disposable containers as the UI."""

import asyncio
import os
import time

import aiohttp
from live.dashboard import Dashboard
from course import modules, tasks
from runtime import Lab, LabError


async def check_sql_examples(lab, lesson):
    before = await lab.edit("answer.sql")
    for query in lesson["sqlExamples"]:
        result = await lab.sql_example(query)
        if not result["ok"] or not result.get("columns"):
            raise ValueError(f"Пример SQL · {query[:90]} · {result['output']}")
    if lesson["id"] == "102":
        result = await lab.sql_example("SELECT 1 AS id, NULL AS id, '' AS name")
        if result.get("columns") != ["id", "id", "name"] or result.get("rows") != [["1", None, ""]]:
            raise ValueError("Пример должен сохранять порядок полей, NULL и пустую строку")
        for query in ("DELETE FROM orders", "SELECT 1; SELECT 2", "SELECT bad_column FROM orders"):
            if (await lab.sql_example(query))["ok"]:
                raise ValueError("Пример должен отклонять запрос " + query)
        result = await lab.sql_example("SELECT n FROM generate_series(1, 51) t(n)")
        if not result.get("more") or len(result["rows"]) != 50:
            raise ValueError("В просмотре показываются первые 50 строк")
    if await lab.edit("answer.sql") != before:
        raise ValueError("Пример изменил содержимое answer.sql")


async def check_viewer(container):
    """Check the same read path the Grafana tab uses, with no browser credentials."""
    viewer=Dashboard()
    try:
        await viewer.open(container,True)
        origin="http://"+viewer.host
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=35)) as remote:
            async with remote.get(viewer.url) as result:
                if result.status!=200 or "grafana" not in (await result.text()).lower():
                    raise RuntimeError("Не открылась страница Grafana")
            async with remote.get(origin+"/api/dashboards/uid/forge-live") as result:
                result.raise_for_status()
                doc=(await result.json())["dashboard"]
                assert len(doc["panels"])==12, "Проверь панели Checkout"
            async with remote.post(origin+"/api/ds/query",headers={"Origin":origin},json={
                "from":str(int(time.time()*1000)-60000),"to":str(int(time.time()*1000)),
                "queries":[{"refId":"A","datasource":{"uid":"forge-prom","type":"prometheus"},
                            "expr":'up{job="checkout"}',"instant":True,"range":False,"intervalMs":1000,
                            "maxDataPoints":100}]}) as result:
                result.raise_for_status()
                response=(await result.json())["results"]["A"]
                assert response.get("frames") and not response.get("error"),response.get("error","Нет данных Grafana")
            async with remote.post(origin+"/api/dashboards/db",headers={"Origin":origin},json={}) as result:
                assert result.status==403,"Через вкладку разрешён только просмотр"
    finally:
        await viewer.close()


# Mutations run only inside disposable labs, after
# the reference solution passed. A valid model can disagree with live state.
FILE_MUTATIONS = {
    "64-batch": ("потерян повторный статус", "solution.go",
                 "sed -i '/for _, s := range states {/a if len(a)>0 { if string(a[len(a)-1].Value)==s {continue} }' solution.go"),
    "65-dlx": ("валидатор вызывается дважды", "solution.go",
               "sed -i 's/if valid(d.Body)/valid(d.Body); if valid(d.Body)/' solution.go"),
    "66-relay": ("проигнорирована ошибка записи sent", "solution.go",
                 "sed -i '/_, e := db.ExecContext/,$s/return e$/_ = e; return nil/' solution.go"),
    "66-inbox": ("сравнение по телу вместо MessageId", "solution.go",
                 "sed -i 's/d.MessageId/string(d.Body)/g' solution.go"),
    "22-entry": ("пропущен NOT NULL у суммы платежа", "migration.sql",
                 "sed -i 's/amount int NOT NULL/amount int/' migration.sql"),
    "22-exam": ("вместо первичного ключа задана только уникальность", "migration.sql",
                "sed -i 's/PRIMARY KEY/UNIQUE/' migration.sql"),
    "98-once": ("неверный срок отметки", "notify", "sed -i 's/EX 300/EX 305/' notify"),
    "98-exam": ("квота живёт меньше двух минут", "quota", "sed -i 's/EX 120/EX 115/' quota"),
    "99-dump": ("в архиве нет остатков склада", "shop.dump",
                "pg_dump -Fc -d postgres --exclude-table-data=public.stock -f shop.dump"),
    "99-entry": ("после восстановления испорчен выданный архив", "shop.dump",
                 "printf broken > shop.dump"),
    "15-entry": ("команда api изменена только в файле",
                 "compose.yaml", """sed -i '/^  api:/,$s/3600/3601/g' compose.yaml"""),
    "82-entry": ("параметры верны, команда api неверна",
                 "compose.yaml", "sed -i 's/60/61/g' compose.yaml"),
    "82-exam": ("команда worker не соответствует профилю jobs",
                "compose.yaml", "sed -i 's/90/91/g' compose.yaml"),
    "120-entry": ("в архив попал лишний файл",
                  "audit.tar", "docker run --rm -v source:/data:ro busybox:1.36 tar -C /data -cf - orders .schema > audit.tar"),
    "120-archive": ("в копии потерян пустой каталог",
                    "backup.tar", "docker run --rm -v source:/data:ro busybox:1.36 tar -C /data -cf - orders .schema > backup.tar"),
    "120-exam": ("архив повреждён при правильном томе",
                 "restore.tar", "printf broken > restore.tar"),
}


async def check_file_mutation(lab, uid, task):
    reason, path, mutate = FILE_MUTATIONS[uid]
    await lab.shell(f"cp {path} /tmp/reference-copy")
    try:
        await lab.shell(mutate)
        await lab.shell(f"test -s {path} && ! cmp -s /tmp/reference-copy {path}")
        if path == "compose.yaml":
            await lab.shell("docker compose --profile '*' config -q")
        accepted, detail = await lab.check(task)
        if accepted:
            raise ValueError(f"Ошибочный зачёт — {reason}")
        if path == "solution.go" and "--- FAIL: TestBrokerScenario" not in detail:
            raise ValueError(f"Не удалось подтвердить причину отказа ({reason}): {detail}")
    finally:
        await lab.shell(f"mv /tmp/reference-copy {path}")
    ok, detail = await lab.check(task)
    if not ok:
        raise ValueError(f"После возврата эталона проверка не прошла — {detail}")


async def check_pg_scenarios(lab, uid, task):
    if uid == "94-exam":
        for qty, finish, expected in [(5,"commit",3),(5,"rollback",1),(6,"commit",0),(3,"rollback",3)]:
            _, output = await lab.shell(f"python3 race.py {qty} {finish}", timeout=12)
            if not output.strip().endswith(f"Итог {expected}"):
                raise ValueError(f"Гонка {qty} {finish}: {output}")
    elif uid == "136-exam":
        _, output = await lab.shell("python3 snapshots.py", timeout=10)
        if output.count("Прочитали полки") != 2 or output.count("После COMMIT") != 2:
            raise ValueError("Не все фазы опыта со снимками: "+output)
    elif uid == "111-press":
        for old,new,marker in [
            ("qty,agreed FROM legacy","qty,price FROM legacy","api_lines."),
            ("CHECK(units>0)","CHECK(units>=0)","Схема разрешила нарушение"),
            ("LEFT JOIN api_lines","JOIN api_lines","invoice_totals."),
        ]:
            if task["answer"].count(old)!=1:
                raise ValueError("Обнови пример намеренной ошибки: "+old)
            await lab.edit(task["file"], task["answer"].replace(old,new))
            ok, detail = await lab.check(task)
            if ok or marker not in detail:
                raise ValueError(f"Ожидался отказ из-за {old}: {detail}")


async def report(lab, started):
    while True:
        await asyncio.sleep(8)
        print(f"  {lab.stage} · {int(time.monotonic() - started)} с", flush=True)


async def finish_lab(lab):
    # Keep a reference while shielded, and wait for cleanup on the first Ctrl+C.
    lab.stage = "Удаление окружения"
    cleanup = asyncio.create_task(lab.stop())
    try:
        await asyncio.shield(cleanup)
    except asyncio.CancelledError:
        print("  Завершаю очистку…", flush=True)
        await cleanup
        raise


async def main(*, only_ids=None):
    lab = Lab(os.getenv("FORGE_ENGINE") == "1")
    errors = {}
    requested = {
        x.strip().zfill(2)
        for x in os.getenv("FORGE_MODULES", "").split(",")
        if x.strip()
    }
    if requested:
        available = {
            uid.partition("-")[0]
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
    selected = [
        (uid, t) for uid, t in tasks.items()
        if (only_ids is None or uid in only_ids)
        and (not smoke or uid in chosen)
        and (not requested or uid.partition("-")[0] in requested)
        and (not t["engine"] or lab.allow_engine)
        and (not t.get("kind") or lab.allow_kind)
    ]
    if only_ids is not None and {uid for uid, _ in selected} != only_ids:
        raise SystemExit("Не все выбранные задания доступны.")
    count = len(selected)
    if not count:
        raise SystemExit("Нет заданий для проверки.")
    previews = {m["id"]: m for m in modules if m.get("sqlExamples")}
    for index, (uid, t) in enumerate(selected, 1):
        started = time.monotonic()
        print(f"[{index}/{count}] {uid} · {t['title']}", flush=True)
        lab.stage = "Подготовка окружения"
        ticker = asyncio.create_task(report(lab, started))
        failure = None
        try:
            await lab.start(t)
            lesson = previews.pop(uid.partition("-")[0], None)
            if lesson:
                lab.stage = "Проверка примеров SQL из теории"
                await check_sql_examples(lab, lesson)
            if uid=="143-dashboard":
                lab.stage="Проверка просмотра Grafana"
                await check_viewer(lab.name)
            lab.stage = "Проверка начального состояния"
            if (await lab.check(t))[0]:
                raise ValueError("зачёт до решения")
            if uid in ("94-exam", "136-exam", "111-press"):
                lab.stage = "Проверка экспериментов и типичных ошибок"
                await check_pg_scenarios(lab, uid, t)
            lab.stage = "Выполнение эталонного решения"
            answer = t.get("run", t["answer"])
            if uid in ("07-bg", "07-env"):
                answer = answer.replace(" &", " </dev/null >/dev/null 2>&1 &")
            if t.get("file") and int(uid.partition("-")[0]) >= 64:
                await lab.edit(t["file"], t["answer"])
                if await lab.edit(t["file"]) != t["answer"]:
                    raise ValueError("Редактор изменил решение")
                code, out = 0, ""
            else:
                code, out = await lab.shell(answer, strict=False, timeout=120)
            await asyncio.sleep(0.2)
            lab.stage = "Проверка результата"
            ok, detail = await lab.check(t)
            if not ok:
                raise ValueError(f"ответ завершился с {code}, {out}, {detail}")
            if uid in FILE_MUTATIONS:
                lab.stage = "Проверка ошибочного решения"
                await check_file_mutation(lab, uid, t)
            if uid == "18-limit":
                # Inspect records the request even when runc cannot apply it.
                lab.stage = "Проверка лимита памяти процесса api"
                _, actual = await lab.shell(
                    "docker exec api sh -c 'if [ -f /sys/fs/cgroup/cgroup.controllers ]; "
                    "then cat /sys/fs/cgroup/memory.max; "
                    "else cat /sys/fs/cgroup/memory/memory.limit_in_bytes; fi'"
                )
                if actual.strip() != "67108864":
                    raise ValueError(f"В cgroup api ожидалось 67108864 байт, получено {actual}")
            if smoke and t.get("file"):
                ok, detail = await lab.check(t)
                if not ok:
                    raise ValueError("Повторная проверка: " + detail)
        except (LabError, ValueError, OSError, AssertionError, RuntimeError, aiohttp.ClientError, KeyError) as exc:
            failure = f"{lab.stage} · {exc}"
            if uid == "18-limit" and lab.name:
                # The nested daemon disappears when finish_lab removes its container.
                try:
                    _, info = await lab.shell(
                        "docker info --format 'Docker {{.ServerVersion}} cgroup={{.CgroupVersion}} "
                        "memory={{.MemoryLimit}} swap={{.SwapLimit}}'; "
                        "docker inspect -f 'api memory={{.HostConfig.Memory}} "
                        "swap={{.HostConfig.MemorySwap}} state={{.State.Status}} "
                        "error={{.State.Error}}' api",
                        strict=False, timeout=8,
                    )
                    failure += "\n" + info
                except LabError as diagnostic:
                    failure += f"\nДиагностика Docker недоступна · {diagnostic}"
            errors[uid] = failure
        finally:
            try:
                await finish_lab(lab)
            except (LabError, OSError) as exc:
                if failure is not None:
                    print(f"  FAIL · {failure}")
                raise SystemExit(f"Не удалось удалить окружение {lab.name or uid}. {exc}") from None
            finally:
                ticker.cancel()
                await asyncio.gather(ticker, return_exceptions=True)
        status = "OK" if failure is None else f"FAIL · {failure}"
        print(f"  {status} ({time.monotonic()-started:.1f} с)", flush=True)
    if errors:
        print("Причины сбоев перед удалением окружений")
        for uid, reason in errors.items():
            print(f"{uid} · {reason}")
    print("Пройдено", count - len(errors), "из", count, "Ошибки", list(errors))
    return int(bool(errors))


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\nПроверка остановлена по Ctrl+C. Прогон не завершён.")
        raise SystemExit(130) from None
