import {useEffect,useState} from "react"
import {createRoot,type Root} from "react-dom/client"
import {RefreshCw} from "lucide-react"

type Container={name:string;image:string;status:string;started?:string}
type OverviewProps={
  load:(signal:AbortSignal)=>Promise<Container[]>
  services:string[];kind:boolean;capstone:boolean;env:string
}
const probes:Record<string,string> = {
  keycloak:
    "curl -fsS http://127.0.0.1:8080/realms/forge/.well-known/openid-configuration | jq '{issuer,token_endpoint,introspection_endpoint}'",
  kafka:
    "127.0.0.1:9092 · Kafka API\nВ кодовых задачах — go test -v. В дежурстве — ./inspect",
  rabbit:
    "127.0.0.1:5672 · AMQP\ncurl -su guest:guest http://127.0.0.1:15672/api/queues | jq '.[ ] | {name, messages_ready, messages_unacknowledged}'",
  signals: "curl -s http://127.0.0.1:9090/api/v1/alerts | jq .",
  alerts: "curl -s http://127.0.0.1:9193/api/v2/alerts | jq .",
  loki: "curl -s http://127.0.0.1:3100/loki/api/v1/labels | jq .",
  prom: "curl -s http://127.0.0.1:8088/metrics\ncurl -sG http://127.0.0.1:9090/api/v1/query --data-urlencode 'query=up' | jq .",
  grafana: "curl -su admin:localforge http://127.0.0.1:3000/api/search | jq .",
  k6: "/tmp/k6 run --no-usage-report load.js\ntail access.log",
  jaeger: "go test -v\ncurl -s http://127.0.0.1:16686/api/services | jq .",
};

function Overview({load,services,env,kind,capstone}:OverviewProps){
  const [version,setVersion]=useState(0)
  const [snapshot,setSnapshot]=useState<{rows:Container[];time:string}>()
  const [error,setError]=useState("")
  const [pending,setPending]=useState(true)
  useEffect(()=>{
    const request=new AbortController()
    setPending(true)
    setError("")
    load(request.signal).then(rows=>{
      if(!request.signal.aborted)setSnapshot({rows,time:new Date().toLocaleTimeString("ru-RU")})
    }).catch(e=>{
      if(!request.signal.aborted)setError(e.message||"Стенд недоступен")
    }).finally(()=>{if(!request.signal.aborted)setPending(false)})
    return ()=>request.abort()
  },[load,version])
  const commands=capstone?["./inspect","curl -s http://127.0.0.1:8088/metrics | grep ^checkout_",probes.signals,probes.alerts,probes.loki]:
    services.map(service=>probes[service]).filter(Boolean)
  if(env==="pg"||env==="both")commands.push("pg_isready")
  if(kind)commands.push("kubectl get deploy,rs,pods,svc")
  return <section className="labOverview" aria-busy={pending}>
    <div className="overviewBar">
      <span role="status">{pending?"Запрашиваю состояние Docker…":snapshot?
        (error?"Последний успешный снимок · ":"Снимок Docker · ")+snapshot.time:"Снимок недоступен"}</span>
      <button disabled={pending} onClick={()=>setVersion(v=>v+1)}><RefreshCw size={15}/>Обновить</button>
    </div>
    {error&&<p role="alert">{error}</p>}
    {snapshot?.rows.map(({name,image,status,started})=>
      <article key={name}>
        <strong>{image||name}</strong><span data-running={status==="running"}>{status}</span>
        <small>{image&&name}{started&&!started.startsWith("0001-")&&" · Запуск в "+new Date(started).toLocaleTimeString("ru-RU")}</small>
      </article>)}
    {services.includes("k6")&&<p>Исполняемый файл k6 взят из образа grafana/k6 и работает внутри основного контейнера.</p>}
    {!!commands.length&&<><h3>Проверка из терминала</h3>
      {commands.map((cmd,i)=><pre key={i} className="commands">{cmd}</pre>)}</>}
  </section>
}
let root:Root|undefined
export function clearOverview(){root?.unmount();root=undefined}
export function renderOverview(panel:HTMLElement,props:OverviewProps){
  clearOverview()
  const node=document.createElement("div")
  panel.append(node)
  root=createRoot(node)
  root.render(<Overview {...props}/>)
}
