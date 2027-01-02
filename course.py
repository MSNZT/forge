from pathlib import Path

import backend
from backend.spec import publish
from backend.compose_checks import project_check
import linux_assessments
import git_assessments

examples = {}
for example in Path(__file__).with_name("examples.txt").read_text().splitlines():
    k, name, code, why, question, answer = example.split("~")
    examples[k] = {
        "name": name,
        "code": code.replace("↵", "\n"),
        "why": why,
        "question": question,
        "answer": answer,
    }
modules = []
tasks = {}
for path in sorted(Path(__file__).with_name("lessons").glob("*.txt")):
    head, theory, setup, rows = path.read_text().strip().split("\n---\n")
    section, title, summary = head.split("~")
    key = path.stem
    module = {
        "example": examples[key],
        "id": key,
        "section": section,
        "title": title,
        "summary": summary,
        "theory": theory,
        "items": [],
        "engine": section == "Docker",
    }
    modules.append(module)
    for row in rows.splitlines():
        if not row.strip():
            continue
        # Decode embedded newlines only after separating physical task records.
        slug, name, goal, note, hint, answer, check, *extra = row.replace("↵", "\n").split("~")
        uid = key + "-" + slug
        if key == "15" and check == "@compose":
            check = project_check(slug)
        assert (
            uid not in tasks
            and len(extra) <= 1
            and all([name, goal, note, hint, answer, check])
        ), uid
        task = {
            "id": uid,
            "title": name,
            "goal": goal,
            "note": note,
            "hint": hint,
            "answer": answer,
            "check": check,
            "setup": setup + "\n" + (extra[0] if extra else ""),
            "engine": module["engine"],
        }
        tasks[uid] = task
        public = {k: v for k, v in task.items() if k not in ("setup", "check")}
        publish(module, public, slug)
        if "assessmentOnly" in public:
            task["assessmentOnly"] = public["assessmentOnly"]
modules.extend(backend.modules)
tasks.update(backend.tasks)
import track, curriculum, live

modules.extend(track.modules)
tasks.update(track.tasks)
linux_assessments.attach(modules, tasks)
git_assessments.attach(modules, tasks)
live.attach(modules, tasks)
curriculum.apply(modules, tasks)
import primer

primer.attach(modules)
from scaffolds import examples as guided_examples
from backend.sql_example import LESSONS as SQL_LESSONS
for lesson in modules:
    if lesson["id"] in SQL_LESSONS:
        # Keep quiz answers, exercise templates and partial snippets out of the runner.
        sources = [lesson["example"]["code"]]
        sources.extend(row[2] for row in lesson.get("guide", []))
        sources.extend(block[5:] for section in lesson.get("opening", [])
                       for block in section if block.startswith(">SQL "))
        lesson["sqlExamples"] = list(dict.fromkeys(
            query for query in sources if query and query.lstrip().upper().startswith(("SELECT ", "WITH "))
        ))
    for exercise in lesson["items"]:
        if exercise["id"] in guided_examples:
            exercise["hintExample"] = guided_examples[exercise["id"]]
if __name__ == "__main__":
    print(len(modules), len(tasks))
    for m in modules:
        print(m["title"], len(m["items"]))
