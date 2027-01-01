import {useState} from "react"
import {RotateCcw} from "lucide-react"
import {serviceModels} from "./serviceModels"

function Reset({reset}:{reset:()=>void}){
  return <button type="button" className="resetModel" onClick={reset} title="Вернуть исходные параметры модели. Файлы контейнера не изменятся.">
    <RotateCcw size={14} aria-hidden/> Сбросить параметры
  </button>
}

function Rollout({space,ready}:{space:boolean;ready:boolean}){
  const canReplace=space&&ready
  const label=canReplace?"Новая реплика готова. После удаления одной старой останутся две старые и одна новая.":
    "Три старые реплики продолжают работать. Новая "+(space?"не готова.":"ожидает назначения на узел.")
  return <div className="rolloutPreview"><svg className="rolloutDiagram" role="img" aria-label={label} viewBox="0 0 360 185">
    {[23,113].map((y,step)=>{
      const replaced=step===1&&canReplace
      return <g key={y}>
        <text x={8} y={y} fill="#303c60" fontWeight={650}>{step===0?"После создания Pod v2":replaced?"После удаления одного Pod v1":"Замена приостановлена"}</text>
        {[0,1,2,3].map(i=>{
          const empty=replaced&&i===3, fresh=i===(replaced?2:3), waiting=fresh&&!canReplace
          const color=empty?"#575a72":waiting?"#803b10":fresh?"#4930a2":"#314b75"
          const fill=empty?"#f6f7fc":waiting?"#fff0df":fresh?"#eae6ff":"#e4ecfa"
          return <g key={i} transform={`translate(${8+i*87} ${y})`} fill={color} textAnchor="middle">
            <rect y={9} width={81} height={51} rx={9} fill={fill} stroke={color} strokeDasharray={empty?"4 3":undefined}/>
            <text x={40.5} y={29} fontWeight={650}>{empty?"Свободно":fresh?"v2":"v1"}</text>
            <text x={40.5} y={48}>{empty?"—":waiting?(space?"Не готов":"Pending"):"Готов"}</text>
          </g>
        })}
      </g>
    })}
  </svg></div>
}

export function ServiceFlow({id}:{id:string}){
  const model=serviceModels[id]
  const initial=()=>model.controls.map((_,i)=>i===(id==="117"?1:0))
  const [flags,setFlags]=useState(initial)
  const [values,failure,why]=model.run(flags)
  return <section className="rentalDemo serviceFlow" data-lab={id}>
    <small>ИНТЕРАКТИВНАЯ МОДЕЛЬ</small><h3>{model.title}</h3>
    <div className="demoControls">{model.controls.map((label,i)=>
      <label key={label}><input type="checkbox" checked={flags[i]} onChange={()=>
        setFlags(prev=>prev.map((flag,j)=>i===j?!flag:flag))}/>{label}</label>)}</div>
    {id==="59"&&<Rollout space={flags[0]} ready={flags[1]}/>}
    <ol>{values.map((v,i)=><li key={i} className={failure===i?"alert":undefined}>
      <span>{model.labels[i]}</span><strong>{String(v)}</strong>
    </li>)}</ol>
    <output aria-live="polite">{why}</output>
    <Reset reset={()=>setFlags(initial())}/>
  </section>
}

const paths=["/shop/tea?size=2","/shop/cart/7","/shops/tea"]
export function ProxyPath(){
  const [path,setPath]=useState(paths[0])
  const [uri,setUri]=useState("")
  const prefix="/shop/",hit=path.startsWith(prefix),route=uri?uri+path.slice(prefix.length):path
  const size=(uri||prefix).length
  return <section className="rentalDemo uriLab">
    <small>МОДЕЛЬ NGINX</small><h3>Какой адрес получит приложение?</h3>
    <div className="uriChoices">
      <label>Запрос клиента<select value={path} onChange={e=>setPath(e.target.value)}>
        {paths.map(p=><option key={p}>{p}</option>)}</select></label>
      <label>Путь в proxy_pass<select value={uri} onChange={e=>setUri(e.target.value)}>
        {["","/","/inventory/","/inventory"].map(p=><option key={p} value={p}>{p||"Без пути"}</option>)}</select></label>
    </div>
    <samp>{`location /shop/ {\n    proxy_pass http://catalog${uri};\n}`}</samp>
    <small>ПУТЬ У ПРИЛОЖЕНИЯ</small>
    <samp>{hit?<><b>{route.slice(0,size)}</b>{route.slice(size)}</>:"Запрос не передан"}</samp>
    <output aria-live="polite">{!hit?"Путь начинается с /shops/. Правило /shop/ его не выберет. В модели других правил нет.":
      !uri?"После имени сервера нет пути. В приложение уходит весь исходный адрес после имени хоста.":
      !uri.endsWith("/")?"После inventory нет слеша. Nginx соединит части буквально. Проверь название маршрута приложения.":
      "Подсвеченная часть заменила /shop/. Остаток пути и параметры сохранились."}</output>
    <Reset reset={()=>{setPath(paths[0]);setUri("")}}/>
  </section>
}

const settings:[string,number,number,number][]=[
  ["Попадания из 100 запросов",0,100,1],
  ["Подготовка ответа из PostgreSQL",0.1,30,0.1],
  ["Одно обращение к Redis",0.1,10,0.1]
]
const defaults=[80,6,1]
const fmt=(n:number)=>n.toLocaleString("ru-RU",{maximumFractionDigits:3})
export function CacheCost(){
  const [values,set]=useState(defaults)
  const [hits,db,redis]=values
  const miss=db+2*redis,mean=(hits*redis+(100-hits)*miss)/100,diff=db-mean
  const threshold=200*redis/(db+redis)
  return <section className="cacheCost">
    <h3>Среднее время чтения с кешем</h3>
    <p>Это расчёт для последовательных запросов, а не замеры стенда. При попадании нужен один запрос к Redis. При промахе приложение сначала проверяет кеш, затем читает PostgreSQL и записывает копию в Redis. Здесь чтение и запись Redis занимают одинаковое время с учётом сети.</p>
    {settings.map(([label,min,max,step],i)=><label key={label}>
      <span>{label}</span><strong>{fmt(values[i])}{i?" мс":""}</strong>
      <input type="range" min={min} max={max} step={step} value={values[i]} aria-label={label}
        onInput={e=>{const n=e.currentTarget.valueAsNumber;set(prev=>prev.map((v,j)=>j===i?n:v))}}/>
    </label>)}
    {[db,mean].map((v,i)=><div className="costRow" key={i}>
      <span>{i?"С кешем":"Без кеша"}</span><i style={{width:100*v/Math.max(db,mean)+"%"}}/><strong>{fmt(v)} мс</strong>
    </div>)}
    <output aria-live="polite">
      Попадание занимает {fmt(redis)} мс, промах — {fmt(miss)} мс. Среднее за 100 запросов
      <code className="meanFormula">({hits} × {fmt(redis)} + {100-hits} × {fmt(miss)}) / 100 = {fmt(mean)} мс</code>
      {Math.abs(diff)<1e-8?"Время одинаковое.":(diff>0?"С кешем быстрее на ":"С кешем медленнее на ")+fmt(Math.abs(diff))+" мс."}
      {threshold>=100?" Даже попадание занимает не меньше времени, чем прямое чтение.":" Для выигрыша нужно минимум "+(Math.floor(threshold+1e-9)+1)+" попаданий из 100."}
    </output>
    <Reset reset={()=>set(defaults)}/>
  </section>
}
