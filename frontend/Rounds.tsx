import {Roadmap,type MapProps} from "./Roadmap"
import {useState} from "react"
import {createRoot,type Root} from "react-dom/client"
import {flushSync} from "react-dom"

type Option=[string,string]
type Selection={topic:string;pool:string;area:string}
type Practice={
  type:"practice";duty:boolean;interview:boolean;reading:boolean
  topics:Option[];lessons:Option[];tracks:Option[]
  candidates:(selection:Selection)=>string[]
  start:(ids:string[],blind:boolean,size:number)=>void
  unavailable:string[]
}
type Assessment={
  type:"assessment";tasks:{id:string;title:string;independent:boolean}[]
  exam:boolean;reading:boolean;start:()=>void
}
type Summary={
  type:"summary";start:number;attempts:number;title:string
  tasks:{id:string;title:string;passed:boolean;checks?:number;current:boolean;open:()=>void}[]
  review:{title:string;open:()=>void}[]
  finishLabel:string;finish:()=>void
}
type Props=Practice|Assessment|Summary|MapProps

const areas:Option[]=[
  ["both","Все инциденты"],["61","HTTP и Linux"],["100","Витрина · PostgreSQL и Redis"],
  ["74","Kafka и RabbitMQ"],["145","Checkout · тревога 503"]
]
function options(rows:Option[]){
  return rows.map(([value,label])=><option key={value} value={value}>{label}</option>)
}
function PracticeSetup(p:Practice){
  const [topic,setTopic]=useState(p.interview?"alg":"go")
  const [pool,setPool]=useState("all")
  const [area,setArea]=useState("both")
  const [blind,setBlind]=useState(p.duty||p.interview)
  const [size,setSize]=useState(p.duty?1:3)
  const ids=p.candidates({topic,pool,area})
  const count=Math.min(ids.length,size)
  const sizes=p.duty?[1,3,5,8,12]:[3,5,10,15]
  return <section className="roundSetup">
    <div className="settings">
      {p.duty?<label>Инциденты<select value={area} onChange={e=>setArea(e.target.value)}>{options(areas)}</select></label>:<>
        <label className="topicPicker">Что тренировать
          <select value={topic} onChange={e=>setTopic(e.target.value)}>
            <optgroup label="Подборки">{options(p.topics)}</optgroup>
            <optgroup label="Направления">{options(p.tracks)}</optgroup>
            <optgroup label="Отдельные уроки">{options(p.lessons)}</optgroup>
          </select>
        </label>
        <label>Статус задач<select value={pool} onChange={e=>setPool(e.target.value)}>
          <option value="all">Любые</option><option value="todo">Ещё не сданы</option>
          <option value="failed">Были ошибки</option><option value="review">Уже решены</option>
        </select></label>
        <label>Помощь<select value={blind?"yes":"no"} onChange={e=>setBlind(e.target.value==="yes")}>
          <option value="yes">Без подсказок и ответов</option><option value="no">С подсказками</option>
        </select></label>
      </>}
      <label>{p.duty?"Инцидентов за смену":"Задач в серии"}<select value={size} onChange={e=>setSize(Number(e.target.value))}>
        {sizes.map(n=><option key={n}>{n}</option>)}
      </select></label>
    </div>
    <p className="roundCount" role="status">{p.reading?"Для запуска открой Forge через bash start.sh.":
      !count?"Подходящих задач нет. Измени фильтры.":count<size?
      `По фильтрам доступно только ${count} из ${size}. В серию войдут все подходящие задачи без повторов.`:
      `В серии — ${count}. Всего подходит — ${ids.length}.`}</p>
    {!p.duty && !p.reading && p.unavailable.length>0 && <p>Исключены задачи, для которых требуется {p.unavailable.join(" или ")}.</p>}
    <button className="primary" disabled={p.reading||!count} onClick={()=>p.start(ids.slice(),blind,count)}>
      {p.duty?"Начать смену":"Начать серию"}
    </button>
  </section>
}
function AssessmentSetup(p:Assessment){
  return <section className="roundSetup">
    <ol className="assessmentList">{p.tasks.map(t=><li key={t.id}>
      <span>{t.title}</span><small>{t.independent?"Отдельное условие":"Из практики"}</small>
    </li>)}</ol>
    {p.tasks.some(t=>t.independent)&&<p>Задачи с отдельными условиями не меняют прогресс в обычной практике.</p>}
    <button className="primary" disabled={p.reading||!p.tasks.length} onClick={p.start}>
      {p.exam?"Начать экзамен":"Проверить уровень"}
    </button>
  </section>
}
function RoundSummary(p:Summary){
  const count=p.tasks.filter(t=>t.passed).length
  const seconds=Math.max(0,Math.floor((Date.now()-p.start)/1000))
  const duration=[Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60]
    .map(n=>String(n).padStart(2,"0")).join(":")
  const next=p.tasks.find(t=>!t.passed && t.checks)||p.tasks.find(t=>!t.passed)
  return <section className="roundSetup roundSummary">
    <dl>
      <div><dt>Решено</dt><dd>{count} / {p.tasks.length}</dd></div>
      <div><dt>Проверок</dt><dd>{p.attempts}</dd></div>
      <div><dt>Время серии</dt><dd>{duration}</dd></div>
    </dl>
    <h2>{p.title}</h2>
    {next&&<button className="primary" onClick={next.open}>Продолжить · {next.title}</button>}
    <ol>{p.tasks.map(t=>{
      const status=t.passed?"Решено":t.checks===undefined?"Не сдано":t.checks?"Есть ошибки":"Без проверки"
      return <li key={t.id}><button onClick={t.open} aria-current={t.current?"step":undefined}>
        <span>{t.title}</span><small data-state={t.passed?"done":t.checks?"retry":"pending"}>
          {status}{t.checks!==undefined && t.checks>0 && " · проверок "+t.checks}
        </small>
      </button></li>
    })}</ol>
    {p.review.length>0&&<>
      <h3>Темы для разбора после завершения серии</h3>
      {p.review.map(r=><button className="reviewTopic" key={r.title} onClick={r.open}>{r.title} →</button>)}
    </>}
    <button className="endRound" onClick={p.finish}>{p.finishLabel}</button>
  </section>
}

let root:Root|undefined
export function clearRound(){root?.unmount();root=undefined}
export function renderRound(panel:HTMLElement,props:Props){
  clearRound()
  const host=document.createElement("div")
  panel.append(host)
  const view=root=createRoot(host)
  flushSync(()=>view.render(props.type==="map"?<Roadmap {...props}/>:props.type==="summary"?<RoundSummary {...props}/>:props.type==="practice"?<PracticeSetup {...props}/>:<AssessmentSetup {...props}/>))
}
