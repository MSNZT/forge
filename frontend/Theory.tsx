import {Snippet,CodeLesson} from "./Snippet"
import {algorithmLab} from "./Algorithms"
import {checkoutExperiment} from "./Checkout"
import {postgresExperiment} from "./Postgres"
import {goRuntimeLab as runtime} from "./Runtime"
import {dataExample} from "./Tables"
import {GitLab,IntegrationGraph} from "./GitLabs"
import {Rental} from "./Rental"
import {dataLab} from "./DataLabs"
import {operation} from "./Operations"
import {Playback,HeapBudget,MemoryPages,type Scenario,type Timeline} from "./Playback"
import {SearchCost,RevenueRanks,ServiceFlow,ProxyPath,CacheCost} from "./Simulations"
import {LessonFigure,RevenueExample} from "./Figures"
import {serviceModels} from "./serviceModels"
import {Fragment,useLayoutEffect,useRef,useState} from "react"
import {DataExample,GitIndex,GoExample,Ticket,type GoModel} from "./Examples"

type Pair=[string,string]
type Intro={story:string;example:string;language?:string;walk:string;bridges?:Pair[]
  prompt:string;options:string[];correct:number;why:string}
type Lesson={
  pgLab?:boolean;capstone?:boolean
  id:string;theory:string;intro:Intro;opening?:string[][];links:string[]
  guide?:[string,string,string,string,number][]
  example:{name:string;code:string;why:string;question:string;answer:string}
  headings?:string[];exampleAfter?:number;traceAfter?:number;algorithmReason?:Pair
  readingSections?:[string,string,string?][];algorithmSections?:Pair[]
  chapters?:{title:string;blocks:string[]}[];trace?:Timeline & {after?:number;exampleAfter?:number}
  application?:Pair;reasonCheck?:{question:string;answer:string}
  caseStudy?:{title:string;prompt:string;explanation:string}
  figure?:{kind:string;after:number}
}
type Stage="opening"|"before"|"explain"|"after"|"experiment"|"algorithm"
export type TheoryProps={
  runExample?:import("./GoPlayground").Runner
  lesson:Lesson;coach?:{title:string;intro:string;question:string;code:string;why:string}
  deps:{title:string;open:()=>void}[];model?:GoModel
  format:(node:HTMLElement)=>void
}

function Reveal({label,text,format,style}:{label:string;text:string;format:TheoryProps["format"];style?:string}){
  const [shown,show]=useState(false)
  const ref=useRef<HTMLParagraphElement>(null)
  useLayoutEffect(()=>{if(ref.current)format(ref.current)},[shown,format])
  return shown?<p className={style} ref={ref}>{text}</p>:
    <button className="thinkAction" onClick={()=>show(true)}>{label}</button>
}
function Prediction({x,format}:{x:Intro;format:TheoryProps["format"]}){
  const [choice,choose]=useState<number>()
  const ref=useRef<HTMLParagraphElement>(null)
  useLayoutEffect(()=>{if(ref.current&&choice!==undefined)format(ref.current)},[choice,format])
  return <>
    <div className="primer"><p className="goal">{x.story}</p><Snippet primer data-lang={x.language}>{x.example}</Snippet><p>{x.walk}</p></div>
    <section className="reasoning"><h3>{x.prompt}</h3>
      {x.options.map((option,i)=><button key={i} disabled={choice!==undefined}
        className={"thinkAction"+(choice!==undefined&&i===x.correct?" correct":"")}
        onClick={()=>choose(i)}>{option}</button>)}
      <p role="status" ref={ref}>{choice===undefined?"":(choice===x.correct?"Верно. ":"Правильный ответ — "+x.options[x.correct]+". ")+x.why}</p>
    </section>
  </>
}
function Term({pair:[name,text]}:{pair:Pair}){
  return <section className="concept"><h3>{name}</h3><p>{text}</p></section>
}
function Paragraph({text}:{text:string}){
  const transcript=text.startsWith("$ ")
  return transcript||text.startsWith("    ")?<Snippet className={transcript?"transcript":undefined}>{text.replace(/^    /gm,"")}</Snippet>:<p>{text}</p>
}
const servicePositions:Record<string,number>={"02":3,"03":1,"04":2,"05":5,"06":4,"07":2,17:6,10:3,38:6,73:3,98:12,101:3,"08":7,12:3,13:2,15:3,36:8,37:8,39:10,54:2,55:2,66:4,80:2,59:4,72:3}
const commandLessons=new Set("18 31 61 63 67 72 74 115 117 118 119 120 98 99 100 101 104".split(" "))
const runtimeModels:Record<string,()=>Scenario>={
  "opening:69:3":runtime.scheduler,"opening:69:6":runtime.garbage,
  "before:36:4":runtime.channel,"after:125:12":runtime.slots,
  "after:126:8":runtime.ack,"after:127:11":runtime.prune
}
function experimentModel(m:Lesson){
  if(m.capstone)return checkoutExperiment(m.id)
  if(m.pgLab)return postgresExperiment(m.id)
  return m.trace
}

