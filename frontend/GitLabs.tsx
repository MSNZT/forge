import {useState} from "react"

function Choices({labels,step,select}:{labels:string[];step:number;select:(i:number)=>void}){
  return <div className="demoControls">{labels.map((label,i)=>
    <button type="button" key={label} aria-pressed={i===step} onClick={()=>select(i)}>{label}</button>)}</div>
}

const initial={good:0,bad:8,turn:0,msg:"Начальные границы заданы."}
function Bisect(){
  const [version,setVersion]=useState(5)
  const [bounds,set]=useState(initial)
  const {good,bad,turn,msg}=bounds,ended=bad-good===1
  const mid=Math.floor((good+bad)/2)
  function advance(){
    set(prev=>{
      if(prev.bad-prev.good<=1)return prev
      const n=Math.floor((prev.good+prev.bad)/2),broken=n>=version
      return {good:broken?prev.good:n,bad:broken?n:prev.bad,turn:prev.turn+1,
        msg:"Версия "+n+(broken?" уже сломана.":" работает.")}
    })
  }
  return <>
    <h3>Поиск первого ошибочного коммита</h3>
    <p>Версия 0 проходит тест, версия 8 падает. Предположим, что с момента появления ошибки все последующие версии тоже падают. Тогда одной проверкой можно исключить половину диапазона.</p>
    <div className="demoControls">
      <label className="demoScale">Внести ошибку в версию {version}
        <input type="range" min={1} max={8} value={version} onInput={e=>{setVersion(e.currentTarget.valueAsNumber);set(initial)}}/>
      </label>
      <button disabled={ended} onClick={advance}>Проверить середину</button>
      <button onClick={()=>set(initial)}>Сначала</button>
    </div>
    <div className="gitGraph"><div className="bisectStrip">{Array.from({length:9},(_,n)=>
      <span key={n} className={(n<=good?"ok":n>=bad?"bad":"unknown")+
        (ended&&n===bad?" firstBad":!ended&&n===mid?" midpoint":"")}>{n}</span>)}</div></div>
    <output aria-live="polite">{msg} {ended?
      "Первая ошибка в версии "+bad+". Проверок — "+turn+".":
      "Рабочая граница — "+good+", версия с ошибкой — "+bad+". Следующая проверка — "+mid+"."}</output>
  </>
}

