import {goFeedback} from "./GoFeedback"
import {useLayoutEffect,useRef} from "react"
import {createRoot,type Root} from "react-dom/client"
import {flushSync} from "react-dom"
import {CircleCheck,CircleAlert,FilePenLine} from "lucide-react"

type Verdict={
  passed:boolean
  detail:string
  file?:string
  origin:string
  outdated:boolean
  diagnostics?:(node:HTMLElement)=>void
  next?:{label:string;go:()=>void}
}

function CheckResult({file,passed,detail,origin,outdated,diagnostics,next}:Verdict){
  const output=useRef<HTMLPreElement>(null)
  useLayoutEffect(()=>{
    if(!output.current)return
    output.current.textContent=detail
    if(!outdated)diagnostics?.(output.current)
  },[detail,outdated,diagnostics])
  const advice=passed||outdated?undefined:goFeedback(detail,file)
  const Icon=outdated?FilePenLine:passed?CircleCheck:CircleAlert
  return <section className="verdict">
    <strong><Icon size={19} aria-hidden/>{outdated?"Результат может устареть":passed?"Задание выполнено":"Проверка не пройдена"}</strong>
    <small>{outdated?"После отправки решения был ввод в терминале или редакторе. Проверь текущую версию ещё раз.":origin}</small>
    {advice && <div className="goAdvice">
      <b>{advice.title}{advice.line?" · строка "+advice.line:""}</b>
      <div>{advice.hint}</div>
    </div>}
    {detail && !(outdated && passed) && <pre ref={output}/>}
    {!outdated && next && <button className="advance" onClick={next.go}>{next.label}</button>}
  </section>
}

let view:Root|undefined
let current:Verdict|undefined
export function clearCheck(){
  view?.unmount()
  view=undefined
  current=undefined
}
export function displayCheck(host:HTMLElement,value:Verdict){
  current=value
  host.hidden=false
  host.className=value.outdated?"outdated":value.passed?"ok":"failed"
  const root=view??=createRoot(host)
  flushSync(()=>root.render(<CheckResult {...value}/>))
  host.scrollTop=0
}
export function markEdited(host:HTMLElement){
  if(current && !current.outdated)displayCheck(host,{...current,outdated:true})
}
