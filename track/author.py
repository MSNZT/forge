"""Build a Go starter and its container-only test from one contract."""
from textwrap import indent, dedent


def exercise(chapters, slug, title, goal, note, hint, signature, body, tests,
             *, imports="", test_imports="", declarations="", fixtures=""):
    def header(names):
        return "package lab\n\n" + "".join(
            f'import "{name}"\n' if not name.startswith("_") else f'import _ "{name[1:]}"\n'
            for name in names.split()
        ) + "\n"

    def body_text(source):
        # Multiline contracts can start on the opening quote's line.
        first, newline, rest = dedent(source).strip().partition("\n")
        if newline and rest.startswith("    ") and all(
            not line.strip() or line.startswith("    ") for line in rest.splitlines()
        ):
            rest = dedent(rest)
        return indent(first + newline + rest, "    ")

    def implementation(source, *, stub=False):
        names = imports
        if stub:
            # Imports used only in the solution are left for the student to add.
            visible = signature + declarations
            names = " ".join(n for n in imports.split() if n.split("/")[-1]+"." in visible)
        return (header(names) + declarations.strip() + "\n\nfunc " + signature + " {\n"
                + body_text(source) + "\n}\n")

    test = (header("testing " + test_imports) + fixtures.strip() +
            "\n\nfunc TestContract(t *testing.T) {\n" +
            body_text(tests) + "\n}\n")
    m = chapters[-1]
    m["items"].append(dict(id=m["id"]+"-"+slug, title=title, goal=goal, note=note,
        hint=hint, file="solution.go", starter=implementation('panic("реализуй функцию")', stub=True),
        answer=implementation(body), test=test, visual="", go=True, engine=False, backend=True))


