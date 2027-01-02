import {Check as StepCheck} from "lucide-react"
export {renderLauncher} from "./Launcher"
export {renderControls,mountShell} from "./Shell"
import {Snippet,CodeLesson} from "./Snippet"
import {DesignProject,type ProjectSpec} from "./Design"
import {link} from "./Navigation"
export {renderTools} from "./Workbench"
import {Theory,type TheoryProps} from "./Theory"
import {WritingPanel,type Writing} from "./Course"
export * as practice from "./Practice"
import {clearBar} from "./Rounds"
export {clearRound,renderRound,renderBar} from "./Rounds"
export {clearCareers,renderCareers} from "./Careers"
export {clearCheck,displayCheck,markEdited} from "./CheckResult"
export {renderOutline} from "./Outline"
export {mountCourse,mountLibrary,unmountLibrary} from "./Library"
import {useLayoutEffect, useRef, useState} from "react"
import {createRoot, type Root} from "react-dom/client"
import {flushSync} from "react-dom"

type Step = Readonly<{title:string; href:string; done:boolean; current:boolean}>
type Task = Readonly<{
  id:string; title:string; goal:string; answer:string; note:string; hint:string
  hintExample?:string; file?:string; starter?:string; go?:boolean; inputSchema?:string
  review?:string; stack?:string; kind?:boolean; services?:string[]
}>
type Props = {
  codeLesson:{id:string;go?:boolean;capstone?:boolean};task:Task; lesson:string; label:string; steps:Step[]; reading:boolean
  blind:boolean; solved:boolean; progress?:[number,boolean]; session:boolean
  schema?:string; capstone:boolean; previous?:string; incident:boolean
  watch?:()=>void; project?:ProjectSpec; decorate:(root:HTMLElement)=>void
}

function Steps({steps}:{steps:Step[]}) {
  const index = steps.findIndex(step=>step.current)
  if(index<0) return null
  return <div className="labSteps">
    <span>Задание {index+1} из {steps.length}</span>
    <div role="navigation" aria-label="Задания урока">
      {steps.map((step,i)=><a key={step.href} {...link(step.href)}
        className={step.done?"passed":undefined} aria-current={step.current?"step":undefined}
        title={step.title} aria-label={`${i+1}. ${step.title}${step.done?" · выполнено":""}`}>{step.done&&!step.current?<StepCheck aria-hidden size={16} strokeWidth={2.5}/>:i+1}</a>)}
    </div>
  </div>
}

function Guidance({task,solved,decorate}:Props) {
  const [count,setCount]=useState(0)
  const [visible,setVisible]=useState(solved)
  const panel=useRef<HTMLDivElement>(null)
  const hints=[task.note,task.hint,task.hintExample].filter(Boolean)
  useLayoutEffect(()=>{
    if(panel.current && (count || visible)) decorate(panel.current)
  },[count,visible,decorate])
  return <div ref={panel} className="clues">
    <div aria-live="polite">
      {hints.slice(0,count).map((text,i)=><p key={i} className={i?"taskHint":"taskReason"}>{text}</p>)}
    </div>
    {!solved && count<hints.length && <button data-help="hint" className="thinkAction" onClick={()=>setCount(n=>n+1)}>
      {["Подсказка","Показать подход","Разобрать пример"][count]}
    </button>}
    {visible ? <section className="workedAnswer">
      <h3>Эталонное решение</h3><Snippet data-solution={task.file||""}>{task.answer}</Snippet>
    </section> : <button data-help="solution" className="thinkAction" onClick={()=>setVisible(true)}>Показать эталон</button>}
  </div>
}

