import {useLayoutEffect,useRef} from "react"
import {createRoot,type Root} from "react-dom/client"
import {createPortal,flushSync} from "react-dom"
import {Keyboard,Terminal,Files,ArrowLeft,PanelLeft,BookOpen,SquareTerminal,NotebookPen} from "lucide-react"
import type {Round} from "./Practice"

type Mode="theory"|"task"|"notes"|"recap"
type Controls={
  mode:Mode;busy:boolean;reading:boolean;solved:boolean;id:string
  round:Round|null;position:string;next:string;career:boolean
  read:(mode:Mode)=>void;back:()=>void;move:(direction:number)=>void
}
const tabs=[["theory","Урок",BookOpen],["task","Задание",SquareTerminal],["notes","Заметки",NotebookPen]] as const
// Scroll position only. Course completion still comes from graded exercises.
function ReadingPosition({id}:{id:string}){
  const line=useRef<HTMLSpanElement>(null)
  useLayoutEffect(()=>{
    const pane=document.getElementById("read")
    if(!pane)return
    let frame=0
    const measure=()=>{
      frame=0
      const range=pane.scrollHeight-pane.clientHeight
      const fraction=range<=0?0:Math.min(1,Math.max(0,pane.scrollTop/range))
      if(line.current)line.current.style.transform="scaleX("+fraction+")"
    }
    const schedule=()=>{if(!frame)frame=requestAnimationFrame(measure)}
    const observer=new ResizeObserver(schedule)
    observer.observe(pane)
    for(const child of pane.children)observer.observe(child)
    pane.addEventListener("scroll",schedule,{passive:true})
    schedule()
    return ()=>{
      cancelAnimationFrame(frame)
      observer.disconnect()
      pane.removeEventListener("scroll",schedule)
    }
  },[id])
  return <span aria-hidden className="readingPosition" ref={line}/>
}

function LessonControls(p:Controls){
  const {round,busy,mode}=p
  const restricted=!!(round?.blind&&(round.assessment||!round.passed[p.id]))
  const theory=!round&&mode==="theory", recap=!round&&mode==="recap"
  const backLabel=p.career?"К блоку":"К направлению"
  const next=round?(round.pos===round.ids.length-1?"Итоги →":"Далее →"):
    theory?"К заданию →":recap?backLabel+" →":p.next
  function go(direction:number){
    if(theory||recap){
      if(theory===(direction<0))p.back()
      else p.read("task")
    }else p.move(direction)
  }
  return <>
    {tabs.map(([id,label,Icon])=><button key={id} id={id} aria-controls="read" aria-pressed={mode===id}
      className={mode===id?"selected":undefined} hidden={id==="theory"&&restricted} onClick={()=>p.read(id)}><Icon aria-hidden size={16}/>{label}</button>)}
    {mode==="theory"&&<ReadingPosition id={p.id}/>}
    {createPortal(<>
      <button id="prev" title={theory?backLabel:"Назад"} aria-label={theory?backLabel:"Назад"}
        disabled={busy||round?.pos===0} onClick={()=>go(-1)}><ArrowLeft size={17} aria-hidden/></button>
      <span id="position">{recap?"Итог урока":p.position}</span>
      <button id="next" disabled={busy} className={!round&&!theory&&!recap&&!p.reading&&!p.solved?"optional":undefined}
        onClick={()=>go(1)}>{next}</button>
    </>,document.querySelector("main > article > footer")!)}
  </>
}
let controls:Root|undefined
export function renderControls(p:Controls){
  const view=controls??=createRoot(document.querySelector("main > article > .tabs")!)
  flushSync(()=>view.render(<LessonControls {...p}/>))
}

