import {NextPractice,type Training} from "./NextPractice"
import {link} from "./Navigation"
import {useLayoutEffect,useRef,useState} from "react"
import {BookOpen,Check,ArrowLeft,ArrowRight,CheckCircle2} from "lucide-react"

type Task={id:string;title:string;done:boolean;path:string}
type Lesson={id:string;title:string;summary:string;path:string;tasks:Task[]}
export type TrackProps={
  name:string;title:string;description:string;intro:[string,string];model:boolean
  lessons:Lesson[];resume?:{id:string;label:string;path:string}
}
const fold=(s:string)=>s.toLowerCase().replaceAll("ё","е").trim()
function Mark({done}:{done:boolean}){
  return <span className="unitMark" aria-label={done?"Решено":"Не решено"}>{done&&<Check size={14} aria-hidden/>}</span>
}
function Model(){
  return <section className="modelMap">
    <h2>Прокат велосипедов</h2>
    <p>Один клиент может оформить несколько договоров проката. Каждый договор принадлежит одному клиенту. В одном договоре может быть несколько велосипедов.</p>
    <ol>{[["Клиент","client","Один человек"],["Выдача","rental","Один договор"],
      ["Позиция","rental + bike","Один велосипед в договоре"],["Велосипед","bike","Один экземпляр"]].map(([title,key,description])=>
      <li key={key}><strong>{title}</strong><code>{key}</code><span>{description}</span></li>)}</ol>
    <p>Велосипед № 8 можно выдать по договору № 51, а после возврата — по договору № 75. Пары <code>(51, 8)</code> и <code>(75, 8)</code> различны. Повтор пары <code>(51, 8)</code> означал бы, что один экземпляр дважды попал в один договор. Составной ключ позиции исключает такой дубль.</p>
  </section>
}
export function Course(p:TrackProps){
  const [query,search]=useState("")
  const [pending,filter]=useState(false)
  const q=fold(query)
  const all=p.lessons.flatMap(l=>l.tasks)
  const solved=all.filter(t=>t.done).length
  const visible=p.lessons.flatMap(l=>{
    const full=fold(l.title+" "+l.summary).includes(q)
    const tasks=l.tasks.filter(t=>(!pending||!t.done)&&(full||fold(t.title).includes(q)))
    return tasks.length?[{lesson:l,tasks}]:[]
  })
  return <>
    <a className="routeLink back" {...link("/")}><ArrowLeft size={16} aria-hidden/> Все направления</a>
    <div className="heading trackHeading"><small>{p.title}</small><h1>{p.name}</h1><p>{p.description}</p></div>
    <section className="courseIntro"><div><h2>{p.intro[0]}</h2><p>{p.intro[1]}</p></div>
      <div className="courseProgress">
        <span>Решено {solved} из {all.length}</span>
        <progress value={solved} max={all.length} aria-label="Прогресс направления"/>
        {p.resume?<a className="routeLink cta" {...link(p.resume.path)}>{p.resume.label} →</a>:<b>Все задачи решены</b>}
      </div>
    </section>
    {p.model&&<Model/>}
    <div className="courseFilters">
      <h2>Уроки</h2>
      <input type="search" aria-label="Поиск по программе" placeholder="Найти урок или задачу" value={query} onChange={e=>search(e.target.value)}/>
      <button aria-pressed={pending} onClick={()=>filter(v=>!v)}>Осталось решить</button>
      <span role="status">Уроков · {visible.length} из {p.lessons.length}</span>
    </div>
    {!visible.length&&<p>Совпадений нет. <button onClick={()=>{search("");filter(false)}}>Сбросить фильтры</button></p>}
    <div className="syllabus">{visible.map(({lesson:l,tasks})=>{
      const n=l.tasks.filter(t=>t.done).length
      return <article data-complete={n===l.tasks.length} key={l.id} className={"syllabusLesson"+(p.resume?.id===l.id?" currentUnit":"")}>
        <div className="unitBrief"><a className="routeLink unitHead" {...link(l.path)}>
          <div>{p.resume?.id===l.id?<small className="unitLabel">Продолжить здесь</small>:n===l.tasks.length?<small className="unitLabel">Пройдено</small>:null}<h2>{l.title}</h2><p>{l.summary}</p></div>

        </a>
        <div className="unitActions"><a className="routeLink unitTheory" {...link(l.path)}><BookOpen size={16} aria-hidden/> Теория <ArrowRight size={15} aria-hidden/></a>
        </div></div>
        <div className="unitPractice">
          <div className="unitBar"><b>Практика</b>
            <span className="unitStat">{n===l.tasks.length&&<CheckCircle2 size={15} aria-hidden/>}Решено {n} из {l.tasks.length}</span>
          </div>
          <ul className="unitTasks">{tasks.map(t=><li key={t.id}>
          <a className="routeLink unitTask" {...link(t.path)}><Mark done={t.done}/><span>{t.title}</span></a>
        </li>)}</ul></div>
      </article>
    })}</div>
  </>
}

