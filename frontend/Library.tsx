import {NextPractice,type Training} from "./NextPractice"
import {href,link} from "./Navigation"
import {Course as Syllabus,type TrackProps} from "./Course"
import {StudyPlan,type Career} from "./Careers"
import {useState,useRef,useEffect} from "react"
import {createRoot,type Root} from "react-dom/client"
import {flushSync} from "react-dom"
import {CodeXml,Cpu,Terminal,Database,Boxes,Workflow,Globe,Network,Table2,
  ChartColumn,Activity,MessagesSquare,Server,GitBranch,BookOpen,ArrowUpRight,Search,ArrowRight,Play,CheckCircle2} from "lucide-react"

type Track={key:string;name:string;description:string;lessons:number;total:number;passed:number}
export type Hit={href:string;title:string;kind:"lessonLink"|"searchLesson"|"hit";track?:string;excerpt?:[string,string,string]}
type Banner={first:string}|{solved:number;total:number;title:string;description:string;track:string;label:string;resume:()=>void}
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

function Course({course:c,reading,family}:{course:Track;reading:boolean;family:number}){
  const Icon=icons[c.key]||BookOpen
  const path="/tracks/"+c.key
  return <a className="routeLink trackCard" data-family={family} data-track={c.key} data-finished={c.passed===c.total} data-forge={path} href={href(path)}>
    <div className="cardTitle">
      <span className="badge"><Icon size={22} strokeWidth={1.8} aria-hidden/></span>
      <h2>{c.name}</h2>
      {c.passed===c.total&&!reading?<CheckCircle2 className="openArrow" size={20} aria-label="Пройдено"/>:<ArrowUpRight className="openArrow" size={19} aria-hidden/>}
    </div>
    <p>{c.description}</p>
    <div className="counts"><span><BookOpen size={15} aria-hidden/> {c.lessons} {noun(c.lessons,"урок","урока","уроков")}</span>
      <span>{reading||!c.passed?c.total+" "+noun(c.total,"задача","задачи","задач"):`Решено ${c.passed} из ${c.total}`}</span>
    </div>
    {!reading && <progress max={c.total} value={c.passed} aria-label={c.name}/>}
  </a>
}

const plural=new Intl.PluralRules("ru")
function noun(n:number,one:string,few:string,many:string){
  const form=plural.select(n)
  return form==="one"?one:form==="few"?few:many
}

function Welcome({banner,art}:{banner:Banner;art:string}){
  return <section className="focusLesson">
    <div className="focusCopy">{"first" in banner ? <>
      <small>Go-бэкенд · первый урок</small>
      <h1>Первая функция на Go</h1>
      <p>Разберись, как функция получает данные и возвращает результат. Затем рассчитай стоимость билетов в редакторе.</p>
      <a className="routeLink cta" {...link(banner.first)}><Play size={16} fill="currentColor" aria-hidden/> Начать урок</a>
      <a className="routeLink back" {...link("/careers/backend")}>Весь маршрут <ArrowRight size={16} aria-hidden/></a>
    </> : <>
      <small>{banner.track}</small>
      <h1>{banner.title}</h1>
      <p>{banner.description}</p>
      <div className="focusCount"><progress value={banner.solved} max={banner.total} aria-label="Прогресс урока"/>{banner.solved} из {banner.total} заданий</div>
      <button className="cta" onClick={banner.resume}><Play size={15} fill="currentColor" aria-hidden/> {banner.label.replace(/ →$/,"")}</button>
    </>}</div>
    <img src={art} alt=""/>
  </section>
}

function Library({query:initial="",courses,reading,search,remember}:Props){
  const [query,setQuery]=useState(initial)
  const field=useRef<HTMLInputElement>(null)
  useEffect(()=>{
    function searchKey(e:KeyboardEvent){
      if(e.key==="Escape"&&document.activeElement===field.current&&!field.current?.value){field.current?.blur();return}
      if(e.key!=="/"||e.ctrlKey||e.altKey||e.metaKey||e.isComposing||e.defaultPrevented||
        (e.target instanceof Element&&e.target.closest("input,textarea,select,[contenteditable]"))||
        document.querySelector("dialog[open]")||!document.body.classList.contains("portal"))return
      e.preventDefault()
      field.current?.focus()
      field.current?.select()
    }
    document.addEventListener("keydown",searchKey)
    return ()=>document.removeEventListener("keydown",searchKey)
  },[])
  const [group,selectGroup]=useState("")
  const hits=query.trim()?search(query):null
  const extra=courses.filter(c=>!planned.has(c.key)).map(c=>c.key)
  const sections:[string,string[]][]=[...groups,["Другие направления",extra]]
  return <>

    <div className="sectionTitle">
      <h2>Направления <span className="catalogSize">{courses.length}</span></h2>
      <label className="librarySearch"><Search size={18} aria-hidden/>
        <input type="search" ref={field} aria-keyshortcuts="/" defaultValue={initial} placeholder="Урок, термин или задача" aria-label="Урок, термин или задача"
          onInput={e=>{const value=e.currentTarget.value;setQuery(value);remember(value)}}/><kbd aria-hidden>/</kbd>
      </label>
    </div>
    <div className="results" aria-live="polite">
      {hits?.length===0 && <p>Совпадений нет. Попробуй другое название.</p>}
      {hits?.map(hit=><a key={hit.href} className={"routeLink "+hit.kind} data-forge={hit.href} href={href(hit.href)}>
        {hit.track?<><small>{hit.track}</small><b>{hit.title}</b></>:hit.title}
        {hit.excerpt && <span className="passage">{hit.excerpt[0]}<mark>{hit.excerpt[1]}</mark>{hit.excerpt[2]}</span>}
      </a>)}
    </div>
    {!hits && <div className="groupPicker" role="group" aria-label="Группа направлений">
      {["",...sections.filter(([,keys])=>courses.some(c=>keys.includes(c.key))).map(([title])=>title)].map(title=>
        <button key={title} aria-pressed={group===title} onClick={()=>selectGroup(title)}>{title||"Все"}</button>)}
    </div>}
    {!hits && <div className="courseGroups trackGrid">{sections.map(([title,keys],family)=>{
      if(group&&group!==title)return null
      const list=keys.flatMap(key=>courses.filter(c=>c.key===key))
      return list.map(c=><Course key={c.key} course={c} reading={reading} family={family}/>)
    })}</div>}
  </>
}
let root:Root|undefined
export function unmountLibrary(){root?.unmount();root=undefined}
export function mountLibrary(host:HTMLElement,props:Props){
  const next=createRoot(host)
  root=next
  flushSync(()=>next.render(<>
    {(props.banner||props.plan)&&<div className="studyDashboard">
      {props.banner && <Welcome banner={props.banner} art={props.art}/>}
      {props.plan && <StudyPlan role={props.plan}/>}
    </div>}
    {props.training && <NextPractice training={props.training}/>}
    <section className="courseLibrary"><Library {...props}/></section>
  </>))
}

export function mountCourse(host:HTMLElement,props:TrackProps){
  const next=root=createRoot(host)
  flushSync(()=>next.render(<Syllabus {...props}/>))
}