function Help({close,reading}:{close:()=>void;reading:boolean}){
  return <>
    <button id="close" onClick={close}>Закрыть ×</button>
    <h2 id="helpTitle">Как заниматься</h2>
    <h3><PanelLeft size={18}/> Урок и задания</h3>
    <p>Открой направление и выбери урок. Кнопка «Содержание» возвращает список тем и заданий. На широком экране Forge запомнит, оставил ли ты его открытым.</p>
    {reading?<p>Это автономная версия. Здесь можно читать уроки и изучать модели. Для работы в контейнере и проверки решений открой проект через <code>bash start.sh</code>.</p>:<>
      <h3><Terminal size={18}/> Терминал</h3>
      <p>Запусти лабораторию справа. В примере <code>$ pwd</code> знак <code>$</code> означает готовность оболочки. Введи <code>pwd</code> и нажми Enter. Результат покажет текущую папку.</p>
      <p>Проверка запускается в новой оболочке в <code>/lab</code>. Файлы и фоновые процессы остаются доступны. Текущая папка и переменные твоего терминала в проверку не переходят.</p>
      <h3><Files size={18}/> Работа с файлом</h3>
      <p>В режиме редактора проверка запишет открытый файл в контейнер. В режиме терминала она прочитает файл с диска. После правок в <code>nano</code> нажми «Из контейнера», чтобы обновить редактор.</p>
      <p>В <code>nano</code> сохрани изменения через Ctrl+O и Enter, затем выйди через Ctrl+X. «Шаблон» возвращает исходную заготовку.</p>
      <h3><Keyboard size={18}/> Клавиши</h3>
      <dl>
        <dt>⌘ / Ctrl + Enter</dt><dd>Проверить решение</dd>
        <dt>⌘ / Ctrl + S</dt><dd>Записать файл из редактора</dd>
        <dt>Ctrl + C</dt><dd>Прервать команду</dd>
        <dt>Ctrl + L</dt><dd>Очистить экран терминала</dd>
        <dt>Tab</dt><dd>Дополнить имя в Bash</dd>
      </dl>
      <p>Запуск другой лаборатории, сброс, остановка или час бездействия удаляют контейнер. При обновлении страницы открывается новая оболочка. Прогресс хранится на сервере, заметки и черновики — в браузере.</p>
      <p>Работай в одной вкладке. Не вводи секреты и не выполняй непроверенные команды. Для вложенного Docker и Kubernetes используй отдельную учебную виртуальную машину.</p>
    </>}
    <p>Перетащи разделитель, чтобы изменить ширину урока. Когда он в фокусе, стрелки меняют ширину, а Enter возвращает исходную.</p>
  </>
}

type StorageAccess=Pick<Storage,"getItem"|"setItem">
function bindDivider(store:StorageAccess){
  const main=document.querySelector("main")!
  const grip=document.getElementById("divider")!
  const article=main.querySelector("article")!
  const consolePane=main.querySelector(".console")!
  let value=45
  function resize(percent:number,save=true){
    value=Math.max(32,Math.min(63,Math.round(percent)))
    main.style.setProperty("--lesson-share",value+"%")
    grip.setAttribute("aria-valuenow",String(value))
    grip.setAttribute("aria-valuetext",value+"% ширины для урока")
    if(save)store.setItem("forge:split",String(value))
  }
  grip.setAttribute("aria-valuemin","32")
  grip.setAttribute("aria-valuemax","63")
  resize(Number(store.getItem("forge:split"))||45,false)
  grip.onpointerdown=e=>{
    if(e.button!==0||!e.isPrimary)return
    grip.setPointerCapture(e.pointerId)
    grip.classList.add("dragging")
  }
  grip.onpointermove=e=>{
    if(!grip.hasPointerCapture(e.pointerId))return
    const left=article.getBoundingClientRect().left,right=consolePane.getBoundingClientRect().right
    const width=grip.getBoundingClientRect().width
    if(right>left+width)resize(100*(e.clientX-left-width/2)/(right-left),false)
  }
  grip.onlostpointercapture=()=>{
    grip.classList.remove("dragging")
    resize(value)
  }
  grip.ondblclick=()=>resize(45)
  grip.onkeydown=e=>{
    const values:Record<string,number>={ArrowLeft:value-3,ArrowRight:value+3,Home:32,End:63,Enter:45}
    if(!Object.hasOwn(values,e.key))return
    e.preventDefault()
    resize(values[e.key])
  }
}

export function mountShell(store:StorageAccess,search:()=>void,reading:()=>boolean){
  bindDivider(store)
  const menu=document.getElementById("menu")!,body=document.body
  const wide=matchMedia("(min-width: 1360px)")
  const docked=()=>wide.matches&&!body.matches(".preview,.full")
  function sync(){
    const visible=docked()?!body.classList.contains("hideOutline"):body.classList.contains("show")
    menu.setAttribute("aria-expanded",String(visible))
    menu.title=visible?"Скрыть содержание":"Показать содержание"
    return visible
  }
  body.classList.toggle("hideOutline",store.getItem("forge:outline")!=="visible")
  menu.onclick=()=>{
    if(docked()){
      const hidden=body.classList.toggle("hideOutline")
      store.setItem("forge:outline",hidden?"hidden":"visible")
    }else body.classList.toggle("show")
    if(sync())document.querySelector("nav [aria-current=location], nav .active")?.scrollIntoView({block:"nearest"})
  }
  document.getElementById("collapseOutline")!.onclick=()=>{
    if(sync())menu.click()
    menu.focus({preventScroll:true})
  }
  wide.addEventListener("change",()=>{body.classList.remove("show");sync()})
  new MutationObserver(sync).observe(body,{attributes:true,attributeFilter:["class"]})
  sync()
  document.getElementById("search")!.oninput=search
  const dialog=document.querySelector<HTMLDialogElement>("#helpDialog")!
  const help=createRoot(dialog)
  document.getElementById("help")!.onclick=()=>{
    flushSync(()=>help.render(<Help close={()=>dialog.close()} reading={reading()}/>))
    dialog.showModal()
    dialog.scrollTop=0
  }
}