export function Theory({lesson:m,runExample,coach,deps,model,format}:TheoryProps){
  const x=m.example,terms=m.intro.bridges||[],parts=m.theory.split("\n\n")
  const serviceAt=Math.min(servicePositions[m.id]||1,parts.length)
  function experiment(i:number){
    return serviceModels[m.id] && !m.trace && !m.pgLab && !m.capstone
      ? <ServiceFlow key={m.id} id={m.id}/> : widget("experiment",i)
  }
  function widget(stage:Stage,i:number){
    if(stage==="explain"&&m.id==="42"&&i===2)return <SearchCost/>
    if(stage==="explain"&&m.id==="21"&&i===7)return <RevenueRanks/>
    if(stage==="opening"&&m.id==="69"&&i===7)return <HeapBudget/>
    if(stage==="after"&&m.id==="121"&&i===12)return <MemoryPages/>
    const demo=dataLab(stage,m.id,i) || (stage==="explain"&&operation(m.id,i))
    if(demo)return demo
    const source=stage==="algorithm"?algorithmLab(m.id):
      stage==="experiment"?experimentModel(m):runtimeModels[stage+":"+m.id+":"+i]?.()
    if(source)return <Playback key={m.id+stage+i} source={source} id={m.id}/>
    if(stage==="explain"&&m.id==="146"&&i===8)return <IntegrationGraph/>
    if(stage==="experiment"){
      if(["112","113","114","146"].includes(m.id))return <GitLab key={m.id} id={m.id}/>
      if(Number(m.id)>=106&&Number(m.id)<=111)return <Rental key={m.id} id={m.id}/>
    }
    return null
  }
  const example=<><Snippet data-commands={Number(m.id)<=16||commandLessons.has(m.id)?"true":undefined}>{x.code}</Snippet><p>{x.why}</p></>
  function explain(i:number){
    const data=dataExample(m.id,i)
    return <>
      {m.traceAfter===i&&<>{widget("algorithm",i)}
        {m.algorithmReason&&<section className="lessonSectionBlock"><h3>{m.algorithmReason[0]}</h3><p>{m.algorithmReason[1]}</p></section>}</>}
      {data&&<DataExample data={data}/>}
      {widget("explain",i)}
      {m.guide?.map(([title,body,sample,walk,after],j)=>after===i&&<Fragment key={j}>
        <h3 className="exampleCaption">{title}</h3><p>{body}</p>
        {sample&&<Snippet className={sample.startsWith("$ ")?"transcript":undefined}>{sample}</Snippet>}{walk&&<p>{walk}</p>}
      </Fragment>)}
    </>
  }
  const position=m.exampleAfter||examplePositions[m.id]||1
  const concepts=(from:number)=>terms.slice(from).map((pair,i)=><Term key={i} pair={pair}/>)
  function body(){
    if(m.algorithmSections)return m.algorithmSections.map(([title,text],i)=><Fragment key={i}>
      <h2>{title}</h2><p>{text}</p>{i+1===m.exampleAfter&&example}{explain(i+1)}
    </Fragment>)
    if(m.readingSections)return m.readingSections.map(([title,text,commands],i)=><Fragment key={i}>
      <h2>{title}</h2><p>{text}</p>{commands&&<Snippet className="transcript">{commands}</Snippet>}
      {i+1===(m.trace?.after??1)&&experiment(i+1)}
      {i+1===(m.trace?.exampleAfter??2)&&example}{explain(i+1)}{widget("after",i+1)}
      {m.figure?.after===i+1&&<LessonFigure kind={m.figure.kind}/>}
    </Fragment>)
    if(m.chapters)return <>{concepts(0)}{m.chapters.map(({title,blocks},i)=><Fragment key={i}>
      <h2>{title}</h2>{blocks.map((text,j)=><Paragraph key={j} text={text}/>)}
      {m.id==="01"&&title==="Перезапись и добавление строк"&&experiment(i+1)}
      {m.id==="09"&&i===2&&<GitIndex/>}{explain(i+1)}
      {m.figure?.after===i+1&&<LessonFigure kind={m.figure.kind}/>}
    </Fragment>)}<h3>{x.name}</h3>{example}</>
    return <>{parts.map((text,i)=><Fragment key={i}>
      {m.headings?.[i]&&<h2 className="lessonSection">{m.headings[i]}</h2>}<p>{text}</p>
      {terms[i]&&<Term pair={terms[i]}/>}
      {i+1===position&&example}
      {m.id==="76"&&i===1&&<Ticket/>}{widget("before",i+1)}
      {explain(i+1)}{widget("after",i+1)}
      {m.id==="98"&&i===3&&<CacheCost/>}
      {m.id==="148"&&i===0&&<RevenueExample/>}
      {m.figure?.after===i+1&&<LessonFigure kind={m.figure.kind}/>}
      {m.id==="32"&&i===1&&<ProxyPath/>}
      {serviceModels[m.id]&&i+1===serviceAt&&experiment(i+1)}
      {model?.after===i+1&&<GoExample model={model}/>}
    </Fragment>)}{concepts(parts.length)}</>
  }
  const c=m.caseStudy
  return <CodeLesson.Provider value={{...m,theoryView:true,runExample}}>
    {m.opening&&<section className="lessonOpening">{m.opening.map(([heading,...paragraphs],i)=><Fragment key={i}>
      {heading&&<h3>{heading}</h3>}
      {paragraphs.map((text,j)=>{
        const sample=text.match(/^>(\w+) ([\s\S]+)$/)
        return sample?<Snippet key={j} data-lang={sample[1]}>{sample[2]}</Snippet>:<p key={j}>{text}</p>
      })}{widget("opening",i)}
    </Fragment>)}</section>}
    {explain(0)}{widget("before",0)}{body()}
    {m.application&&<section className="lessonSectionBlock"><h3>{m.application[0]}</h3><p>{m.application[1]}</p></section>}
    {!coach&&m.algorithmSections&&terms.map(pair=><Term key={pair[0]} pair={pair}/>)}
    <Prediction x={m.intro} format={format}/>
    {m.reasonCheck&&<section className="lessonSectionBlock"><h3>Проверка рассуждения</h3><p>{m.reasonCheck.question}</p>
      <small>Назови правило, пройди пример по шагам и укажи, когда правило перестаёт работать.</small>
      <Reveal label="Сверить объяснение" text={m.reasonCheck.answer} format={format}/></section>}
    {c&&<section className="caseStudy"><small>СИТУАЦИЯ ИЗ ПРАКТИКИ</small><h2>{c.title}</h2>
      <p>{c.prompt}</p><Reveal label="Сверить рассуждение" style="explanation" text={c.explanation} format={format}/></section>}
    {x.question&&x.question!==coach?.question&&<section className="lessonSectionBlock"><h3>{x.question}</h3>
      <Reveal label="Сверить ответ" text={x.answer} format={format}/></section>}
    {coach&&<section className="lessonSectionBlock"><h3>{coach.title}</h3><p>{coach.intro}</p><Snippet>{coach.code}</Snippet><p>{coach.why}</p></section>}
    {!!deps.length&&<section className="lessonSectionBlock"><h3>Связанные темы</h3>
      {deps.map(d=><button key={d.title} className="topicLink" onClick={d.open}>{d.title} →</button>)}</section>}
    {!!m.links?.length&&<section className="lessonSectionBlock"><h3>Документация</h3>
      {m.links.map(url=><a key={url} className="reference" href={url} target="_blank" rel="noopener noreferrer">
        {url==="https://go.dev/tour/basics/4"?"Функции в интерактивном учебнике Go":new URL(url).hostname+" / "+url.split("/").filter(Boolean).pop()}
      </a>)}</section>}
  </CodeLesson.Provider>
}

const examplePositions:Record<string,number>={
        91:2, 92:3, 21:5, 22:5, 52:4, 102:4, 103:3, 10:2, 12:2, 13:2, 14:2, 15:2, 16:2, 18:3, 35:8, 36:8, 37:3, 83:8, 84:3, 69:7, 38:12, 73:5, 39:4, 40:5, 41:6, 70:5, 60:5, 55:2, 56:2,
        57:2, 58:3, 59:2, 63:3, 65:4, 66:2, 67:2, 68:2, 71:3, 72:2, 74:2, 77:3, 78:7, 79:5, 88:6, 34:4, 81:2, 82:2,
        85:4, 86:2, 87:2, 93:3, 95:3, 96:3, 97:2, 98:8, 99:2, 104:5
      }
