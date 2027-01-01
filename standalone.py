"""Build the portable algorithms lab, with no external requests."""

from pathlib import Path
import json
from course import modules
from school import school

base = Path(__file__).parent


def read(name):
    return (base / "static" / name).read_text()


ids = next(t["ids"] for t in school(modules)["tracks"] if t["key"] == "algo")
by_id = {m["id"]: m for m in modules}
data = [by_id[key] for key in ids]
total = sum(len(m["items"]) for m in data)
html = (
    read("atlas.html")
    .replace(
        '<link rel="stylesheet" href="atlas.css">',
        "<style>"
        + read("atlas.css")
        + read("trace.css")
        + """ 
#book .reference{display:inline-block;padding:8px 12px}
#book p code{padding:2px 5px;background:#eeedfb;color:#413974;border-radius:4px;overflow-wrap:anywhere}
#book pre .tok-keyword,#book pre .tok-command{color:#d8b8ff}
#book pre .tok-number,#book pre .tok-operator{color:#ffc480}
#book pre .tok-literal{color:#c5edb0}
#book .snippetBar{display:flex;align-items:center;justify-content:space-between;gap:8px}
#book .manualCopy{width:100%;min-height:110px}
#book .reasoning .correct{background:#e2e8ff;color:#282658;opacity:1}
#book{border-top:1px solid #d5dfef;padding:20px 0;margin-top:24px}
#book h2{letter-spacing:-.7px}#book h3{margin:24px 0 8px}#book p{line-height:1.75}
#book select{width:100%}#book article button{margin:5px 0 10px;color:#2453c6}
#book pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#18253d;color:#eef6ff;padding:17px;border-radius:12px;line-height:1.55;font:14px/1.6 monospace}
#book article{background:white;border:1px solid #dae1f0;border-radius:16px;padding:18px;margin:12px 0}#book summary{cursor:pointer;color:#2857cb;font-weight:600}
#book details{margin:12px 0}#book label{display:flex;align-items:center;gap:8px}#book input{width:auto}#book small{color:#496180}
#book h2{font-size:24px}#book a,header a{color:#2453c6}#book select{margin:6px 0}
</style>""",
    )
    .replace('<script defer src="atlas.js"></script>', "")
    .replace("ЛАБОРАТОРИЯ", f'<a href="#book">{total} ЗАДАЧ ↓</a>')
)
js = """
const element=el, button=(text,action,cls)=>{const b=el("button",text,cls);b.onclick=action;return b};
const book=document.createElement("div");
book.id="book";
document.querySelector("main").append(book);
ForgeTask.mountBook(book,{
  chapters:DATA,visuals:config,format:formatLessonText,decorate:colorExamples,
  open(key){
    const select=document.querySelector("#algo");
    select.value=key;
    select.dispatchEvent(new Event("change"));
    window.scrollTo(0,0);
  }
});
""".replace("DATA", json.dumps(data, ensure_ascii=False).replace("<", r"\u003c"))
(base / "Atlas.html").write_text(
    html.replace(
        "</body>",
        "<style>"
        + read("teach.css")
        + "</style><script>"
        + read("teach.js")
        + "\n"
        + read("atlas.js")
        + "\n" + read("lab.js").replace("</script", "<\\/script")
        + "\n</script><script>"
        + js
        + "</script></body>",
    )
)
