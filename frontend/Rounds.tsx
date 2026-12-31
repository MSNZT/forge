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
type Props=Practice|Assessment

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
let root:Root|undefined
export function clearRound(){root?.unmount();root=undefined}
export function renderRound(panel:HTMLElement,props:Props){
  clearRound()
  const host=document.createElement("div")
  panel.append(host)
  const view=root=createRoot(host)
  flushSync(()=>view.render(props.type==="practice"?<PracticeSetup {...props}/>:<AssessmentSetup {...props}/>))
}
