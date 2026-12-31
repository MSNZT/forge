"""Compiled Go modules and container-only, per-exercise tests."""

import json
from pathlib import Path
from backend.spec import PG, REDIS, SCHEMA, write
from .assessment import bank
from .properties import extend
from .dispatch import chapters
from .advanced import chapters as advanced, reasoning
from .internals import chapters as internals

TRAFFIC = """CREATE TABLE traffic(id int PRIMARY KEY, client_id int NOT NULL, status text NOT NULL);
INSERT INTO traffic SELECT i,i%1000,CASE WHEN i%500=0 THEN 'new' ELSE 'paid' END FROM generate_series(1,60000) i;
ANALYZE traffic;"""
modules = json.loads(Path(__file__).with_name("compiled.json").read_text())
modules.extend(chapters)
modules.extend(internals)
modules.extend(advanced)
# One-based section numbers for the live lesson and the offline reader.
algorithm_positions = {
    # lesson: (interactive trace, worked example)
    42:(4,4), 43:(3,3), 44:(4,1), 45:(4,2), 46:(4,6),
    47:(2,2), 48:(3,2), 49:(2,3), 50:(2,1), 51:(3,3),
    130:(3,2), 131:(3,2), 132:(2,2), 133:(3,3),
}
for lesson in modules:
    if int(lesson["id"]) in algorithm_positions:
        lesson["traceAfter"], lesson["exampleAfter"] = algorithm_positions[int(lesson["id"])]
    if int(lesson["id"]) in reasoning:
        lesson["algorithmReason"] = reasoning[int(lesson["id"])]
tasks = {}
for m in modules:
    variants = bank.get(m["id"], [])
    if variants:
        # Keep answers and validation fixtures out of /data and the reading edition.
        public = ("id", "title", "goal", "assessmentOnly", "starter", "file", "engine", "backend", "go")
        m["assessments"] = [{k: t[k] for k in public} for t in variants]
    for t in m["items"] + variants:
        test = extend(t["id"], t.pop("test"))
        boot = ["cp /opt/forge/go.mod /opt/forge/go.sum ."]
        if m["env"] in ("pg", "both"):
            boot += [
                PG,
                write(
                    "schema.sql", SCHEMA + "\n" + (TRAFFIC if m["id"] == "52" else m.get("extra_schema", ""))
                ),
                "psql -X -v ON_ERROR_STOP=1 -f schema.sql >/dev/null",
            ]
        if m["env"] in ("redis", "both"):
            boot.append(REDIS)
        boot += [write(t["file"], t["starter"]), write("contract_test.go", test)]
        race = "-race " if m["env"] == "race" else ""
        cmd = f"go test {race}-count=1 -timeout=12s solution.go contract_test.go"
        tasks[t["id"]] = {
            **t,
            "setup": "\n".join(boot),
            "check": write("contract_test.go", test) + "\n" + cmd,
            "run": write("solution.go", t["answer"]),
        }