type Lane=[string,string[]]
type Stage={label:string;lanes:Lane[];why:string}
function history(advanced:boolean){return advanced?["A · 120","B · 150"]:["A · 120"]}
function remote(label:string,server:boolean,tracking:boolean,local:boolean,why:string):Stage{
  return {label,why,lanes:[["Общая main",history(server)],["origin/main",history(tracking)],["Твоя main",history(local)],["cat rate",[local?"150":"120"]]]}
}
const labs:Record<string,{title:string;stages:Stage[]}>={
  146:{title:"Состояние файла rate после fetch и merge",stages:[
    remote("Старт",false,false,false,"У всех тариф 120. Обе локальные ссылки указывают на A."),
    remote("Коллега сделал push",true,false,false,"На сервере появился B. Обе локальные ссылки ещё на A, поэтому git status пока не показывает отставание."),
    remote("git fetch origin",true,true,false,"Git получил B и передвинул origin/main. Твоя main отстаёт на один коммит. В рабочем файле осталось 120."),
    remote("git merge --ff-only origin/main",true,true,true,"A был предком B. Git передвинул main на B и обновил файл до 150 без отдельного коммита слияния.")
  ]},
  112:{title:"Восстановление ветки по журналу HEAD",stages:[
    {label:"До удаления",lanes:[["main",["A"]],["draft",["A","B"]]],why:"Ты переключился с draft на main. В журнале HEAD записан переход с B на A."},
    {label:"Удалить draft",lanes:[["main",["A"]]],why:"Имя draft исчезло. Пока запись есть в локальном журнале HEAD и объект B доступен, на B можно создать новую ветку."},
    {label:"Вернуть rescue",lanes:[["main",["A"]],["rescue",["A","B"]]],why:"Ветка rescue указывает на исходный коммит B. Ссылка main осталась на A."}
  ]},
  113:{title:"Два варианта переноса изменений из одной исходной истории",stages:[
    {label:"До переноса",lanes:[["main",["A","D · настройки"]],["feature",["A","B · тариф","C · выгрузка"]]],why:"A — общий предок. Выбери один из независимых вариантов переноса."},
    {label:"cherry-pick",lanes:[["main",["A","D · настройки","B′ · тариф"]],["feature",["A","B · тариф","C · выгрузка"]]],why:"В main применили правку из B. У B′ другой родитель. Выгрузка осталась только в feature."},
    {label:"rebase",lanes:[["main",["A","D · настройки"]],["feature",["A","D","B′ · тариф","C′ · выгрузка"]]],why:"В feature правки B и C воспроизвели поверх D. Ветка main осталась на D."}
  ]}
}
export function GitLab({id}:{id:string}){
  const [step,select]=useState(0)
  const lab=labs[id],stage=lab?.stages[step]
  return <section className="rentalDemo gitDemo" data-lab={id}>
    <small>GIT / МОДЕЛЬ ИСТОРИИ</small>
    {id==="114"?<Bisect/>:<>
      <h3>{lab.title}</h3><Choices labels={lab.stages.map(s=>s.label)} step={step} select={select}/>
      <div className="gitGraph">{stage.lanes.map(([name,labels])=>
        <div className="gitLane" key={name}><strong>{name}</strong>{labels.map(v=><span key={v}>{v}</span>)}</div>)}
        {id==="112"&&<div className="gitLane"><strong>HEAD reflog</strong><span>B · тариф</span><span>A · база</span></div>}
      </div>
      <output aria-live="polite">{stage.why}</output>
    </>}
  </section>
}

const outcomes=[
  "main указывает на B. В origin/main уже есть C. Обычный push отклонят, потому что B не содержит C в своей истории.",
  "Правка валюты применена заново поверх C. У нового коммита B′ другой родитель и идентификатор. В истории main больше нет исходного B.",
  "У коммита M два родителя. Первый — B, второй — C. Оба исходных коммита сохраняют свои идентификаторы."
]
export function IntegrationGraph(){
  const [step,select]=useState(0)
  const head=["B","B′","M"][step]
  const points:Record<string,[number,number]>={A:[48,95],C:[206,132]}
  const edges=[["A","C"]]
  if(step===1){
    points["B′"]=[373,132]
    edges.push(["C","B′"])
  }else{
    points.B=[206,48]
    edges.push(["A","B"])
    if(step===2){
      points.M=[373,48]
      edges.push(["B","M"],["C","M"])
    }
  }
  return <section className="rentalDemo integrationGraph">
    <h3>История main после объединения</h3>
    <p>A — общий предок. Ты добавил валюту в B, коллега изменил тариф в C. Оба варианта начинаются с одного расхождения. Слева от коммита показаны его родители.</p>
    <Choices labels={["До объединения","rebase","merge"]} step={step} select={select}/>
    <svg viewBox="0 0 450 182" role="img" width="100%" aria-label={outcomes[step]}>
      {edges.map(([a,b])=><line key={a+b} x1={points[a][0]} y1={points[a][1]} x2={points[b][0]} y2={points[b][1]} stroke="#918bb3" strokeWidth={3}/>)}
      {Object.entries(points).map(([name,[x,y]])=>
        <g key={name} transform={`translate(${x} ${y})`} textAnchor="middle" fontSize={15} fontWeight={650}>
          <circle r={19} fill={head===name?"#5842c6":"#edeaff"} stroke="#7665c9"/>
          <text y={5} fill={head===name?"white":"#28204f"}>{name}</text>
          {(name===head||name==="C")&&<text y={name==="C"?40:-28} fill="currentColor">{name===head?"main":"origin/main"}</text>}
        </g>)}
    </svg>
    <output aria-live="polite">{outcomes[step]} Ссылка origin/main до отправки остаётся на C.</output>
  </section>
}
