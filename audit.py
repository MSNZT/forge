"""Static catalogue and lifecycle tests. No Docker daemon or shell exercises needed."""

import unittest
from unittest.mock import patch, AsyncMock
import subprocess
from course import tasks, modules
from runtime import Lab, LabError


class Catalogue(unittest.IsolatedAsyncioTestCase):
    def test_introductions(self):
        intros = [m["intro"] for m in modules]
        self.assertEqual(len(intros), len(set(x["prompt"] for x in intros)))
        self.assertEqual({x["correct"] for x in intros}, {0, 1})
        for x in intros:
            self.assertTrue(
                all(
                    x[k].strip()
                    for k in ("title", "story", "example", "walk", "prompt", "why")
                )
            )
            self.assertEqual(len(set(x["options"])), 2)
            self.assertTrue(all(a.strip() for a in x["options"]))
        self.assertEqual([m["id"] for m in modules[:5]], ["76", "77", "78", "79", "88"])

    def test_topic_openings(self):
        for m in modules:
            self.assertTrue(m.get("opening"), m["id"])
            for i, (heading, *body) in enumerate(m["opening"]):
                self.assertTrue(not i or heading.strip(), m["id"])
                self.assertTrue(body and all(line.strip() for line in body), m["id"])

    def test_lab_feedback(self):
        from track.properties import CASES
        from scaffolds import examples
        for uid in CASES:
            self.assertIn("func TestAdditionalInputs(", tasks[uid]["check"])
            self.assertIn("FORGE_SEED", tasks[uid]["check"])
        self.assertIn("TestPrefixes", tasks["45-balance"]["check"])
        ordinary = {t["id"]: t for lesson in modules for t in lesson["items"]}
        for uid, text in examples.items():
            self.assertEqual(ordinary[uid]["hintExample"], text)
        for lesson in modules:
            for exam in lesson.get("assessments", []):
                self.assertNotIn("hintExample", exam)

    def test_section_order(self):
        from school import school
        by_id = {m["id"]: m for m in modules}
        for track in school(modules)["tracks"]:
            reviewed = {"go", "reliability", "linux", "git", "containers", "model", "data", "algo", "systems", "analytics", "web", "design", "events", "ops"}
            if track["key"] not in reviewed:
                continue
            for key in track["ids"]:
                lesson = by_id[key]
                with self.subTest(lesson=key):
                    if track["key"] in {"linux", "data", "model", "analytics", "containers", "algo", "web", "reliability", "design", "events", "ops", "git"}:
                        for item in lesson["items"]:
                            goal, marker, sample = item["goal"].partition("\nПример\n")
                            self.assertTrue(goal and marker and sample.strip(), item["id"])
                    if "algorithmSections" in lesson:
                        parts = lesson["algorithmSections"]
                        self.assertTrue(all(title and body for title, body in parts))
                    elif "chapters" in lesson:
                        parts = lesson["chapters"]
                        self.assertTrue(all(c["title"] and c["blocks"] for c in parts))
                    elif "readingSections" in lesson:
                        parts = lesson["readingSections"]
                        self.assertTrue(all(title and body for title, body, *_ in parts))
                    else:
                        parts = lesson["theory"].split("\n\n")
                        self.assertEqual(
                            len(lesson["headings"]), len(parts),
                            f"Урок {key}: в sections.txt заголовков {len(lesson['headings'])}, "
                            f"в теории разделов {len(parts)}. Сверь также позиции {key}@N в guides.tsv.",
                        )
                        self.assertTrue(all(x.strip() for x in lesson["headings"]))
                    if track["key"] == "algo" and lesson["id"] != "155":
                        self.assertIn(lesson["traceAfter"], range(1,len(parts)+1))
                        self.assertIn(lesson["exampleAfter"], range(1,len(parts)+1))
                    for *_, position in lesson.get("guide", []):
                        self.assertIn(position, range(len(parts) + 1))

    def test_independent_tracks(self):
        from school import school
        spec = school(modules)
        ids = [i for track in spec["tracks"] for i in track["ids"]]
        self.assertCountEqual(ids, [m["id"] for m in modules])
        self.assertEqual(len(set(t["key"] for t in spec["tracks"])), len(spec["tracks"]))
        self.assertTrue(all(track["ids"] for track in spec["tracks"]))
        self.assertTrue(set(spec["coaching"]) <= set(ids))
        self.assertTrue(all(all(c.values()) for c in spec["coaching"].values()))
        self.assertCountEqual([t["id"] for m in modules for t in m["items"] + m.get("assessments", [])], list(tasks))

    def test_assessment_coverage(self):
        for lesson in modules:
            with self.subTest(lesson=lesson["id"]):
                variants = lesson.get("assessments", [])
                self.assertCountEqual([v["assessmentOnly"] for v in variants], ["entry", "exam"])
                practice = {item["id"] for item in lesson["items"]}
                for item in variants:
                    self.assertNotIn(item["id"], practice)
                    self.assertEqual(tasks[item["id"]]["assessmentOnly"], item["assessmentOnly"])
                    self.assertFalse({"check", "answer", "run", "setup", "test", "hint", "note"} & item.keys())

    def test_independent_go_exam(self):
        for lesson in modules:
            if int(lesson["id"]) not in (76,77,78,79,34,83,84,35,36,37,38,52,60,66,97):
                continue
            variants = lesson["assessments"]
            self.assertEqual({v["assessmentOnly"] for v in variants}, {"entry","exam"})
            goals = {t["goal"] for t in lesson["items"]}
            for v in variants:
                self.assertFalse({"test","check","note","hint","answer","run"} & set(v))
                self.assertNotIn(v["goal"], goals)
                goals.add(v["goal"])
                self.assertIn("go test", tasks[v["id"]]["check"])
                if lesson["id"] in ("36","37"):
                    self.assertIn("-race", tasks[v["id"]]["check"])

    def test_terminal_assessment_banks(self):
        from school import school
        ids = set(next(t for t in school(modules)["tracks"] if t["key"]=="linux")["ids"])
        ids.update({"09","80","112","113","114","146"})
        design_ids = {"89","90","105","106","107","108","109","110","111"}
        ids.update(design_ids)
        ids.update({"11","98","99","100","101","102","103"})
        ids.update({"10","81","117","73","32","118"})
        self.assertTrue(ids <= {m["id"] for m in modules})
        for lesson in modules:
            if lesson["id"] not in ids:
                continue
            with self.subTest(id=lesson["id"]):
                variants = lesson["assessments"]
                self.assertCountEqual([v["assessmentOnly"] for v in variants], ["entry", "exam"])
                goals = {t["goal"] for t in lesson["items"]}
                for v in variants:
                    self.assertFalse({"check", "answer", "hint", "note", "setup"} & v.keys())
                    self.assertNotIn(v["goal"], goals)
                    goals.add(v["goal"])
                    task = tasks[v["id"]]
                    self.assertFalse(task["engine"])
                    self.assertEqual(task["assessmentOnly"], v["assessmentOnly"])
                    if lesson["id"] in design_ids:
                        self.assertEqual(v["file"], "migration.sql")
                        self.assertIn("CREATE TABLE intake", v["inputSchema"])
                        self.assertIn(v["inputSchema"], task["setup"])
                        body = task["check"].split("\n",1)[1].rsplit("\nCHECK",1)[0]
                        compile(body, v["id"], "exec")
                    if lesson["id"] == "73":
                        self.assertTrue(task["sdk"])
                        self.assertIn("go test", task["check"])

    def test_checkout_commands(self):
        from live.capstone import lab
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as folder, patch.multiple(
            lab, FAIL=Path(folder)/"fail", PAUSE=Path(folder)/"pause"
        ), patch.object(lab, "wait") as wait, patch.object(lab, "provision") as provision:
            lab.main("pause")
            lab.main("fail")
            self.assertTrue(lab.PAUSE.exists() and lab.FAIL.exists())
            lab.main("restore")
            lab.main("restore")
            self.assertFalse(lab.PAUSE.exists() or lab.FAIL.exists())
            wait.assert_not_called()
            provision.assert_not_called()
            lab.main("init")
            provision.assert_called_once_with()
            self.assertEqual(wait.call_count, 4)

    def test_checkout_request_evidence(self):
        from backend.checkout_checks import ACCESS
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            log = Path(folder)/"requests.tsv"
            log.write_text("run1\tGET\t/orders/demo\t200\told\n")
            offset = log.stat().st_size
            with log.open("a") as f:
                f.write("forge-background\tGET\t/orders/demo\t200\tbackground\n"
                        "run1\tGET\t/orders/demo\t503\terror\n"
                        "run1\tGET\t/orders/other\t200\tother\n"
                        "run1\tGET\t/orders/demo\t200\tfirst\n"
                        "run2\tGET\t/orders/demo\t200\tsecond\n")
            scope = {"Path": lambda _: log}
            exec(ACCESS, scope)
            self.assertEqual(scope["reads"](offset,"run1"), ["first"])
            self.assertEqual(scope["reads"](offset), ["first","second"])

    def test_checkout_project(self):
        from live import root,services
        checkout=[m for m in modules if m.get("capstone")]
        self.assertEqual([int(m["id"]) for m in checkout],list(range(141,146)))
        assets=root/"capstone"
        compile((assets/"lab.py").read_text(),"lab.py","exec")
        for key in ("signals","loki","alerts"):
            self.assertTrue((root/services[key].config).is_file())
        self.assertTrue((root/"workshop-rules.yml").is_file())
        for m in checkout:
            self.assertEqual(len(m["items"]),2)
            for item in m["items"] + m["assessments"]:
                with self.subTest(task=item["id"]):
                    t=tasks[item["id"]]
                    self.assertTrue(t["sdk"])
                    self.assertEqual(set(t["services"]),{"kafka","grafana","signals","loki","alerts","jaeger","k6"})
                    self.assertIn("initdb -D /tmp/forgepg",t["setup"])
                    self.assertIn("redis-server",t["setup"])
                    if "<<'GRADE'" in t["check"]:
                        body=t["check"].split("<<'GRADE'\n",1)[1].rsplit("\nGRADE",1)[0]
                        compile(body,item["id"],"exec")

    def test_print_project_and_concurrent_sales(self):
        from backend.pg_demos import race, snapshots
        for filename, code, key in [("race.py",race,"94-exam"),("snapshots.py",snapshots,"136-exam")]:
            compile(code, filename, "exec")
            self.assertIn(code.strip(), tasks[key]["setup"])
        lessons = {m["id"]: m for m in modules}
        project = next(x for x in lessons["111"]["items"] if x["id"]=="111-press")
        self.assertIn(project["inputSchema"], tasks["111-press"]["setup"])
        self.assertEqual(len(project["contract"].splitlines()),5)
        self.assertEqual(project["file"],"migration.sql")
        cases = lessons["94"]["assessments"]
        self.assertCountEqual([v["assessmentOnly"] for v in cases],["entry","exam"])
        for entry in cases:
            self.assertFalse({"check","answer","hint","note","setup"} & entry.keys())
        for key,end in [("94-entry","CHECK"),("94-exam","CHECK"),("111-press","PRESS")]:
            body = tasks[key]["check"].split("\n",1)[1].rsplit("\n"+end,1)[0]
            compile(body,key,"exec")

    def test_postgres_workshop(self):
        lessons = [m for m in modules if m.get("pgLab")]
        self.assertEqual({int(m["id"]) for m in lessons}, set(range(134, 141)))
        for m in lessons:
            with self.subTest(lesson=m["id"]):
                self.assertEqual(m["env"], "pg")
                self.assertEqual(len(m["items"]), 2)
                self.assertGreaterEqual(len(m["readingSections"]), 4)
                if m["id"] in ("134", "135", "136", "137", "138"):
                    self.assertCountEqual([v["assessmentOnly"] for v in m["assessments"]], ["entry", "exam"])
                    for v in m["assessments"]:
                        self.assertFalse({"answer", "hint", "note", "check", "setup"} & v.keys())
                for item in m["items"] + m.get("assessments", []):
                    t = tasks[item["id"]]
                    self.assertIn("initdb -D /tmp/forgepg", t["setup"])
                    if m["id"] == "140":
                        self.assertTrue(t["physical_backup"])
                        self.assertEqual(t["file"], "pipeline.sh")
                    else:
                        self.assertEqual(t["file"], "answer.sql")
                        body = t["check"].split("\n", 1)[1].rsplit("\nCHECK_PG", 1)[0]
                        compile(body, t["id"], "exec")

    def test_applied_labs(self):
        lessons = {int(m["id"]): m for m in modules}
        for num in range(147, 157):
            lesson = lessons[num]
            with self.subTest(lesson=num):
                self.assertIn(lesson["figure"]["after"], range(1, len(lesson["headings"]) + 1))
                self.assertCountEqual([v["assessmentOnly"] for v in lesson["assessments"]], ["entry", "exam"])
                for v in lesson["assessments"]:
                    self.assertFalse({"check", "answer", "hint", "note", "setup", "run"} & v.keys())
                for item in lesson["items"] + lesson["assessments"]:
                    task = tasks[item["id"]]
                    self.assertTrue(task["check"].strip(), item["id"])
                    if num in (147, 155, 156):
                        self.assertTrue(task["sdk"])
                        self.assertRegex(task["check"], r"go (test|run|build)\b")
                    if num == 154:
                        self.assertTrue(task["kind"] and item["kind"])
        for task in tasks.values():
            self.assertNotIn(r"\nПример\n", task["goal"], task["id"])

    def test_report_and_proxy_contracts(self):
        for uid, task in tasks.items():
            if not uid.startswith(("148-", "150-", "151-", "152-")):
                continue
            with self.subTest(id=uid):
                script = task["check"]
                markers = {"148": ("SQL_CHECK",), "152": ("CHECK_PG",)}.get(
                    uid.partition("-")[0], ("HTTP_CHECK",))
                if uid == "150-log":
                    markers += ("LOG_CHECK",)
                for marker in markers:
                    body = script.split("<<'" + marker + "'\n", 1)[1].split("\n" + marker, 1)[0]
                    compile(body, uid, "exec")

    def test_project_contracts(self):
        for uid in ("155-windows","155-schedule","155-entry","155-exam","156-entry","156-exam"):
            check = tasks[uid]["check"]
            self.assertIn("FORGE_SEED", check, uid)
            self.assertIn("func TestGenerated(", check, uid)
        for uid in ("155-cli","156-cli"):
            check = tasks[uid]["check"]
            self.assertIn("go build", check, uid)
            body = check.split("<<'FORGE_CLI'\n", 1)[1].split("\nFORGE_CLI", 1)[0]
            compile(body, uid, "exec")

    def test_broker_scenarios(self):
        from track.broker_checks import KAFKA, RABBIT, CASES
        lessons = [m for m in modules if m["id"] in {"64", "65", "66"}]
        practice = {item["id"] for m in lessons for item in m["items"]}
        self.assertEqual(practice, set(KAFKA) | set(RABBIT))
        self.assertEqual(set(CASES), {"64-entry","64-exam","65-entry","65-exam","66-entry"})
        for uid in practice:
            with self.subTest(uid=uid):
                task = tasks[uid]
                self.assertEqual(task["services"], ["kafka" if uid in KAFKA else "rabbit"])
                for key in ("setup", "check"):
                    self.assertEqual(task[key].count("func TestBrokerScenario("), 1)
                    self.assertIn("func TestContract(", task[key])
                if uid.startswith("66-"):
                    self.assertIn("initdb -D /tmp/forgepg", task["setup"])
        self.assertIn("initdb -D /tmp/forgepg", tasks["66-exam"]["setup"])

    def test_algorithm_assessments(self):
        from track.algorithm_checks import CASES
        lessons = [*range(42, 52), *range(130, 134)]
        expected = {f"{n}-{stage}" for n in lessons for stage in ("entry", "exam")}
        self.assertEqual(set(CASES), expected)
        for uid in expected:
            with self.subTest(id=uid):
                task = tasks[uid]
                self.assertEqual(task["assessmentOnly"], uid.partition("-")[2])
                for script in ("setup", "check"):
                    code = task[script]
                    self.assertIn("func TestAdditionalInputs(", code)
                    self.assertNotIn("GRAPH_DATA", code)
                    self.assertEqual('import forgeSlices "slices"' in code, "forgeSlices." in code)

    def test_algorithm_program(self):
        from school import school
        ids = next(t["ids"] for t in school(modules)["tracks"] if t["key"] == "algo")
        self.assertEqual(list(map(int, ids)), [*range(42, 52), *range(130, 134), 155])
        for m in modules:
            if m["id"] not in ids:
                continue
            with self.subTest(lesson=m["id"]):
                if m["id"] == "155":
                    self.assertEqual(m["figure"]["kind"], "algorithmProject")
                    self.assertTrue(any('go build -o "$tmp/app" ./cmd/planner' in tasks[t["id"]]["check"] for t in m["items"]))
                    continue
                self.assertTrue(m.get("algorithmReason") or m.get("algorithmSections"))
                for item in m["items"]:
                    self.assertIn("contract_test.go", tasks[item["id"]]["check"])

    def test_systems_lessons(self):
        lessons = [m for m in modules if m.get("trace")]
        self.assertEqual({int(m["id"]) for m in lessons}, set(range(121, 130)))
        for m in lessons:
            with self.subTest(lesson=m["id"]):
                trace = m["trace"]
                for key in ("after", "exampleAfter"):
                    self.assertIn(trace[key], range(1, len(m["readingSections"]) + 1))
                self.assertEqual(len(trace["columns"]), 3)
                self.assertGreaterEqual(len(trace["frames"]), 3)
                for frame in trace["frames"]:
                    self.assertEqual(len(frame), 4)
                    self.assertTrue(all(value.strip() for value in frame))
                for item in m["items"]:
                    self.assertIn("\nПример\n", item["goal"])
                    check = tasks[item["id"]]["check"]
                    self.assertIn("contract_test.go", check)
                    self.assertEqual("go test -race " in check, m["id"] in {"125", "126"})

    def test_contexts(self):
        import build_images as images
        import io,tarfile,tempfile,shutil
        from pathlib import Path
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            (folder/".dockerignore").write_text("*")
            for name,(tag,recipe,files) in images.SPECS.items():
                for src in (recipe,*files):
                    (folder/src).parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(images.ROOT/src,folder/src)
                self.assertEqual(images.args(name)[-1],"-")
                with tarfile.open(fileobj=io.BytesIO(images.context(name,folder))) as tf:
                    self.assertEqual(tf.getnames(),["Dockerfile",*files])
                    for f in files:
                        self.assertEqual(tf.extractfile(f).read(),(folder/f).read_bytes())
            (folder/"backend-requirements.txt").unlink()
            with self.assertRaisesRegex(ValueError,"backend-requirements.txt"):
                images.context("backend",folder)

    async def test_on_demand(self):
        async def fake(*args,**kw):
            return (1,"") if args[0]=="image" else (0,"")
        with patch("runtime.docker",new=AsyncMock(side_effect=fake)) as mock:
            import build_images as images
            await Lab(False).start(tasks["76-add"])
            builds=[c for c in mock.await_args_list if c.args[0]=="build"]
            self.assertEqual(len(builds),3)
            for name,call in zip(("linux","backend","go"),builds):
                self.assertEqual(call.args,tuple(images.args(name)))
                self.assertEqual(call.kwargs["payload"],images.context(name))

    def test_graph(self):
        index = {m["id"]: m for m in modules}
        self.assertEqual(len(index), len(modules))

        def walk(key, seen):
            self.assertNotIn(key, seen)
            for parent in index[key]["requires"]:
                walk(parent, seen | {key})

        for m in modules:
            self.assertEqual(
                len(set(t["title"] for t in m["items"])), len(m["items"]), m["id"]
            )
        for i in index:
            walk(i, set())
        ids = [t["id"] for m in modules for t in m["items"] + m.get("assessments", [])]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(set(ids), set(tasks))
        for t in tasks.values():
            self.assertTrue(
                all(
                    t.get(k)
                    for k in ["goal", "answer", "check", "setup", "note", "hint"]
                )
            )

    def test_kind_contracts(self):
        for uid in ("72-service", "72-selector", "72-exam",
                    "154-selector", "154-port", "154-entry"):
            with self.subTest(uid=uid):
                task = tasks[uid]
                self.assertTrue(task["kind"])
                for step in ("ownerReferences", "targetRef.uid", "podIPs",
                             "endpointslices", "kubectl run", "forge-route-check-missing",
                             "kubectl delete pod"):
                    self.assertIn(step, task["check"])
        for uid in ("72-undo", "154-rollback", "154-exam"):
            with self.subTest(uid=uid):
                self.assertIn("> original.json", tasks[uid]["setup"])
                self.assertIn("diff -u original.json", tasks[uid]["check"])
                self.assertIn("updatedReplicas==1", tasks[uid]["check"])

    def test_storage_contract_syntax(self):
        for uid, task in tasks.items():
            if uid.partition("-")[0] not in {"22", "98", "99"}:
                continue
            with self.subTest(uid=uid):
                lines = task["check"].splitlines()
                start = next(i for i, line in enumerate(lines) if line.startswith("python3 - "))
                marker = lines[start].split("<<'", 1)[1].rstrip("'")
                end = lines.index(marker, start + 1)
                compile("\n".join(lines[start + 1:end]), uid, "exec")

    def test_syntax(self):
        for uid, t in tasks.items():
            for key in ("setup", "check", "run"):
                if key in t:
                    with self.subTest(id=uid, script=key):
                        # Bash may accept an undecoded line marker as part of a word.
                        self.assertNotIn("↵", t[key], "Остался маркер переноса строки")
                        subprocess.run(["bash", "-n", "-c", t[key]], check=True)

    async def test_go_example(self):
        lab = Lab(False)
        lab.name = "example-container"
        source = b'package main\nfunc main(){println("hello")}\n'
        with patch("runtime.docker", new=AsyncMock(return_value=(0, "hello"))) as mock:
            self.assertEqual(await lab.go_example(source), (0, "hello"))
            args, kwargs = mock.call_args
            self.assertEqual(args[:5], ("exec", "-i", "-w", "/tmp", lab.name))
            self.assertEqual(kwargs["payload"], source)
            self.assertNotIn("hello", args[-1])
            self.assertNotIn("/lab", args[-1])
            self.assertIn("go run main.go", args[-1])

    async def test_editor(self):
        with patch("runtime.docker", new=AsyncMock(return_value=(0, ""))):
            lab = Lab(False)
            for f in {t.get("file") for t in tasks.values()} - {None, ""}:
                self.assertEqual(await lab.edit(f, "draft"), "draft")
            with self.assertRaises(LabError):
                await lab.edit("../x", "text")

    async def test_commands(self):
        for uid, t in tasks.items():
            if int(uid.partition("-")[0]) < 64 or t["engine"]:
                continue
            with (
                self.subTest(uid=uid),
                patch("runtime.docker", new=AsyncMock(return_value=(0, ""))) as mock,
            ):
                lab = Lab(False)
                lab.allow_kind = True
                lab.cluster = AsyncMock()
                lab.transfer = AsyncMock()
                await lab.start(t)
                name = lab.name
                self.assertEqual(lab.uid, uid)
                main = next(c.args for c in mock.await_args_list if c.args[0] == "run")
                if not t.get("kind"):
                    self.assertIn("--network=none", main)
                if t.get("sdk") or t.get("go"):
                    self.assertIn("forge-go:4", main)
                self.assertNotIn("--privileged", main)
                calls = [c.args for c in mock.await_args_list if c.args[0] == "create"]
                self.assertEqual(len(calls), len(t.get("services", [])))
                for c in calls:
                    self.assertIn("--network=container:" + name, c)
                    self.assertNotIn("-p", c)
                parts = lab.parts.copy()
                await lab.stop()
                removed = [
                    c.args[-1] for c in mock.await_args_list if c.args[0] == "rm"
                ]
                self.assertEqual(removed[-len(parts) - 1 :], parts[::-1] + [name])
                self.assertFalse(lab.parts or lab.name or lab.uid)
                if t.get("kind"):
                    self.assertEqual(
                        [x.args[0] for x in lab.cluster.await_args_list],
                        ["start", "stop"],
                    )

    async def test_failed_start(self):
        async def cli(*args, **kwargs):
            if args[0] == "start" and args[-1].endswith("-grafana"):
                raise LabError("startup failed")
            return 0, ""

        with patch("runtime.docker", side_effect=cli) as mock:
            lab = Lab(False)
            with self.assertRaises(LabError):
                await lab.start(tasks["67-board"])
            self.assertFalse(lab.parts or lab.name or lab.uid)
            self.assertEqual(sum(m.args[0] == "rm" for m in mock.await_args_list), 3)

    async def test_opt_in(self):
        lab = Lab(False)
        lab.allow_kind = False
        with self.assertRaises(LabError):
            await lab.start(tasks["72-undo"])
        with self.assertRaises(LabError):
            await lab.start(next(t for t in tasks.values() if t["engine"]))


if __name__ == "__main__":
    unittest.main()
