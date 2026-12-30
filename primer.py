"""One worked prediction per chapter. Display order is stable across editions."""

from pathlib import Path
import hashlib

from openings import OPENINGS


def attach(modules):
    agenda = {m["id"]: m for m in modules if "intro" not in m}
    for line in (
        Path(__file__).with_suffix(".txt").read_text(encoding="utf-8").splitlines()
    ):
        key, title, story, example, walk, prompt, yes, no, why = line.split("~")
        key, _, language = key.partition("@")
        pos = hashlib.sha256(prompt.encode()).digest()[0] % 2
        agenda.pop(key)["intro"] = dict(
            title=title,
            story=story,
            example=example.replace("↵", "\n"),
            language=language or None,
            walk=walk,
            prompt=prompt,
            options=[no, yes] if pos else [yes, no],
            correct=pos,
            why=why,
        )
    if agenda:
        raise ValueError(f"Нет введения для {list(agenda)}")
    index = {m["id"]: m for m in modules}
    # Keep the introduction independent of paragraph offsets in existing guides.
    for number, body in OPENINGS.items():
        sections = [[""]]
        for paragraph in body:
            if paragraph.startswith("## "):
                sections.append([paragraph[3:]])
            else:
                sections[-1].append(paragraph.replace("↵", "\n"))
        index[f"{number:02d}"]["opening"] = sections
    for lesson in modules:
        if lesson["theory"].startswith("###"):
            chapters = []
            for part in lesson["theory"][3:].split("\n\n###"):
                title, *lines = part.splitlines()
                blocks = []
                for line in lines:
                    if line.startswith(("$ ", "    ")):
                        if blocks and blocks[-1].startswith(("$ ", "    ")):
                            blocks[-1] += "\n" + line
                        else:
                            blocks.append(line)
                    elif line and blocks and blocks[-1].startswith("$ ") and line.isascii():
                        blocks[-1] += "\n" + line
                    elif line:
                        blocks.append(line)
                chapters.append(dict(title=title, blocks=blocks))
            lesson["chapters"] = chapters
            lesson["theory"] = lesson["theory"].replace("###", "")
    for line in Path(__file__).with_name("guides.tsv").read_text().splitlines():
        if line.strip():
            slot, title, body, sample, walk = line.split("\t")
            key, _, after = slot.partition("@")
            lesson = index[key]
            length = len(lesson.get("readingSections") or lesson.get("algorithmSections")
                         or lesson["theory"].split("\n\n"))
            lesson.setdefault("guide", []).append([
                title, body, sample.replace("↵", "\n"), walk, min(int(after or 0), length)
            ])
    for line in (
        Path(__file__).with_name("bridges.txt").read_text(encoding="utf-8").splitlines()
    ):
        key, title, body = line.split("~")
        index[key]["intro"].setdefault("bridges", []).append([title, body])

    cases = {}
    for line in Path(__file__).with_name("cases.txt").read_text(encoding="utf-8").splitlines():
        key, title, prompt, explanation = line.split("~")
        if key in cases:
            raise ValueError(f"Два разбора для урока {key}")
        cases[key] = dict(title=title, prompt=prompt, explanation=explanation)
    for key, lesson in index.items():
        if "caseStudy" not in lesson:
            lesson["caseStudy"] = cases.pop(key)
    if cases:
        raise ValueError(f"Неизвестные уроки в cases.txt: {list(cases)}")

    for line in Path(__file__).with_name("sections.txt").read_text(encoding="utf-8").splitlines():
        key, *headings = line.split("~")
        # Legacy headings start after the first two paragraphs.
        key, _, offset = key.partition("@")
        lesson = index[key]
        lesson["headings"] = [""] * int(offset or 2) + headings
