import {createRoot,type Root} from "react-dom/client"
import {createPortal,flushSync} from "react-dom"
import {Layers} from "lucide-react"

type Launch={
  task:{title:string;file?:string;kind?:boolean;backend?:boolean;go?:boolean;stack?:string;services?:string[]}
  lesson:{id:string;engine?:boolean;env?:string;pgLab?:boolean}
  engine:boolean;kind:boolean;reading:boolean;busy:boolean;running:boolean
  draft:boolean;connecting:boolean;stage?:string;start:()=>void
}
const backends:Record<string,string>={
  32:"Nginx · /lab/routes.conf",73:"Go · /lab/candidate_test.go",118:"Nginx · /lab/routes.conf",
  98:"Redis · redis-cli в терминале",99:"PostgreSQL · pg_dump и pg_restore",
  100:"Витрина · HTTP, PostgreSQL и Redis",101:"HTTP · curl, PostgreSQL и Redis",
  102:"PostgreSQL · /lab/answer.sql",103:"PostgreSQL · /lab/answer.sql"
}
const services:Record<string,string>={pg:"PostgreSQL",redis:"Redis",both:"PostgreSQL + Redis"}
function description(p:Launch){
  const {task:t,lesson:m}=p
  if(p.reading)return "Для запуска лабораторий используй bash start.sh."
  if(p.stage)return p.stage
  if(m.engine&&!p.engine)return "Для этой задачи нужен вложенный Docker на учебной виртуальной машине."
  if(t.kind&&!p.kind)return "Для этой задачи нужен kind на учебной виртуальной машине."
  if(t.stack)return t.stack+(t.services?" · При первом запуске образы загружаются автоматически.":"")
  if(t.go){
    if(p.busy&&!p.running)return "Подготавливаем Go. При первом запуске загрузка SDK и модулей может занять несколько минут."
    const tool=m.env==="race"?"go test -race":services[m.env||""]||"go test"
    return "Go · "+tool+" · /lab/"+(t.file||"solution.go")
  }
  if(t.backend){
    if(p.busy&&!p.running)return "При первой сборке загружаются PostgreSQL, Redis и Nginx. Это может занять несколько минут."
    const stack=backends[m.id]||((m.pgLab||t.file==="migration.sql")&&t.file?"PostgreSQL · /lab/"+t.file:services[m.env||""])
    return (stack||"Debian · Bash · /lab")+" · При первом запуске сборка образа может занять несколько минут."
  }
  if(m.engine)return "Вложенный Docker · busybox:1.36 · /lab"
  if(!p.busy&&!p.running&&m.id==="01")return "Пример сеанса Bash. Запусти лабораторию, чтобы ввести свою команду."
  return "Debian 12 · Bash · /lab. Команды будут выполняться в отдельном контейнере."
}
function Launcher(p:Launch){
  const disabled=p.reading||p.busy||p.connecting||(p.lesson.engine&&!p.engine)||(p.task.kind&&!p.kind)
  const start=<button className="primary" id="start" disabled={disabled} onClick={p.start}>
    {p.running?"Подключиться":p.draft?"Запустить среду":"Запустить лабораторию"}
  </button>
  const prompt=p.lesson.id==="01"&&!p.busy&&!p.running
  return <>
    <div id="promptDemo" hidden={!prompt}><span>student /lab</span> <b>$</b> pwd<br/>/lab<br/><span>student /lab</span> <b>$</b> ▎</div>
    {!prompt&&<Layers aria-hidden strokeWidth={1.3} color="#b5bdf9"/>}
    <h2>{p.reading?"Режим чтения":p.busy?"Подготовка…":p.running?"Соединение закрыто":p.task.title}</h2>
    <p id="desc" role="status">{description(p)}</p>
    {p.draft?createPortal(<><span>Черновик в браузере</span>{start}</>,document.getElementById("draftDock")!):start}
  </>
}
let root:Root|undefined
export function renderLauncher(props:Launch){
  const view=root??=createRoot(document.getElementById("welcome")!)
  flushSync(()=>view.render(<Launcher {...props}/>))
}
