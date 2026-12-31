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
    return [(start>55?"…":"")+match.raw.slice(Math.max(start-55,0),start),
      match.raw.slice(start,end),match.raw.slice(end,end+88)+(end+88<match.raw.length?"…":"")];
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


function mountCatalogue(host,plan){
  const courses=tracks.map(t=>{
    const tasks=t.ids.flatMap(moduleByItems);
    return {key:t.key,name:t.name,description:t.description,lessons:t.ids.length,
      total:tasks.length,passed:tasks.filter(done).length};
  });
  ForgeTask.mountLibrary(host,{
    plan,courses,reading:!!state.reading,remember:value=>routing.rememberSearch(value),
    search(value){
      const q=lessonText.fold(value);
      const results=tracks.filter(t=>lessonText.fold(t.name+" "+t.title).includes(q))
        .map(t=>({title:"Направление · "+t.name,href:"/tracks/"+t.key,kind:"lessonLink"}));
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
        results.push({title:m.title,track:trackFor(m).name,href:url,kind:"searchLesson",
          excerpt:match ? lessonText.snippet(match,q) : undefined});
        for(const t of hits)results.push({title:t.title,href:routing.taskPath(t),kind:"hit"});
      }
      return results;
    }
  });
}
