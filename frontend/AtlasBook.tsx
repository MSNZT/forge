import {Snippet,CodeLesson} from "./Snippet"
import {useLayoutEffect,useRef,useState} from "react"
import {flushSync} from "react-dom"
import {createRoot} from "react-dom/client"
import {Theory,type TheoryProps} from "./Theory"

type Task={id:string;title:string;goal:string;visual?:string;starter:string;note:string;hint:string;answer:string}
type Chapter=TheoryProps["lesson"]&{title:string;summary:string;items:Task[]}
type Book={
  chapters:Chapter[];visuals:Record<string,[string,...unknown[]]>
  open:(key:string)=>void;format:TheoryProps["format"]
  decorate:(node:HTMLElement,m:Chapter)=>void
}

function Exercise({task:t,book,m,number,total}:{task:Task;book:Book;m:Chapter;number:number;total:number}){
  const [level,setLevel]=useState(0)
  const key="independent-"+t.id
  const [saved,setSaved]=useState(true)
  const [checked,check]=useState(()=>{
    try{return localStorage.getItem(key)==="1"}catch{return false}
  })
  const solution=useRef<HTMLDivElement>(null)
  useLayoutEffect(()=>{
    if(solution.current)book.decorate(solution.current,m)
  },[level,book,m])
  const visual=t.visual
  return <article>
    <small>ЗАДАЧА {number} / {total}</small><h3>{t.title}</h3><p>{t.goal}</p>
    {visual&&book.visuals[visual]&&<button onClick={()=>book.open(visual)}>▷ {book.visuals[visual][0]}</button>}
    <Snippet data-lang="Go">{t.starter}</Snippet>
    {level>=1&&<p>{t.note}</p>}
    {level>=2&&<p>{t.hint}</p>}
    {level===3?<div ref={solution}><Snippet data-solution="solution.go">{t.answer}</Snippet></div>:
      <button className="bookHint" onClick={()=>setLevel(level+1)}>{["Получить ориентир","Подсказка","Сравнить с решением"][level]}</button>}
    <label><input type="checkbox" checked={checked} onChange={e=>{
      const value=e.target.checked
      check(value)
      try{localStorage.setItem(key,value?"1":"0");setSaved(true)}catch{setSaved(false)}
    }}/>Решил самостоятельно</label>
    {!saved&&<p role="status">Браузер не сохранил отметку. При смене главы она может потеряться.</p>}
  </article>
}

function AtlasBook(book:Book){
  const {chapters,format}=book
  const [index,select]=useState(()=>Math.max(0,chapters.findIndex(m=>m.items.some(t=>t.visual&&t.visual===location.hash.slice(1)))))
  const chapter=useRef<HTMLDivElement>(null)
  const m=chapters[index]
  const total=chapters.reduce((n,c)=>n+c.items.length,0)
  const offset=chapters.slice(0,index).reduce((n,c)=>n+c.items.length,0)
  useLayoutEffect(()=>{
    if(chapter.current)book.decorate(chapter.current,m)
  },[m,book])
  return <>
    <small>GO / {chapters.length} ГЛАВ / {total} ЗАДАЧ</small>
    <h2>От идеи к коду</h2>
    <p>Проследи изменения данных на схеме и напиши решение на Go. Для запуска тестов нужен полный проект Forge. Отметки в этой книге служат для самопроверки.</p>
    <select aria-label="Раздел курса" value={index} onChange={e=>select(e.currentTarget.selectedIndex)}>
      {chapters.map((c,i)=><option key={c.id} value={i}>{i+1} / {chapters.length} · {c.title}</option>)}
    </select>
    <CodeLesson.Provider value={m} key={m.id}><div ref={chapter}>
      <h2>{m.title}</h2><strong>{m.summary}</strong>
      <Theory lesson={m} deps={[]} format={format}/>
      {m.items.map((t,i)=><Exercise key={t.id} task={t} book={book} m={m} number={offset+i+1} total={total}/>)}
      {index+1<chapters.length&&<button onClick={()=>{
        select(index+1)
        document.getElementById("book")?.scrollIntoView()
      }}>Следующая глава →</button>}
    </div></CodeLesson.Provider>
  </>
}

export function mountBook(host:HTMLElement,props:Book){
  const root=createRoot(host)
  flushSync(()=>root.render(<AtlasBook {...props}/>))
  return ()=>root.unmount()
}