function Context({task,lesson,watch,incident,reading,schema,solved}:Props) {
  const signature=(task.go || task.id==="142-observe") &&
    task.starter?.split("\n").filter(line=>line.startsWith("func ")).at(-1)
  return <>
    {task.review && solved && <p className="note">Разбор смены. {task.review} В заметках запиши влияние, причину и профилактику.</p>}
    {signature && !task.id.endsWith("-final") && <Snippet className="signature">{signature.replace(/\s*\{$/,"")}</Snippet>}
    {lesson==="74" && <p className="filetip">Начни с ./inspect и cat worker.json. Проверь worker.log. Меняй только worker.json, затем выполни ./run.</p>}
    {incident && lesson==="61" && <p className="filetip">Стартовая информация доступна в api.log и service.py. Штатный запуск через bash start-api. После исправления проверь оба адреса.</p>}
    {watch && <button className="demo" onClick={watch}>▷　Посмотреть по шагам</button>}
    {schema && <section className="referenceBlock"><h3>{task.inputSchema?"Исходные таблицы":"Схема и данные стенда"}</h3><Snippet>{schema}</Snippet></section>}
    {reading && <p className="firstTip">Режим чтения. Для запуска кода и проверки решений открой сайт через bash start.sh.</p>}
    {reading && task.starter && <section className="referenceBlock"><h3>Шаблон {task.file||"solution.go"}</h3><Snippet>{task.starter}</Snippet></section>}
  </>
}

function TaskPage(props:Props) {
  const {task,steps,label,capstone,project,previous,session,reading,blind,progress}=props
  const [goal,example]=task.goal.split("\nПример\n",2)
  const description=capstone?"После запуска открой Grafana в панели терминала. Сводка в терминале — ./inspect":
    task.kind?"Отдельный кластер kind":task.services?.includes("k6")?"k6 и Go API внутри лаборатории":
    task.services?"Локальный стенд · свои сервисы на задачу":"Внутри контейнера Go"
  return <>
    <span className="eyebrow">{label}</span>
    <Steps steps={steps}/>
    <h1>{task.title}</h1>
    {task.stack && <div className="labInfo"><b>{task.stack}</b><small>{description}</small></div>}
    <p className="goal">{goal}</p>
    <Context {...props}/>
    {example && <figure className="taskUsage"><figcaption>Пример входных данных и результата</figcaption>
      {example.split("\n").map((line,i)=><samp key={i}>{line}</samp>)}</figure>}
    {project && <DesignProject key={task.id} id={task.id} project={project}/>}
    {previous && <section className="previousWork"><h3>Моё решение предыдущего шага</h3><Snippet data-solution="solution.go">{previous}</Snippet></section>}
    {!session && !reading && task.id==="76-add" && <p className="firstTip">Замени строку panic(...) на return и выражение с goods и fee. Запусти среду и нажми «Проверить».</p>}
    {task.file && !reading && task.id!=="76-add" && <p className="filetip">Файл {task.file} · В редакторе проверка автоматически записывает код. В терминале проверяется версия на диске.</p>}
    {!blind && <Guidance {...props}/>}
    {progress && <small>{progress[1]?"✓ Выполнено · ":""}Проверок — {progress[0]}</small>}
  </>
}

let root:Root | undefined
export function unmount(){
  clearBar()
  root?.unmount()
  root=undefined
}
export function mount(host:HTMLElement,props:Props){
  const next=createRoot(host)
  root=next
  // The host updates the lesson toolbar and formats code after this call.
  flushSync(()=>next.render(<CodeLesson.Provider value={props.codeLesson}><TaskPage {...props}/></CodeLesson.Provider>))
}

export function mountWriting(host:HTMLElement,props:Writing){
  const next=root=createRoot(host)
  flushSync(()=>next.render(<WritingPanel {...props}/>))
}

export function mountTheory(host:HTMLElement,props:TheoryProps){
  const content=document.createElement("div")
  content.className="theoryContent"
  host.append(content)
  const next=root=createRoot(content)
  // Keep the highlighted code windows inside a single stable React subtree.
  flushSync(()=>next.render(<div className="lessonText"><Theory {...props}/></div>))
}
export {mountBook} from "./AtlasBook"
export {mountEditor} from "./Editor"
export {mountTerminal} from "./Terminal"
export {laboratory,stopParked} from "./Laboratory"
export {clearOverview,renderOverview} from "./Overview"

export {createNavigation} from "./Navigation"
export {createSearch} from "./Search"
export {mountModeMenu} from "./ModeMenu"

export {goExamples} from "./goExamples"

export {formatLessonText,formatProse} from "./Formatting"
export {mountAtlas} from "./Atlas"
export {config as visuals} from "../static/atlas.js"

import {mountAtlas} from "./Atlas"
const atlasHost=document.getElementById("forgeAtlas")
if(atlasHost)mountAtlas(atlasHost,atlasHost.dataset.initial||location.hash.slice(1))

export {mountStudy} from "./Study"
