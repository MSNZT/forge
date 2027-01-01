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

function Welcome({banner,art,courses,reading}:{banner:Banner;art:string;courses:Track[];reading:boolean}){
  const lessons=courses.reduce((n,c)=>n+c.lessons,0)
  const tasks=courses.reduce((n,c)=>n+c.total,0)
  const first="first" in banner
  return <section className="resumeCard hero">
    <div className="heroCopy">
      <span className="heroBadge"><Terminal size={15} aria-hidden/> Практика в реальном окружении</span>
      {first ? <>
        <h1>Освой бэкенд на Go <em>через практику</em></h1>
        <p>Пиши код в редакторе, проверяй его в настоящем Go-контейнере, разбирай отказы PostgreSQL, Docker и HTTP. Начни с первой функции — остальное подстроится под твой ритм.</p>
        <div className="heroActions">
          <a className="routeLink cta" {...link(banner.first)}>Начать первый урок <ArrowUpRight size={17} aria-hidden/></a>
          <a className="routeLink back" {...link("/careers/backend")}>Программа Go-бэкенда</a>
        </div>
      </> : <>
        <small className="heroEyebrow">{banner.track}</small>
        <h1>{banner.title}</h1>
        <p>{banner.description}</p>
        <div className="heroActions">
          <button className="cta" onClick={banner.resume}>{banner.label} <ArrowUpRight size={17} aria-hidden/></button>
        </div>
      </>}
      <dl className="heroStats">
        <div><dt>Направлений</dt><dd>{courses.length}</dd></div>
        <div><dt>Уроков</dt><dd>{lessons}</dd></div>
        <div><dt>Заданий</dt><dd>{tasks}</dd></div>
        <div><dt>Стенды</dt><dd>Go · PG · K8s</dd></div>
      </dl>
    </div>
    <div className="heroVisual" aria-hidden="true">
      <div className="heroWindow">
        <div className="heroWindowBar"><i/><i/><i/><span>forge · lab</span></div>
        <pre><b>$</b>{" go test ./...\n"}<span className="heroOk">ok</span>{"  example.test/orders  0.42s\n"}<b>$</b>{" ./inspect\n"}orders 17 · <span className="heroOk">200 OK</span>{"\n"}events <span className="heroOk">sent</span>{" · redis "}<span className="heroOk">fresh</span></pre>
      </div>
      <img className="heroArt" src={art} alt=""/>
    </div>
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
      <div className="sectionLead"><small>Учебная карта</small><h2>Направления</h2><p>Выбери тему или продолжай с того места, где остановился. Theory, практика и проверка собраны в одном уроке.</p></div>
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
    {props.banner && <Welcome banner={props.banner} art={props.art} courses={props.courses} reading={props.reading}/>}
    {props.training && <NextPractice training={props.training}/>}
    <section className="courseLibrary"><Library {...props}/></section>
  </>))
}

export function mountCourse(host:HTMLElement,props:TrackProps){
  const next=root=createRoot(host)
  flushSync(()=>next.render(<Syllabus {...props}/>))
}
