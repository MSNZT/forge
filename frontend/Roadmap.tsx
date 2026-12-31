import {useState,useLayoutEffect} from "react"

type Node={id:string;title:string;route:string;goal:string;solved:number;total:number;requires:string[];environment:string}
export type MapProps={type:"map";lessons:Node[];open:(id:string)=>void}
export function Roadmap({lessons,open}:MapProps){
  const [filter,pick]=useState("Все ветки")
  const [target,focus]=useState("")
  const byId=new Map(lessons.map(l=>[l.id,l]))
  const routes=Array.from(new Set(lessons.map(l=>l.route)))
  const complete=(id:string)=>{const l=byId.get(id);return !!l&&l.solved===l.total}
  const visible=lessons.filter(l=>filter==="Все ветки"||l.route===filter||
    (filter==="С нуля"&&!l.requires.length)||
    (filter==="База пройдена"&&l.requires.every(complete)&&!complete(l.id)))
  useLayoutEffect(()=>{
    if(!target)return
    const node=document.getElementById("node"+target)
    node?.scrollIntoView({block:"center"})
    node?.querySelector<HTMLButtonElement>(".nodeTitle")?.focus({preventScroll:true})
  },[target])
  return <>
    <div className="chips">{["Все ветки","С нуля","База пройдена",...routes].map(name=>
      <button key={name} className={name===filter?"picked":""} aria-pressed={name===filter}
        onClick={()=>{focus("");pick(name)}}>{name}</button>)}</div>
    <div className="roads">
      {!visible.length&&<p>В этой выборке нет незавершённых модулей.</p>}
      {routes.map(route=>{
        const list=visible.filter(l=>l.route===route)
        if(!list.length)return null
        return <section className="road" key={route}>
          <small>{list.reduce((n,l)=>n+l.solved,0)} / {list.reduce((n,l)=>n+l.total,0)} задач</small>
          <h2>{route}</h2><p>{list[0].goal}</p>
          {list.map(l=><div key={l.id} id={"node"+l.id} className={"node"+(target===l.id?" flash":"")}>
            <button className="nodeTitle" onClick={()=>open(l.id)}>{l.title}</button>
            <small>{l.solved}/{l.total}{l.environment&&" · "+l.environment}</small>
            <div className="deps"><span>{l.requires.length?"После":"Можно отдельно"}</span>
              {l.requires.map(id=><button key={id} className={complete(id)?"ready":""}
                onClick={()=>{pick("Все ветки");focus(id)}}>{byId.get(id)?.title}</button>)}
            </div>
          </div>)}
        </section>
      })}
    </div>
  </>
}
