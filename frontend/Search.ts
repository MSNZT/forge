import type {TheoryProps} from "./Theory"
import type {Hit} from "./Library"
import type {createNavigation} from "./Navigation"

type Lesson=TheoryProps["lesson"]&{title:string;summary:string;items:{id:string;title:string}[]}
type Track={name:string;title?:string;key:string}
type Passage={raw:string;folded:string}
type Routes=ReturnType<typeof createNavigation>
type Index={
  tracks:Track[];modules:Lesson[];coaching:Record<string,TheoryProps["coach"]>
  route:()=>Routes;trackFor:(lesson:Lesson)=>Track
}

export function createSearch({tracks,modules,coaching,route,trackFor}:Index){
  const cache=new WeakMap<Lesson,Passage[]>()
  const clean = (s:string) => s.replace(/\s+/gu," ").trim();
  const fold = (s:string) => clean(s).toLowerCase().replaceAll("ё","е");
  function passages(m:Lesson):Passage[]{
    const cached=cache.get(m)
    if(cached)return cached
    const i=m.intro, coach=coaching[m.id];
    const fields:unknown[]=[
      m.opening?.flat().map(text=>text.replace(/^>\w+ /,"")),i.story,i.example,i.walk,i.bridges,i.prompt,
      m.headings,m.guide?.map(g=>g.slice(0,4)),
      m.chapters?.map(c=>[c.title,c.blocks]) || m.readingSections ||
        m.algorithmSections || m.theory.split("\n\n"),
      m.algorithmReason,m.application,m.reasonCheck?.question,m.example.code,m.example.why,
      m.caseStudy?.title,m.caseStudy?.prompt,coach?.title,coach?.intro,coach?.code,coach?.why
    ];
    const rows=fields.flat(Infinity).filter((s):s is string=>typeof s==="string" && !!s.trim())
      .map(s=>({raw:clean(s), folded:fold(s)}));
    cache.set(m,rows);
    return rows;
  }
  function find(m:Lesson,query:string){
    const q=fold(query);
    if(!q)return null;
    return passages(m).find(p=>p.folded.includes(q));
  }
  function path(m:Lesson,role:Parameters<Routes["lessonPath"]>[1],query:string){
    const url=route().lessonPath(m,role);
    return url+(url.includes("?")?"&":"?")+"find="+encodeURIComponent(query);
  }
  function snippet(match:Passage,q:string):[string,string,string]{
    const start=match.folded.indexOf(fold(q)),end=start+fold(q).length;
    return [(start>55?"…":"")+match.raw.slice(Math.max(start-55,0),start),
      match.raw.slice(start,end),match.raw.slice(end,end+88)+(end+88<match.raw.length?"…":"")];
  }
  function focus(query:string){
    const q=fold(query);
    if(!q)return;
    const found=Array.from(document.querySelectorAll<HTMLElement>("#read h2,#read h3,#read p,#read pre"))
      .find(node=>fold(node.textContent||"").includes(q));
    if(!found)return;
    found.classList.add("foundPassage");
    found.tabIndex=-1;
    found.focus({preventScroll:true});
    found.scrollIntoView({block:"center",inline:"nearest"});
  }
  function search(value:string):Hit[]{
      const q=fold(value);
      const results:Hit[]=tracks.filter(t=>fold(t.name+" "+(t.title||"")).includes(q))
        .map<Hit>(t=>({title:"Направление · "+t.name,href:"/tracks/"+t.key,kind:"lessonLink"}));
      const ranked=[];
      for(const m of modules){
        const hits=m.items.filter(t=>fold(t.title).includes(q));
        const title=fold(m.title).includes(q) || q===m.id;
        const summary=fold(m.summary).includes(q);
        const match=q.length>=2 ? find(m,q) : null;
        if(!title && !hits.length && !summary && !match)continue;
        ranked.push({m,hits,match,rank:title?0:hits.length?1:summary?2:3});
      }
      for(const {m,hits,match} of ranked.sort((a,b)=>a.rank-b.rank)){
        const url=match ? path(m,null,q) : route().lessonPath(m);
        results.push({title:m.title,track:trackFor(m).name,href:url,kind:"searchLesson",
          excerpt:match ? snippet(match,q) : undefined});
        for(const t of hits)results.push({title:t.title,href:route().taskPath(t),kind:"hit"});
      }
      return results
  }
  return {find,fold,path,focus,search}
}
