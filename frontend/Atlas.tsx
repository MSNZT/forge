import {answers} from "./AtlasAnswers"
import {flushSync} from "react-dom"
import {Fragment,useState,useEffect,useMemo,useCallback} from "react"
import {createRoot} from "react-dom/client"
import {config,trace,type Graph,type Strip} from "../static/atlas.js"

function GraphView({g}:{g:Graph}){
  return <svg viewBox="0 0 560 245" role="img" aria-label="Состояние структуры данных">
    {g.edges.map(([a,b,w],i)=>{
      const [x,y]=g.xy[a],[u,v]=g.xy[b],d=Math.hypot(u-x,v-y)
      const dx=(u-x)/d,dy=(v-y)/d,X=u-21*dx,Y=v-21*dy
      const stroke=g.active===a?"#5346ab":"#91a7c7"
      return <Fragment key={i}>
        <line x1={x} y1={y} x2={X} y2={Y} stroke={stroke} strokeWidth={2.3}/>
        {g.directed&&<polygon fill={stroke} points={[X,Y,X-10*dx+5*dy,Y-10*dy-5*dx,X-10*dx-5*dy,Y-10*dy+5*dx].join(" ")}/>}
        {w!=null&&<text x={(x+u)/2+12*dy} y={(y+v)/2-12*dx} fill="#42516a">{w}</text>}
      </Fragment>
    })}
    {g.xy.map(([x,y],i)=><g key={i}>
      <circle cx={x} cy={y} r={20} fill={g.active===i?"#5346ab":g.done.includes(i)?"#c9cefb":"#e6edf7"}/>
      <text x={x} y={y} fill={g.active===i?"white":"#152842"}>{g.labels[i]}</text>
      {g.sub&&<text x={x-21} y={y+30} fill="#403884">{g.sub[i]===Infinity?"∞":g.sub[i]}</text>}
    </g>)}
  </svg>
}
function Cells({row:r}:{row:Strip}){
  return <div>{r.label&&<div className="label">{r.label}</div>}
    <div className={r.label.startsWith("Стек")?"row stack":"row"}>
      {r.items.map((v,i)=><span key={i} className={"cell "+(r.bad.includes(i)?"bad":r.good.includes(i)?"matched":r.hot.includes(i)?"active":"")}>{String(v)}</span>)}
    </div>
  </div>
}
function Review({id,question}:{id:string;question:string}){
  const [shown,show]=useState(false)
  return <aside className="atlasReview">
    <h3>Проверь себя</h3>
    <p id="question">{question}</p>
    {shown?<div role="status"><strong>Разбор исходного примера</strong><p>{answers[id]}</p></div>:
      <button onClick={()=>show(true)}>Сверить рассуждение</button>}
  </aside>
}
function Atlas({initial}:{initial:string}){
  const [key,setKey]=useState(Object.hasOwn(config,initial)?initial:"brackets")
  const [,example,cost,concept,question]=config[key]
  const [input,edit]=useState(example),[source,apply]=useState(example)
  const [pos,move]=useState(0),[speed,rate]=useState(900),[playing,play]=useState(false)
  const {frames,error}=useMemo(()=>{
    try{return {frames:trace(key,source),error:""}}
    catch(e){return {frames:[],error:e instanceof Error?e.message:"Проверь входные данные."}}
  },[key,source])
  const last=Math.max(0,frames.length-1),frame=frames[pos]
  const seek=useCallback((i:number)=>{play(false);move(Math.max(0,Math.min(last,i)))},[last])
  function run(value:string){edit(value);apply(value);seek(0)}
  function change(name:string){
    if(!Object.hasOwn(config,name))return
    setKey(name)
    run(config[name][1])
    if(parent!==window)parent.postMessage({forgeAlgorithm:name},"*")
    else {
      try{history.replaceState(null,"","#"+name)}
      catch{location.hash=name}
    }
  }
  useEffect(()=>{
    if(!playing)return
    const id=window.setTimeout(()=>{
      if(pos+1>=last)play(false)
      move(Math.min(last,pos+1))
    },speed)
    return ()=>window.clearTimeout(id)
  },[pos,playing,last,speed])
  useEffect(()=>{
    function pause(){if(document.hidden)play(false)}
    function keys(e:KeyboardEvent){
      if(e.defaultPrevented||e.metaKey||e.ctrlKey||e.altKey||e.shiftKey||
        (e.target instanceof Element&&e.target.closest("input,select,textarea,#book")))return
      if(e.key==="ArrowLeft"||e.key==="ArrowRight"){
        e.preventDefault()
        seek(pos+(e.key==="ArrowRight"?1:-1))
      }
    }
    document.addEventListener("visibilitychange",pause)
    document.addEventListener("keydown",keys)
    return ()=>{
      document.removeEventListener("visibilitychange",pause)
      document.removeEventListener("keydown",keys)
    }
  },[pos,seek])
  useEffect(()=>{
    function open(e:Event){change((e as CustomEvent<string>).detail)}
    document.addEventListener("forge:visual",open)
    return ()=>document.removeEventListener("forge:visual",open)
  },[seek])
  const brackets=key==="brackets"||key==="balance"
  return <>
    <header><b>{document.getElementById("book")?<a href="#book">К заданиям ↓</a>:"FORGE / АЛГОРИТМЫ"}</b><span id="complexity">{cost}</span></header>
    <main>
      <select aria-label="Алгоритм" id="algo" value={key} onChange={e=>change(e.target.value)}>
        {Object.entries(config).map(([id,[title]])=><option key={id} value={id}>{title}</option>)}
      </select>
      <p id="concept">{concept}</p>
      {example&&<form onSubmit={e=>{e.preventDefault();run(input)}}>
        <label htmlFor="data" id="prompt">{brackets?"Своя последовательность":key==="edit"?"Два слова":key==="stairs"?"Число ступеней":"Числа через пробел"}</label>
        <div className="line"><input id="data" value={input} maxLength={70} autoComplete="off" onChange={e=>{edit(e.target.value);play(false)}}/>
          <button type="submit">Показать</button><button type="button" id="reset" onClick={()=>run(example)}>Пример</button>
        </div>
      </form>}
      <div id="presets">{brackets&&["(())","())","()(",...(key==="brackets"?["([)]","([])"]:[])].map(s=>
        <button key={s} onClick={()=>run(s)}>{s}</button>)}</div>
      {input!==source&&<small>Схема относится к предыдущему вводу. Нажми «Показать», чтобы пересчитать шаги.</small>}
      <div id="figure">{error?<p role="alert">{error}</p>:frame?.rows.map((r,i)=>
        "xy" in r?<GraphView key={i} g={r}/>:<Cells key={i} row={r}/>)}</div>
      <section aria-live="polite"><small id="count">{frame&&pos+1+" / "+frames.length}</small>
        <strong id="comment">{frame?.comment||"Исправь входные данные и нажми «Показать»."}</strong></section>
      <input type="range" min={0} max={last} value={pos} id="slider" aria-label="Шаг" disabled={!last} onInput={e=>seek(e.currentTarget.valueAsNumber)}/>
      <footer>
        <button id="prev" disabled={!pos} onClick={()=>seek(pos-1)}>← Назад</button>
        <button id="play" disabled={!last} onClick={()=>{if(pos===last)move(0);play(!playing)}}>{playing?"Ⅱ Пауза":pos===last&&last?"↻ Повторить":"▶ Пуск"}</button>
        <button id="next" disabled={pos>=last} onClick={()=>seek(pos+1)}>Шаг →</button>
        <select id="speed" aria-label="Скорость" value={speed} onChange={e=>rate(Number(e.target.value))}>
          <option value="1650">0.5×</option><option value="900">1×</option><option value="410">2×</option>
        </select>
      </footer>
      <Review key={key} id={key} question={question}/>
    </main>
  </>
}

export function mountAtlas(host:HTMLElement,initial:string){
  const root=createRoot(host)
  flushSync(()=>root.render(<Atlas initial={initial}/>))
  return ()=>root.unmount()
}
