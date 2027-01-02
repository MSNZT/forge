import {Roadmap,type MapProps} from "./Roadmap"
import {Interview} from "./Interview"
import {areas,shifts,completed,candidates,sample,type Catalog,type Round} from "./Practice"
import {useEffect,useState} from "react"
import {createRoot,type Root} from "react-dom/client"
import {flushSync} from "react-dom"

type Option=[string,string]
type Practice={
  type:"practice";duty:boolean;interview:boolean;reading:boolean
  catalog:Catalog;drafts:Pick<Storage,"getItem"|"setItem">
  preset?:string;lesson:(id:string)=>void
  start:(ids:string[],blind:boolean)=>void
}
type Assessment={
  type:"assessment";missing:string;tasks:{id:string;title:string}[]
  exam:boolean;reading:boolean;start:()=>void
}
type Summary={
  type:"summary";start:number;attempts:number;title:string
  tasks:{id:string;title:string;passed:boolean;checks?:number;current:boolean;open:()=>void}[]
  review:{title:string;open:()=>void}[]
  finishLabel:string;finish:()=>void
}
type Resume={type:"resume";open:()=>void}
type Props=Resume|Practice|Assessment|Summary|MapProps

function options(rows:Option[]){
  return rows.map(([value,label])=><option key={value} value={value}>{label}</option>)
}
function PracticeSetup(p:Practice){
  const [topic,setTopic]=useState(p.interview?"alg":p.preset??"completed")
  const [pool,setPool]=useState("all")
  const [area,setArea]=useState(p.duty && p.preset ? p.preset : "ready")
  const [blind,setBlind]=useState(true)
  const [size,setSize]=useState(p.duty?1:3)
  const c=p.catalog
  const topics:Option[]=[["completed","Пройденные уроки"],["go","Все задачи на Go"],["live","Сервисы и брокеры"]]
  if(c.current)topics.push(["here","Текущий модуль"])
  topics.push(["alg","Алгоритмы на Go"],["any","Вся программа"])
  const unavailable=[!c.engine&&"вложенный Docker",!c.kind&&"kind"].filter(Boolean)
  const ids=candidates(c,p.duty,{topic,pool,area})
  const count=Math.min(ids.length,size)
  const sizes=p.duty?[1,3,5,8,12]:[3,5,10,15]
  const prepared=shifts(c.modules,c.progress,c)
  const show=prepared.filter(d=>area==="both"||area==="ready"||area===d.id)
    .sort((a,b)=>Number(b.ready)-Number(a.ready))
  const current=c.modules.find(m=>m.id===c.current)
  const chosen=c.modules.find(m=>m.id===topic)
  const first=current??c.modules.find(m=>m.id==="76")
  return <><section className="roundSetup">
    <div className="settings">
      {p.duty?<label>Инциденты<select value={area} onChange={e=>setArea(e.target.value)}><option value="ready">Подготовленные темы</option>{options(areas)}</select></label>:<>
        <label className="topicPicker">Что тренировать
          <select value={topic} onChange={e=>{setTopic(e.target.value);if(e.target.value==="completed"&&pool==="todo")setPool("all")}}>
            <optgroup label="Подборки">{options(topics)}</optgroup>
            <optgroup label="Направления">{options(c.tracks.filter(t=>t.key!=="algo").map(t=>["topic:"+t.key,t.name]))}</optgroup>
            <optgroup label="Отдельные уроки">{options(c.modules.map(m=>[m.id,m.title]))}</optgroup>
          </select>
        </label>
        <label>Статус задач<select value={pool} onChange={e=>setPool(e.target.value)}>
          <option value="all">Любые</option><option disabled={topic==="completed"} value="todo">Ещё не сданы</option>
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
    <div className="startRound">
    <p className="roundCount" role="status">{p.reading?"Для запуска открой Forge через bash start.sh.":
      !count&&p.duty&&area==="ready"?"Пока нет подготовленных тем. Пройди указанные уроки или выбери любую смену вручную.":
      !count&&topic==="completed"&&!p.duty&&pool==="all"?"Пока нет доступных завершённых уроков. Можно выбрать тему вручную.":
      !count?"Подходящих задач нет. Измени фильтры.":count<size?
      `По фильтрам доступно только ${count} из ${size}. В серию войдут все подходящие задачи без повторов.`:
      `В серии — ${count}. Всего подходит — ${ids.length}.`}</p>
    {!p.duty && !p.reading && unavailable.length>0 && <p>Исключены задачи, для которых требуется {unavailable.join(" или ")}.</p>}
    <button className="primary" disabled={p.reading||!count} onClick={()=>p.start(sample(ids,count),blind)}>
      {p.duty?"Начать смену":"Начать серию"}
    </button>
    </div>
    {p.duty?<div className="shiftGuide">
      <b>Когда выходить на смену</b>
      <p>Начни с одного инцидента. Найди причину, исправь сбой и повтори запрос клиента. Для первой смены достаточно подготовить одну тему.</p>
      <div className="shiftGrid">{show.map(d=><div key={d.id} data-shift={d.id} data-ready={d.ready}>
        <strong>{d.title}</strong>
        <small>{d.ready?"Можно начинать":d.blocked||"Пройдено уроков · "+(d.total-d.pending.length)+" из "+d.total}</small>
        <p>{d.skill}</p>
        {!!d.pending.length&&<div className="prepLinks">Осталось пройти
          {d.pending.map(m=><button key={m.id} onClick={()=>p.lesson(m.id)}>{m.title} →</button>)}
        </div>}
      </div>)}</div>
    </div>:p.interview?<p>После первых задач на алгоритмы попробуй решить задачу без подсказок. Проговори подход, граничные случаи и сложность до написания кода.</p>:
    <div className="practiceGuide"><b>Когда переходить к практике</b>
      <p>{topic==="completed"&&count?"В подборке только пройденные уроки. Попробуй решить знакомые задачи в другом порядке без подсказок.":topic==="completed"?"Заверши задания одного урока. Затем реши их в другом порядке без подсказок. Сюда попадают только уроки, где зачтены все задания.":chosen&&completed(chosen,c.progress)?"Этот урок пройден. Попробуй решить задачи без подсказок и объяснить свой подход.":"Выбрана ручная подборка. В неё могут попасть задачи из ещё не пройденных уроков."}</p>
      {topic==="completed"&&!count&&pool==="all"&&first&&<button onClick={()=>p.lesson(first.id)}>К уроку «{first.title}» →</button>}
    </div>}
  </section>{p.interview&&<Interview store={p.drafts}/>}</>
}
function AssessmentSetup(p:Assessment){
  return <section className="roundSetup">
    <ol className="assessmentList">{p.tasks.map(t=><li key={t.id}>
      <span>{t.title}</span><small>{p.exam?"Экзамен":"Проверка уровня"}</small>
    </li>)}</ol>
    <p>Здесь отдельные задания. Результат не изменит прогресс в обычной практике.</p>
    {p.missing&&<p role="status">Для этой серии требуется {p.missing}. Запусти стенд на отдельной учебной виртуальной машине.</p>}
    <button className="primary" disabled={p.reading||!!p.missing||!p.tasks.length} onClick={p.start}>
      {p.exam?"Начать экзамен":"Проверить уровень"}
    </button>
  </section>
}
function Timer({start}:{start:number}){
  const [now,setNow]=useState(Date.now)
  useEffect(()=>{
    const timer=window.setInterval(()=>setNow(Date.now()),1000)
    return ()=>window.clearInterval(timer)
  },[])
  const seconds=Math.max(0,Math.floor((now-start)/1000))
  return <>{[Math.floor(seconds/3600),Math.floor(seconds/60)%60,seconds%60]
    .map(n=>String(n).padStart(2,"0")).join(":")}</>
}
function RoundSummary(p:Summary){
  const count=p.tasks.filter(t=>t.passed).length
  const next=p.tasks.find(t=>!t.passed && t.checks)||p.tasks.find(t=>!t.passed)
  return <section className="roundSetup roundSummary">
    <dl>
      <div><dt>Решено</dt><dd>{count} / {p.tasks.length}</dd></div>
      <div><dt>Проверок</dt><dd>{p.attempts}</dd></div>
      <div><dt>Время серии</dt><dd><Timer start={p.start}/></dd></div>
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
  flushSync(()=>view.render(props.type==="resume"?
    <button className="primary" onClick={props.open}>Открыть итоги текущей серии</button>:props.type==="map"?<Roadmap {...props}/>:props.type==="summary"?<RoundSummary {...props}/>:props.type==="practice"?<PracticeSetup {...props}/>:<AssessmentSetup {...props}/>))
}

let bar:Root|undefined
export function clearBar(){
  bar?.unmount()
  bar=undefined
}
export function renderBar(container:HTMLElement,round:Round,summary:()=>void){
  clearBar()
  const host=document.createElement("div")
  container.prepend(host)
  const view=bar=createRoot(host)
  flushSync(()=>view.render(<div className="round">
    <b>{round.kind} · {round.pos+1}/{round.ids.length}</b>
    <span id="clock"><Timer start={round.start}/></span>
    <button onClick={summary}>Итоги</button>
  </div>))
}
