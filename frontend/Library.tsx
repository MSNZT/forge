import {NextPractice,type Training} from "./NextPractice"
import {href,link} from "./Navigation"
import {Course as Syllabus,type TrackProps} from "./Course"
import {StudyPlan,type Career} from "./Careers"
import {useState} from "react"
import {createRoot,type Root} from "react-dom/client"
import {flushSync} from "react-dom"
import {CodeXml,Cpu,Terminal,Database,Boxes,Workflow,Globe,Network,Table2,
  ChartColumn,Activity,MessagesSquare,Server,GitBranch,BookOpen,ArrowUpRight,Search} from "lucide-react"

type Track={key:string;name:string;description:string;lessons:number;total:number;passed:number}
export type Hit={href:string;title:string;kind:"lessonLink"|"searchLesson"|"hit";track?:string;excerpt?:[string,string,string]}
type Banner={first:string}|{title:string;description:string;track:string;label:string;resume:()=>void}
type Props={training?:Training;art:string;banner?:Banner;query?:string;plan?:Career;courses:Track[];reading:boolean;search:(query:string)=>Hit[];remember:(query:string)=>void}
const icons:Record<string,typeof CodeXml>={
  go:CodeXml,systems:Cpu,linux:Terminal,data:Database,containers:Boxes,algo:Workflow,
  web:Globe,design:Network,model:Table2,analytics:ChartColumn,reliability:Activity,
  events:MessagesSquare,ops:Server,git:GitBranch
}
const groups:[string,string[]][]=[
  ["Основы разработки",["go","systems","linux","git","algo"]],
  ["Данные",["data","model","analytics"]],
  ["Сервисы и инфраструктура",["web","containers","ops","reliability"]],
  ["Архитектура и очереди",["design","events"]]
]
const planned=new Set(groups.flatMap(([,keys])=>keys))

function Course({course:c,reading}:{course:Track;reading:boolean}){
  const Icon=icons[c.key]||BookOpen
  const path="/tracks/"+c.key
  return <a className="routeLink trackCard" data-forge={path} href={href(path)}>
    <div className="cardTitle">
      <span className="badge"><Icon size={22} strokeWidth={1.8} aria-hidden/></span>
      <h2>{c.name}</h2><ArrowUpRight className="openArrow" size={18} aria-hidden/>
    </div>
    <p>{c.description}</p>
    <div className="counts"><span>Уроки · {c.lessons}</span>
      <span>{reading?"Задания · "+c.total:`${c.passed} / ${c.total} заданий`}</span>
    </div>
    {!reading && <progress max={c.total} value={c.passed} aria-label={c.name}/>}
  </a>
}

function Welcome({banner,art}:{banner:Banner;art:string}){
  return <section className="resumeCard">
    <div>{"first" in banner ? <>
      <small>Рекомендуемый маршрут · Go-бэкенд</small>
      <h1>Начни с первой функции на Go</h1>
      <p>Посчитай стоимость билетов в редакторе справа. Параллельно осваивай терминал Linux и Git. Базы данных понадобятся, когда начнёшь сохранять заказы.</p>
      <a className="routeLink cta" {...link(banner.first)}>Начать первый урок →</a>
      <a className="routeLink back" {...link("/careers/backend")}>Программа Go-бэкенда</a>
    </> : <>
      <small>{banner.track}</small>
      <h1>{banner.title}</h1>
      <p>{banner.description}</p>
      <button className="cta" onClick={banner.resume}>{banner.label}</button>
    </>}</div>
    <img src={art} alt=""/>
  </section>
}

function Library({query:initial="",plan,courses,reading,search,remember}:Props){
  const [query,setQuery]=useState(initial)
  const hits=query.trim()?search(query):null
  const extra=courses.filter(c=>!planned.has(c.key)).map(c=>c.key)
  const sections:[string,string[]][]=[...groups,["Другие направления",extra]]
  return <>
    {plan && <StudyPlan role={plan}/>}
    <div className="sectionTitle">
      <h2>Направления</h2>
      <label className="librarySearch"><Search size={18} aria-hidden/>
        <input type="search" defaultValue={initial} placeholder="Урок, термин или задача" aria-label="Урок, термин или задача"
          onInput={e=>{const value=e.currentTarget.value;setQuery(value);remember(value)}}/>
      </label>
    </div>
    <div className="results" aria-live="polite">
      {hits?.length===0 && <p>Совпадений нет. Попробуй другое название.</p>}
      {hits?.map(hit=><a key={hit.href} className={"routeLink "+hit.kind} data-forge={hit.href} href={href(hit.href)}>
        {hit.track?<><small>{hit.track}</small><b>{hit.title}</b></>:hit.title}
        {hit.excerpt && <span className="passage">{hit.excerpt[0]}<mark>{hit.excerpt[1]}</mark>{hit.excerpt[2]}</span>}
      </a>)}
    </div>
    {!hits && <div className="courseGroups">{sections.map(([title,keys])=>{
      const list=keys.flatMap(key=>courses.filter(c=>c.key===key))
      return list.length?<section key={title}><h3>{title}</h3><div className="trackGrid">
        {list.map(c=><Course key={c.key} course={c} reading={reading}/>)}
      </div></section>:null
    })}</div>}
  </>
}
let root:Root|undefined
export function unmountLibrary(){root?.unmount();root=undefined}
export function mountLibrary(host:HTMLElement,props:Props){
  const next=createRoot(host)
  root=next
  flushSync(()=>next.render(<>
    {props.banner && <Welcome banner={props.banner} art={props.art}/>}
    {props.training && <NextPractice training={props.training}/>}
    <section className="courseLibrary"><Library {...props}/></section>
  </>))
}

export function mountCourse(host:HTMLElement,props:TrackProps){
  const next=root=createRoot(host)
  flushSync(()=>next.render(<Syllabus {...props}/>))
}
