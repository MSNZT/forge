"""Rebuild labs with Go 1.24+ and Python. Modules in track/*.lab are the source."""

from pathlib import Path
import json, subprocess, re
from concurrent.futures import ThreadPoolExecutor

root = Path(__file__).parent
rows = []


def read(p):
    main, *lines = p.read_text().strip().split("\n@@\n")
    header, theory, ex, q = main.split("\n---\n")
    number, section, title, summary, env, requires, sources = header.split("~")
    code, why = ex.split("~")
    prompt, answer = q.split("~")
    module = dict(
        id=number,
        section=section,
        title=title,
        summary=summary,
        theory=theory,
        env=env,
        requires=requires.split(),
        refs=list(map(int, sources.split())),
        engine=False,
        backend=True,
        go=True,
        items=[],
        example=dict(
            name="Пример с разбором",
            code=code.replace("↵", "\n"),
            why=why,
            question=prompt,
            answer=answer,
        ),
    )
    rows.append(module)
    for line in lines:
        for record in line.strip().split("\n"):
            if record.startswith("#") or not record:
                continue
            bits = record.replace("↵", "\n").split("~")
            assert 7 <= len(bits) <= 11, (p, record)
            slug, name, goal, note, hint, sig, body, tests, imports, pre, visual = (
                bits + [""] * 4
            )[:11]
            assert tests and body and hint
            modcode = "package lab\n"
            im, _, ti = imports.partition("|")
            for fixture, extra_imports in (
                (
                    "oidc",
                    " context time golang.org/x/oauth2/clientcredentials net/http net/url strings encoding/json",
                ),
                (
                    "rpc",
                    " context time net google.golang.org/grpc google.golang.org/grpc/credentials/insecure google.golang.org/grpc/health pb=google.golang.org/grpc/health/grpc_health_v1",
                ),
                (
                    "jaeger",
                    " context time net/http encoding/json go.opentelemetry.io/otel/attribute go.opentelemetry.io/otel/sdk/resource sdk=go.opentelemetry.io/otel/sdk/trace go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp",
                ),
                ("kafka", " context time fmt github.com/twmb/franz-go/pkg/kgo"),
                ("rabbit", " fmt time amqp=github.com/rabbitmq/amqp091-go"),
            ):
                if "@" + fixture in tests:
                    ti += extra_imports
                    tests = tests.replace(
                        "@" + fixture, (root / (fixture + ".inc")).read_text()
                    )
            if "@db" in tests:
                ti += " database/sql _=github.com/lib/pq"
                tests = tests.replace(
                    "@db",
                    'db,err:=sql.Open("postgres","sslmode=disable");if err!=nil{t.Fatal(err)};defer db.Close();',
                )
            if "@redis" in tests:
                ti += " github.com/redis/go-redis/v9 context"
                tests = tests.replace(
                    "@redis",
                    'ctx:=context.Background();r:=redis.NewClient(&redis.Options{Addr:"127.0.0.1:6379"});defer r.Close();if e:=r.FlushDB(ctx).Err();e!=nil{t.Fatal(e)};',
                )

            def imp(names):
                return "".join(
                    "import "
                    + (" ".join(lib.split("=", 1)[:1]) + " " if "=" in lib else "")
                    + '"'
                    + lib.split("=")[-1]
                    + '"\n'
                    for lib in names.split()
                )

            top = modcode + imp(im) + pre + "\n"
            if sig != "-":
                top += "func " + sig + " {\n"
            stub = top + (
                'panic("реализуй функцию")\n}'
                if sig != "-"
                else "// Реализуй контракт ниже\n"
            )
            solution = top + body + ("\n}" if sig != "-" else "")
            helpers = ""
            if "@response" in tests:
                helpers = (root / "response.inc").read_text()
                ti += " io strings"
                tests = tests.replace("@response", "")
            test = (
                modcode
                + imp("testing reflect " + ti)
                + helpers
                + """
func TestContract(t *testing.T) {
 eq:=func(got,want any){t.Helper();if !reflect.DeepEqual(got,want){t.Fatalf("Получено %#v, ожидалось %#v",got,want)}}
 must:=func(valid bool){t.Helper();if !valid{t.Fatal("Нарушено условие проверки")}}
 _,_=eq,must
 """
                + tests
                + "\n}\n"
            )
            module["items"].append(
                dict(
                    id=number + "-" + slug,
                    title=name,
                    goal=goal,
                    note=note,
                    hint=hint,
                    starter=stub,
                    answer=solution,
                    test=test,
                    visual=visual,
                    engine=False,
                    backend=True,
                    go=True,
                    file="solution.go",
                )
            )


def format_item(t):
    for k in ["starter", "answer", "test"]:
        r = subprocess.run(["gofmt"], input=t[k], text=True, capture_output=True)
        if r.returncode:
            raise ValueError((t["id"], k, r.stderr, t[k][:350]))
        t[k] = r.stdout
    return t


if __name__ == "__main__":
    for p in sorted(root.glob("*.lab")):
        read(p)
    with ThreadPoolExecutor(5) as pool:
        batch = list(pool.map(format_item, [t for m in rows for t in m["items"]]))
    assert len(set(t["id"] for t in batch)) == len(batch)
    (root / "compiled.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    print(len(rows), len(batch))
