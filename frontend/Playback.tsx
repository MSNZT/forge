import {GoFrame} from "./Diagrams"
import {useEffect,useMemo,useState,type ReactNode} from "react"
import {createRoot,type Root} from "react-dom/client"

type Frame=[string,string,string,string]
export type Timeline={
  title?:string;columns:string[];frames:Frame[]
  render?:(index:number)=>ReactNode
}
export type Scenario={
  id:string;kind:"runtime"|"pg"|"algo";title:string;options:string[]
  make:(variant:number)=>Timeline
}

function Player({model,id}:{model:Timeline;id:string}){
  const [{index,previous,playing},set]=useState({index:0,previous:0,playing:false})
  const {frames,columns,render,title}=model
  const last=frames.length-1,frame=frames[index],counter=(index+1)+" из "+frames.length
  function seek(next:number,play=false){
    set({index:next,previous:index,playing:play&&next<last})
  }
  useEffect(()=>{
    if(!playing)return
    const timer=window.setTimeout(()=>set(state=>{
      if(!state.playing||state.index!==index)return state
      return {index:index+1,previous:index,playing:index+1<last}
    }),4300)
    return ()=>window.clearTimeout(timer)
  },[playing,index,last])
  useEffect(()=>{
    if(!playing)return
    const pause=()=>{
      if(document.hidden)set(state=>({...state,playing:false}))
    }
    document.addEventListener("visibilitychange",pause)
    return ()=>document.removeEventListener("visibilitychange",pause)
  },[playing])
  return <section className="tracePlayer" data-lab={id} tabIndex={0}
    aria-keyshortcuts="ArrowLeft ArrowRight Home End Space"
    onKeyDown={e=>{
      if(e.target!==e.currentTarget||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey)return
      switch(e.key){
        case "ArrowLeft": seek(Math.max(0,index-1));break
        case "ArrowRight": seek(Math.min(last,index+1));break
        case "Home": seek(0);break
        case "End": seek(last);break
        case " ": if(!e.repeat)seek(index===last?0:index,!playing);break
        default:return
      }
      e.preventDefault()
    }} aria-label={title||"Пошаговая модель"}>
    <div className="traceHead"><strong>{title||"Пошаговая модель"}</strong><span>{counter}</span></div>
    <small className="traceKeys">← → по шагам · Пробел для пуска и паузы · Home и End для перехода к границам</small>
    <div className="traceDiagram" key={index}>{render?render(index):<GoFrame id={id} i={index} frame={frame}/>}</div>
    <div className="traceCells">{columns.map((name,k)=>
      <div key={k} className={index>0&&frame[k]!==frames[previous][k]?"changed":undefined}>
        <span>{name}</span><b>{frame[k]}</b>
      </div>)}</div>
    <output aria-live="polite">{frame[3]}</output>
    <div className="traceControls">
      <button type="button" onClick={()=>seek(index===last?0:index,!playing)}>
        {playing?"Пауза":index===last?"Повторить":"Пуск"}
      </button>
      <button type="button" aria-label="Шаг назад" disabled={!index} onClick={()=>seek(index-1)}>←</button>
      <input type="range" min={0} max={last} value={index} aria-valuetext={counter}
        aria-label={title?"Шаг модели · "+title:"Шаг модели"} onInput={e=>seek(e.currentTarget.valueAsNumber)}/>
      <button type="button" aria-label="Шаг вперёд" disabled={index===last} onClick={()=>seek(index+1)}>→</button>
    </div>
  </section>
}

export function Playback({source,id}:{source:Scenario|Timeline;id:string}){
  const [variant,choose]=useState(0)
  const model=useMemo(()=>"make" in source?source.make(variant):source,[source,variant])
  const player=<Player key={variant} model={model} id={id}/>
  if(!("make" in source))return player
  const {kind,title,options}=source
  if(kind==="runtime")return <section className="runtimeLab" data-runtime={source.id}>
    <h4>{title}</h4>
    <div className="runtimeChoices" role="group" aria-label={title}>
      {options.map((name,i)=><button type="button" key={i} aria-pressed={i===variant} onClick={()=>choose(i)}>{name}</button>)}
    </div>{player}
  </section>
  return <section className={kind+"Experiment"} data-lab={id}>
    <h3>{title}</h3>
    <select aria-label={(kind==="pg"?"Условие опыта · ":"Исходные данные · ")+title}
      value={variant} onChange={e=>choose(e.target.selectedIndex)}>
      {options.map((name,i)=><option key={i} value={i}>{name}</option>)}
    </select>{player}
  </section>
}

