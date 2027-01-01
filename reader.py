"""Portable edition of the same classroom. No shell, network or grading."""
import base64,json,re
from pathlib import Path
from course import modules
from school import school
from roadmap import stages

root=Path(__file__).parent
assets=root/"static"
def read(path):
    return (assets/path).read_text(encoding="utf-8")
def as_js(value):
    return json.dumps(value,ensure_ascii=False).replace("<",r"\u003c")

data=dict(school=school(modules),stages=stages,modules=modules,reading=True,engine=False,kind=False,progress={},current=None)
page=read("index.html")
scripts=[]
def asset(match):
    path=match[1]
    if path.endswith(".css"):return "<style>"+read(path)+"</style>"
    scripts.append(read(path))
    return ""

page=re.sub(r'<(?:script defer src|link rel="stylesheet" href)="/static/([^"]+)"\s*/?>(?:</script>)?',asset,page)
atlas=read("atlas.html").replace('<link rel="stylesheet" href="atlas.css">',"<style>"+read("atlas.css")+"</style>").replace('<script defer src="lab.js"></script>',"").replace("</body>","<script>"+read("lab.js").replace("</script",r"<\/script")+"</script></body>")
svg=base64.b64encode((assets/"workshop.svg").read_bytes()).decode()
license="\n".join(read(f"vendor/{f}") for f in ("LICENSE","LICENSE-fit"))
inline="<script>/*"+license+"*/\nwindow.forgeBook="+as_js(data)+";window.localAtlas="+as_js(atlas)+";</script>"
for script in scripts:
    script=script.replace("/static/workshop.svg","data:image/svg+xml;base64,"+svg)
    inline+="\n<script>"+script+"\n</script>"
(root/"Course.html").write_text(page.replace("</body>",inline+"</body>"),encoding="utf-8")
