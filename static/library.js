"use strict";

// Index only material visible before an attempt. Do not mix in answer keys or assessment prompts.
const lessonText = (() => {
  const cache = new WeakMap();
  const clean = s => s.replace(/\s+/gu," ").trim();
  const fold = s => clean(s).toLowerCase().replaceAll("ё","е");
  function passages(m){
    if(cache.has(m))return cache.get(m);
    const i=m.intro, coach=state.school.coaching[m.id];
    const fields=[
      m.opening?.flat().map(text=>text.replace(/^>\w+ /,"")),i.story,i.example,i.walk,i.bridges,i.prompt,
      m.headings,m.guide?.map(g=>g.slice(0,4)),
      m.chapters?.map(c=>[c.title,c.blocks]) || m.readingSections ||
        m.algorithmSections || m.theory.split("\n\n"),
      m.algorithmReason,m.application,m.reasonCheck?.question,m.example.code,m.example.why,
      m.caseStudy?.title,m.caseStudy?.prompt,coach?.title,coach?.intro,coach?.code,coach?.why
    ];
    const rows=fields.flat(Infinity).filter(s=>typeof s==="string" && s.trim())
      .map(s=>({raw:clean(s), folded:fold(s)}));
    cache.set(m,rows);
    return rows;
  }
  function find(m,query){
    const q=fold(query);
    if(!q)return null;
    return passages(m).find(p=>p.folded.includes(q));
  }
  function path(m,role,query){
    const url=routing.lessonPath(m,role);
    return url+(url.includes("?")?"&":"?")+"find="+encodeURIComponent(query);
  }
  function snippet(match,q){
    const start=match.folded.indexOf(fold(q)),end=start+fold(q).length;
    const excerpt=E("span","","passage");
    excerpt.append((start>55?"…":"")+match.raw.slice(Math.max(start-55,0),start),
      E("mark",match.raw.slice(start,end)),
      match.raw.slice(end,end+88)+(end+88<match.raw.length?"…":""));
    return excerpt;
  }
  function focus(query){
    const q=fold(query);
    if(!q)return;
    const found=Array.from(document.querySelectorAll("#read h2,#read h3,#read p,#read pre"))
      .find(node=>fold(node.textContent).includes(q));
    if(!found)return;
    found.classList.add("foundPassage");
    found.tabIndex=-1;
    found.focus({preventScroll:true});
    found.scrollIntoView({block:"center",inline:"nearest"});
  }
  return {find,fold,path,snippet,focus};
})();


customElements.define("forge-library",class extends HTMLElement {
  connectedCallback(){
    if(this.childElementCount)return;
    const input = E("input");
    input.placeholder = "Урок, термин или задача";
    input.type = "search";
    input.setAttribute("aria-label", input.placeholder);
    const groups = E("div","","courseGroups"),
      results = E("div", "", "results");
    const categories=[
      ["Основы разработки",["go","systems","linux","git","algo"]],
      ["Данные",["data","model","analytics"]],
      ["Сервисы и инфраструктура",["web","containers","ops","reliability"]],
      ["Архитектура и другие технологии",["design","events","python"]]
    ];
    const planned=new Set(categories.flatMap(([,keys])=>keys));
    const remaining=tracks.filter(t=>!planned.has(t.key)).map(t=>t.key);
    if(remaining.length)categories.push(["Остальные направления",remaining]);
    for(const [name,keys] of categories) {
      const group=E("section"), grid=E("div","","trackGrid");
      group.append(E("h3",name),grid);
      groups.append(group);
      for(const key of keys){
      const t=tracks.find(track=>track.key===key);
      if(!t)continue;
      const tasks = t.ids.flatMap(moduleByItems);
      const n = tasks.filter(done).length;
      const card = routing.link("", "/tracks/"+t.key, "trackCard");
      const badge = E("b", {
        go:"Go",systems:"CPU",linux:">_",data:"SQL",containers:"◫",algo:"[ ]",web:"//",
        design:"↳",model:"ER",analytics:"%",reliability:"↻",events:"⇄",ops:"↗",git:"±",python:"Py"
      }[t.key], "badge " + t.key);
      const title = E("div","","cardTitle");
      title.append(badge,E("h2", t.name),E("i","→"));
      const counts = E("div","","counts");
      counts.append(E("span", "Уроки · " + t.ids.length));
      if (!state.reading) counts.append(E("span", n + " / " + tasks.length + " заданий"));
      else counts.append(E("span", "Задания · " + tasks.length));
      card.append(title,E("p",t.description),counts);
      if (!state.reading) {
        const meter = E("progress");
        meter.max = tasks.length;
        meter.value = n;
        meter.setAttribute("aria-label",t.name);
        card.append(meter);
      }
      grid.append(card);
      }
    }
    input.oninput = () => {
      routing.rememberSearch(input.value);
      const q = lessonText.fold(input.value);
      groups.hidden = !!q;
      results.replaceChildren();
      if (!q) return;
      for(const t of tracks)if(lessonText.fold(t.name+" "+t.title).includes(q))
        results.append(routing.link("Направление · "+t.name,"/tracks/"+t.key,"lessonLink"));
      const ranked=[];
      for(const m of state.modules){
        const hits=m.items.filter(t=>lessonText.fold(t.title).includes(q));
        const title=lessonText.fold(m.title).includes(q) || q===m.id;
        const summary=lessonText.fold(m.summary).includes(q);
        const match=q.length>=2 ? lessonText.find(m,q) : null;
        if(!title && !hits.length && !summary && !match)continue;
        ranked.push({m,hits,match,rank:title?0:hits.length?1:summary?2:3});
      }
      for(const {m,hits,match} of ranked.sort((a,b)=>a.rank-b.rank)){
        const url=match ? lessonText.path(m,null,q) : routing.lessonPath(m);
        const line=routing.link("",url,"searchLesson");
        line.append(E("small",trackFor(m).name),E("b",m.title));
        if(match) line.append(lessonText.snippet(match,q));
        results.append(line);
        for(const t of hits)results.append(routing.link(t.title,routing.taskPath(t),"hit"));
      }
      if (!results.children.length)
        results.append(E("p", "Совпадений нет. Попробуй другое название."));
    };
    const header=E("div","","sectionTitle");
    header.append(E("h2","Направления"),input);
    results.setAttribute("aria-live","polite");
    this.append(header,results,groups);
  }
});
