import {link} from "./Navigation"
import {useState} from "react"
import {createRoot,type Root} from "react-dom/client"
import {flushSync} from "react-dom"
import {ArrowRight,ArrowLeft,CheckCircle2,Circle,CodeXml,Server,Monitor} from "lucide-react"

type Lesson={title:string;path:string;solved:number;total:number}
type Block={name:string;goal:string;passed:boolean;vm:boolean;lessons:Lesson[];path:string}
export type Career={key:string;name:string;result:string;path:string;blocks:Block[]}
type Page={careers:Career[]}|{role:Career;index?:number;remember:(path:string)=>void;assess?:(index:number,exam:boolean)=>void}
function totals(lessons:Lesson[]){
  return lessons.reduce((sum,l)=>({solved:sum.solved+l.solved,total:sum.total+l.total}),{solved:0,total:0})
}
function pendingBlock(role:Career){
  return role.blocks.findIndex(b=>b.lessons.some(l=>l.solved<l.total))
}
export function StudyPlan({role}:{role:Career}){
  const pending=pendingBlock(role)
  const progress=totals(role.blocks.flatMap(b=>b.lessons))
  const start=Math.max(0,Math.min(pending<0?Infinity:pending,role.blocks.length-3))
  return <section className="studyPlan" aria-label="Ближайшие блоки профессии">
    <div className="planHeader"><h2>{role.name}</h2>
      <a className="routeLink back" {...link(role.path)}>Программа →</a>
    </div>
    <div className="routeMeter">
      <progress value={progress.solved} max={progress.total} aria-label="Задачи профессии"/>
      <span>{Math.floor(100*progress.solved/Math.max(1,progress.total))}%</span>
    </div>
    <ol>{role.blocks.slice(start,start+3).map((block,i)=>{
      const index=start+i
      const {solved,total}=totals(block.lessons)
      const parallel=role.key==="backend" && pending===0 && (index===1 || index===2)
      const label=solved===total?"Пройдено":solved?"В работе":
        pending===index?"Следующий блок":parallel?"Параллельно":"Далее"
      return <li key={block.path} className={index===pending?"onPath":undefined}>
        <a className="routeLink" {...link(block.path)}>
          <i aria-hidden>{solved===total?<CheckCircle2 size={17}/>:<Circle size={13}/>}</i>
          <div><small>{label}</small><b>{block.name}</b></div>
          <span aria-label={`Зачтено ${solved} из ${total}`}>{solved}/{total}</span>
        </a>
      </li>
    })}</ol>
  </section>
}
function Progress({role}:{role:Career}){
  const lessons=role.blocks.flatMap(b=>b.lessons)
  const {solved,total}=totals(lessons)
  return <div className="careerProgress">
    <span>Задачи <b>{solved} / {total}</b></span>
    <span>Экзамены <b>{role.blocks.filter(b=>b.passed).length} / {role.blocks.length}</b></span>
    <progress aria-label={"Решённые задачи · "+role.name} value={solved} max={total}/>
  </div>
}
function Directory({careers}:{careers:Career[]}){
  return <>
    <div className="heading"><h1>Профессии</h1>
      <p>Выбери программу по практической цели. Если урок встречается в обоих маршрутах, решённые задачи засчитываются в каждом.</p>
    </div>
    <div className="roleCards">{careers.map(role=>{
      const Icon=role.key==="backend"?CodeXml:Server
      return <a key={role.key} className="routeLink roleCard" data-role={role.key} {...link(role.path)}>
        <div className="roleTop"><Icon size={28} aria-hidden/><span>Блоки · {role.blocks.length}</span></div><h2>{role.name}</h2><p>{role.result}</p>
        <Progress role={role}/>
        <span className="careerAction">Смотреть программу <ArrowRight size={17} aria-hidden/></span>
      </a>
    })}</div>
  </>
}
function Program({role,index,remember,assess}:Extract<Page,{role:Career}>){
  const [selected,setSelected]=useState(index)
  const active=pendingBlock(role)
  const next=role.blocks[active]?.lessons.find(l=>l.solved<l.total)
  const go=role.key==="backend"
  return <>
    <a className="routeLink back" {...link("/careers")}><ArrowLeft size={16} aria-hidden/> Все профессии</a>
    <div className="heading careerHeading"><h1>{role.name}</h1><p>{role.result}</p></div>
    <section className="careerIntro">
      <div>
        <h2>{go?"Как устроен бэкенд":"Как команда выпускает изменения"}</h2>
        {go?<><p>Бэкенд принимает запросы, проверяет правила сервиса и меняет данные. Например, два клиента видят одно свободное место. Между чтением остатка и записью заказа другой запрос может успеть купить билет. В итоговом проекте ты защитишь бронирование от такой гонки.</p>
          <p>Начни с функций Go. Linux и Git можно изучать параллельно с языком. После первых запросов SQL переходи к проектированию таблиц, затем подключай базу к HTTP-обработчику.</p></>:
          <><p>DevOps — подход к совместной работе разработки и эксплуатации. Команда определяет, как проверить изменение до выпуска, обнаружить сбой после него и восстановить сервис. Начнёшь с диагностики магазина, где после обновления перестал открываться каталог.</p>
          <p>Сначала исследуй сбой в Bash. Журналы Linux и настройки Nginx помогут проследить путь запроса. Затем упакуй сервис в Docker и изучи управление его копиями в Kubernetes. Для вложенного Docker и kind понадобится учебная виртуальная машина.</p></>}
      </div>
      <div className="careerResume"><Progress role={role}/>
        {next?<><small>{next.solved?"Продолжить урок":"Следующий урок"}</small>
          <a className="routeLink cta" {...link(next.path)}>{next.title}<ArrowRight size={18} aria-hidden/></a></>:
          <strong>Все задачи программы решены</strong>}
      </div>
    </section>
    <div className="programBar">
      <h2>Программа</h2>
      <label>Перейти к блоку
        <select value="" onChange={event=>{
          const id=Number(event.currentTarget.value)
          setSelected(id)
          remember(role.blocks[id].path)
          const section=document.getElementById("phase-"+event.currentTarget.value)
          section?.focus({preventScroll:true})
          section?.scrollIntoView({block:"start"})
        }}>
          <option value="" disabled>Выбрать блок</option>
          {role.blocks.map((b,i)=><option key={b.path} value={i}>{b.name}</option>)}
        </select>
      </label>
    </div>
    <p className="programNote">Уроки открыты в любом порядке. Входная проверка помогает оценить знания, экзамен даёт зачёт за блок. Обе проверки проходят без подсказок.</p>
    {role.blocks.map((block,i)=>{
      const {solved,total}=totals(block.lessons)
      return <section key={block.path} id={"phase-"+i} tabIndex={-1} className={"phase"+(i===(selected??active)?" focus":"")}>
        <div className="phaseTitle">
          <div><a className="routeLink blockName" {...link(block.path)}>{block.name}</a><span>{block.goal}</span></div>
          <em>{solved} / {total} задач<progress value={solved} max={total} aria-label={block.name}/></em>
        </div>
        <div className="blockBody">
          {block.lessons.map(l=>{
            const Icon=l.solved===l.total?CheckCircle2:Circle
            return <a key={l.path} className={"routeLink lessonLink"+(l===next?" upNext":"")} {...link(l.path)}>
              <Icon size={16} aria-hidden/><b>{l.title}</b><em>{l.solved} / {l.total}</em>
            </a>
          })}
          <div className="blockActions">
            {assess&&<><button onClick={()=>assess(i,false)}>Проверить уровень</button>
              <button onClick={()=>assess(i,true)}>{block.passed?"Пересдать экзамен":"Экзамен"}</button></>}
            {block.passed&&<span>Экзамен сдан</span>}
            {block.vm&&<span><Monitor size={15} aria-hidden/> Нужна учебная VM</span>}
          </div>
        </div>
      </section>
    })}
  </>
}
let root:Root|undefined
export function clearCareers(){root?.unmount();root=undefined}
export function renderCareers(host:HTMLElement,page:Page){
  const view=root=createRoot(host)
  flushSync(()=>view.render("careers" in page?<Directory {...page}/>:<Program {...page}/>))
  if("index" in page && page.index!==undefined)
    document.getElementById("phase-"+page.index)?.scrollIntoView({block:"start"})
}
