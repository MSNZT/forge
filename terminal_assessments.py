"""Shared registration for isolated shell exercises, without answers in the browser."""


def pair(bank, number, setup, entry, exam, *, exam_setup=None):
    key = str(number).zfill(2)
    for phase, (title, goal, answer, check) in zip(("entry", "exam"), (entry, exam)):
        uid = key + "-" + phase
        public = dict(id=uid, assessmentOnly=phase, title=title, goal=goal, engine=False)
        if uid in bank:
            raise ValueError(f"Повтор идентификатора {uid}")
        bank[uid] = dict(
            **public, setup=exam_setup if phase=="exam" and exam_setup is not None else setup,
            check="set -e\n" + check, answer=answer,
            note="Результат проверяется в /lab.", hint="Сверь результат с условием.",
        )


def attach(bank, modules, tasks):
    lessons = {m["id"]: m for m in modules}
    for uid, task in bank.items():
        if uid in tasks:
            raise ValueError(f"Повтор идентификатора {uid}")
        tasks[uid] = task
        lesson = lessons[uid.split("-")[0]]
        lesson.setdefault("assessments", []).append({
            k: task[k] for k in ("id", "title", "goal", "assessmentOnly", "engine")
        })
