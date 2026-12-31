import {ReadingIndex,type Reading} from "./ReadingIndex"
import {createRoot} from "react-dom/client"
import {flushSync} from "react-dom"
import {BookOpen,ChevronDown,Check} from "lucide-react"

type Entry={id:string;title:string;current:boolean;done:boolean;path?:string;select?:()=>void}
type Lesson={
  id:string;section:string;title:string;open:boolean;current:boolean;match:boolean
  reading?:Reading;count:number;passed:number;path?:string;entries:Entry[]
}
type OutlineProps={lessons:Lesson[];toggle:(id:string)=>void}
const href=(path:string)=>location.protocol==="file:"?"#"+path:path

function TaskLink({entry}:{entry:Entry}){
  const label=<><i className={entry.done?"done":""} aria-hidden>{entry.done&&<Check size={10} strokeWidth={3}/>}</i>{entry.title}</>
  const props={className:"sub"+(entry.current?" active":""),"aria-current":entry.current?"step" as const:undefined,
    "aria-label":entry.title+(entry.done?" · выполнено":"")}
  return entry.path?<a {...props} className={props.className+" routeLink"} data-forge={entry.path} href={href(entry.path)}>{label}</a>:
    <button {...props} onClick={entry.select}>{label}</button>
}

function Outline({lessons,toggle}:OutlineProps){
  if(!lessons.length)return <p role="status">Совпадений нет</p>
  return <>{lessons.map((lesson,index)=><section key={lesson.id}>
    {lesson.section!==lessons[index-1]?.section && <small>{lesson.section}</small>}
    <button className={"unitTitle"+(lesson.current?" current":"")} aria-expanded={lesson.open}
      aria-controls={"unit-"+lesson.id} onClick={()=>toggle(lesson.id)}>
      <span>{lesson.title}</span><em>{lesson.passed}/{lesson.count}</em>
      <ChevronDown size={15} aria-hidden/>
    </button>
    <div id={"unit-"+lesson.id} hidden={!lesson.open}>
      {lesson.reading && <ReadingIndex {...lesson.reading}/> }
      {lesson.path && !lesson.reading && <a className="routeLink sub lessonReading" data-forge={lesson.path} href={href(lesson.path)}>
        <BookOpen size={15} aria-hidden/>{lesson.match?"К совпадению в теории":"Читать урок"}
      </a>}
      {lesson.entries.map(entry=><TaskLink key={entry.id} entry={entry}/>)}
    </div>
  </section>)}</>
}
let root:ReturnType<typeof createRoot>|undefined
export function renderOutline(host:HTMLElement,props:OutlineProps){
  const view=root??=createRoot(host)
  flushSync(()=>view.render(<Outline {...props}/>))
}