// The portable algorithms book owns a single chapter at a time.
let book:Root|undefined
export function clearPlayback(){book?.unmount();book=undefined}
export function mountPlayback(host:HTMLElement,source:Scenario){
  clearPlayback()
  book=createRoot(host)
  book.render(<Playback id={source.id} source={source}/>)
}

export function HeapBudget(){
  const [pct,set]=useState(100)
  const extra=110*pct/100,goal=100+extra
  const fmt=(n:number)=>n.toLocaleString("ru-RU")
  const text=`GOGC = ${pct}%. Цель ≈ 100 + (100 + 10) × ${fmt(pct/100)} = ${fmt(goal)} МиБ.`
  return <section className="runtimeLab" data-runtime="budget">
    <h4>Как GOGC меняет цель размера кучи</h4>
    <p>После сборки осталось 100 МиБ живых объектов. Ещё 10 МиБ составляют корни, которые нужно просканировать. Их учитывают при расчёте запаса роста. В размер самой кучи эти 10 МиБ не входят.</p>
    <small className="traceKeys">← → по шагам · Пробел для пуска и паузы · Home и End для перехода к границам</small>
    <div className="traceDiagram">
      <svg viewBox="0 0 360 129" role="img"><title>{text}</title>
        <text x="180" y="21">Цель ≈ {fmt(goal)} МиБ</text>
        <rect x="20" y="39" width="320" height="26" rx="4" className="idle"/>
        <rect x="20" y="39" width="100" height="26" className="known"/>
        <rect x="120" y="39" width={extra} height="26" className="current"/>
        <line x1={20+goal} y1="30" x2={20+goal} y2="73" className="cursor"/>
        <text x="180" y="94">Живые данные · 100 МиБ</text>
        <text x="180" y="115" className="accent">Запас роста · {fmt(extra)} МиБ</text>
      </svg>
    </div>
    <input type="range" min={25} max={200} step={25} value={pct} aria-label="GOGC в процентах"
      onInput={e=>set(e.currentTarget.valueAsNumber)}/>
    <output aria-live="polite">{text}</output>
    <p>Сравни 50% и 100%. Если программа выделяет память с прежней скоростью, меньший запас обычно приводит к более частым сборкам. Сборщик начинает работу заранее, чтобы успеть к цели. Это ориентир, а не жёсткий предел памяти процесса. В модели опущены GOMEMLIMIT и минимальная цель runtime.</p>
  </section>
}

export function MemoryPages(){
  const [start,move]=useState(6),[size,resize]=useState(2)
  const end=start+size
  const count=size?Math.floor((end-1)/8)-Math.floor(start/8)+1:0
  const text=(size?`Первый адрес ${start}, последний ${end-1}.`:"Чтения нет.")+` Затронуто страниц — ${count}.`
  return <section className="runtimeLab" data-runtime="pages">
    <h4>Диапазон чтения в памяти</h4>
    <p>Для наглядности в модели одна страница занимает 8 байтов. Каждая строка — страница, число в ячейке — адрес байта. При длине 2 сдвинь начало с 6 на 7. Теперь второй байт находится на следующей странице.</p>
    <label>Начальный адрес · {start}<input type="range" min={0} max={15} value={start}
      onInput={e=>move(e.currentTarget.valueAsNumber)}/></label>
    <label>Число байтов · {size}<input type="range" min={0} max={8} value={size}
      onInput={e=>resize(e.currentTarget.valueAsNumber)}/></label>
    <small className="traceKeys">← → по шагам · Пробел для пуска и паузы · Home и End для перехода к границам</small>
    <div className="traceDiagram">
      <svg viewBox="0 0 360 131" role="img"><title>{text}</title>
        {[0,1,2].map(page=><g key={page} transform={`translate(0 ${6+43*page})`}>
          <text x="24" y="21">№{page}</text>
          {Array.from({length:8},(_,k)=>{
            const i=page*8+k
            return <g key={k} className={i>=start&&i<end?"known":"idle"} transform={`translate(${45+39*k} 0)`}>
              <rect width="35" height="32" rx="7"/><text x="17.5" y="21">{i}</text>
            </g>
          })}
        </g>)}
      </svg>
    </div>
    <output aria-live="polite">{text}</output>
  </section>
}
