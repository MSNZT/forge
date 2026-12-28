"""One worked prediction per chapter. Display order is stable across editions."""

from pathlib import Path
import hashlib


def attach(modules):
    agenda = {m["id"]: m for m in modules}
    for line in (
        Path(__file__).with_suffix(".txt").read_text(encoding="utf-8").splitlines()
    ):
        key, title, story, example, walk, prompt, yes, no, why = line.split("~")
        pos = hashlib.sha256(prompt.encode()).digest()[0] % 2
        agenda.pop(key)["intro"] = dict(
            title=title,
            story=story,
            example=example.replace("↵", "\n"),
            walk=walk,
            prompt=prompt,
            options=[no, yes] if pos else [yes, no],
            correct=pos,
            why=why,
        )
    if agenda:
        raise ValueError(f"Нет введения для {list(agenda)}")
    index = {m["id"]: m for m in modules}
    for line in (
        Path(__file__).with_name("bridges.txt").read_text(encoding="utf-8").splitlines()
    ):
        key, title, body = line.split("~")
        index[key]["intro"].setdefault("bridges", []).append([title, body])
