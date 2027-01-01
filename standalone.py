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
const E=el, B=(text,action,cls)=>{const b=E("button",text,cls);b.onclick=action;return b};
const courseData=DATA;
const taskCount=courseData.reduce((n,m)=>n+m.items.length,0);
const book=document.createElement('div');book.id='book';document.querySelector("main").append(book);
const make=(tag,s)=>{let d=document.createElement(tag);d.textContent=s;return d}
const detail=(label,s,tag='p')=>{let d=make('div','');d.append(make('h3',label),make(tag,s));return d}
const reveal=(label,...nodes)=>{const b=make('button',label);b.onclick=()=>b.replaceWith(...nodes);return b}
const nav=make('select','');nav.setAttribute('aria-label','Раздел курса');
courseData.forEach((m,i)=>nav.add(new Option((i+1)+' / '+courseData.length+' · '+m.title,i)));
const chapter=make('div','');
book.append(make('small','GO  /  '+courseData.length+' ГЛАВ  /  '+taskCount+' ЗАДАЧ'),make('h2','От идеи к коду'),make('p','Прочитай разбор и проследи изменения данных по шагам на схеме. Напиши решение на Go и проверь крайние случаи. Для запуска тестов нужен полный проект Forge. Отметки в этом файле служат только для самопроверки.'),nav,chapter);
function showChapter(i){
 ForgeTask.clearPlayback();const m=courseData[i];nav.value=i;chapter.replaceChildren(make('h2',m.title),make('strong',m.summary));
 if(m.opening)chapter.append(lessonOpening(m.opening));
 const explain=position=>{
   if(m.exampleAfter===position)chapter.append(make('pre',m.example.code),make('p',m.example.why));
   if(m.traceAfter===position){
     const host=make("div","");chapter.append(host);ForgeTask.mountPlayback(host,algorithmLab(m.id));
     if(m.algorithmReason)chapter.append(detail(...m.algorithmReason));
   }
   for(const [title,body,sample,walk,after] of m.guide||[]){
     if(position!==after)continue;
     chapter.append(detail(title,body));
     if(sample)chapter.append(make('pre',sample));
     if(walk)chapter.append(make('p',walk));
   }
 };
 explain(0);
 const parts=m.algorithmSections||m.theory.split('\\n\\n').map((body,index)=>[m.headings[index],body]);
 parts.forEach(([heading,body],index)=>{chapter.append(detail(heading,body));explain(index+1)});
 if(m.application)chapter.append(detail(...m.application));
 if(m.reasonCheck)chapter.append(make('p',m.reasonCheck.question),reveal('Сверить объяснение',make('p',m.reasonCheck.answer)));
 chapter.append(reveal(m.example.question,make('p',m.example.answer)));
 chapter.append(prediction(m.intro));
 chapter.append(detail(m.caseStudy.title,m.caseStudy.prompt),reveal("Сверить рассуждение",make("p",m.caseStudy.explanation)));
 const offset=courseData.slice(0,i).reduce((n,c)=>n+c.items.length,0);
 for(let [j,t] of m.items.entries()){
 const a=make('article','');a.append(make('small','ЗАДАЧА  '+(offset+j+1)+' / '+taskCount),make('h3',t.title),make('p',t.goal));
 if(t.visual){let b=make('button','▷  '+config[t.visual][0]);b.onclick=()=>{let s=document.querySelector('#algo');s.value=t.visual;s.dispatchEvent(new Event('change'));window.scrollTo(0,0)};a.append(b)}
 a.append(make('pre',t.starter),reveal('Получить ориентир',make('p',t.note),reveal('Подсказка',make('p',t.hint),reveal('Сравнить с решением',make('pre',t.answer)))));
 let l=make('label','Решил самостоятельно'),c=make('input','');c.type='checkbox';try{c.checked=localStorage.getItem('independent-'+t.id)==='1'}catch{}c.onchange=()=>{try{localStorage.setItem('independent-'+t.id,c.checked?'1':'0')}catch{}};l.prepend(c);a.append(l);chapter.append(a)
 }
 if(i<courseData.length-1){let next=make('button','Следующая глава →');next.onclick=()=>{showChapter(i+1);book.scrollIntoView()};chapter.append(next)}
}
nav.onchange=()=>showChapter(+nav.value);
showChapter(Math.max(0,courseData.findIndex(m=>m.items.some(t=>t.visual===location.hash.slice(1)&&t.visual))));
""".replace("DATA", json.dumps(data, ensure_ascii=False).replace("<", r"\u003c"))
(base / "Atlas.html").write_text(
    html.replace(
        "</body>",
        "<style>"
        + read("teach.css")
        + "</style><script>"
        + read("teach.js")
        + "\n" + read("atlas-intro.js")
        + "\n"
        + read("atlas.js")
        + "\n" + read("lab.js").replace("</script", "<\\/script")
        + "\n" + read("algorithm.js")
        + "\n</script><script>"
        + js
        + "</script></body>",
    )
)