export type Writing={
  type:"notes";title:string;draft:string;save:(value:string)=>void
}|{
  type:"recap";lesson:string;training?:Training;title:string;draft:string;save:(value:string)=>void
  tasks:Task[];reading:boolean;question:string;answer:string;open:(id:string)=>void
  next?:{title:string;summary:string;go:()=>void};block:boolean;endBlock:boolean
  back:()=>void;format:(node:HTMLElement)=>void
}
export function WritingPanel(p:Writing){
  const [value,setValue]=useState(p.draft)
  const [revealed,reveal]=useState(false)
  const answer=useRef<HTMLParagraphElement>(null)
  useLayoutEffect(()=>{if(revealed&&answer.current&&p.type==="recap")p.format(answer.current)},[revealed,p])
  const notes=p.type==="notes"
  const field=<textarea aria-label={notes?"Заметки к заданию":"Мой ответ"} defaultValue={p.draft}
    placeholder={notes?"Что сработало? Как проверить результат в следующий раз?":"Сначала запиши свой ответ. По какому примеру ты бы его проверил?"}
    onInput={e=>{const text=e.currentTarget.value;setValue(text);p.save(text)}}/>
  if(p.type==="notes")return <><p>{p.title}</p>{field}<small>Заметки к заданию сохраняются в этом браузере.</small></>
  const todo=p.tasks.filter(t=>!t.done)
  const practice=!!todo.length&&!p.reading
  return <>
    <h2>{p.reading?"Задания урока":practice?"Осталось закрепить":"Практика пройдена"}</h2>
    <p>{p.reading?"Автоматическая проверка доступна на сайте с Docker.":`Зачтено ${p.tasks.length-todo.length} из ${p.tasks.length}.`}</p>
    {p.tasks.map(t=><button key={t.id} className="bankTask" onClick={()=>p.open(t.id)}><Mark done={t.done}/>{t.title}</button>)}
    {p.training && !todo.length && <NextPractice training={p.training} lesson={p.lesson}/>}
    <h2>Объясни своими словами</h2><p>{p.question}</p>{field}<small>Ответ сохраняется в этом браузере.</small>
    {revealed?<><h3>Разбор</h3><p ref={answer}>{p.answer}</p></>:<button className="thinkAction" disabled={!value.trim()} onClick={()=>reveal(true)}>Сравнить с разбором</button>}
    {practice&&<button className="cta" onClick={()=>p.open(todo[0].id)}>Продолжить практику →</button>}
    {p.endBlock&&p.next&&<button className="back" onClick={p.back}>Программа и экзамен блока</button>}
    {p.next&&<p className="upNext">Дальше · {p.next.summary}</p>}
    <button className={practice?"back":"cta"} onClick={p.next?.go??p.back}>{p.next?"Дальше · "+p.next.title+" →":p.block?"К экзамену блока":"К направлению"}</button>
  </>
}
