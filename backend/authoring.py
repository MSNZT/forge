"""Helpers for authored project and on-call lessons with explicit lesson metadata."""
from .spec import module, modules, tasks


def add_lesson(num, section, title, summary, paragraphs, headings, opening, intro,
               example, case, *, env="backend", setup=":"):
    assert len(paragraphs) == len(headings), (num, len(paragraphs), len(headings))
    theory = "\n\n".join(paragraphs)
    code, why, ask, answer = example
    module(num, section, title, summary, theory, (code, why), ask, answer, env=env, setup=setup)
    lesson = modules[-1]
    lesson.update(intro=intro, opening=opening, caseStudy=case, headings=headings)
    return lesson


def prediction(title, story, example, walk, prompt, yes, no, why, correct=0):
    options = [yes, no] if correct == 0 else [no, yes]
    assert yes != no and options[correct] == (yes if correct == 0 else no)
    return dict(title=title, story=story, example=example, walk=walk,
                prompt=prompt, options=options, correct=correct, why=why)


def opening_item(heading, *paragraphs):
    return [heading, *paragraphs]


def case_study(title, prompt, explanation):
    return dict(title=title, prompt=prompt, explanation=explanation)


def flag(uid, **fields):
    """Apply runtime flags to the public lesson task and the executable task."""
    for lesson in modules:
        for collection in ("items", "assessments"):
            for item in lesson.get(collection, []):
                if item["id"] == uid:
                    item.update(fields)
    tasks[uid].update(fields)
