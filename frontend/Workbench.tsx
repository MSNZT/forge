import {createPortal,flushSync} from "react-dom"
import {createRoot,type Root} from "react-dom/client"
import {FileCode2,Terminal,Save,Maximize2,Minimize2,RotateCcw,Square,Trash2,Download} from "lucide-react"

type Operation="save"|"load"|"reset"|"stop"|"check"
type Tools={
  bar:HTMLElement;tabs:HTMLElement;files:HTMLElement;actions:HTMLElement
  file?:string;editor:boolean;live:boolean;running:boolean;busy:boolean;draft:boolean
  fontSize:number;resize:(value:number)=>void
  full:boolean;dashboard?:string;stage:string;saved:string
  select:(editor:boolean)=>void;execute:(op:Operation)=>void
  zoom:()=>void;clear:()=>void;inspect:()=>void;restore:()=>void;download:()=>void
}
function Workbench(p:Tools){
  const disabled=p.busy||!p.live
  const editing=p.editor&&!!p.file
  const status=p.stage||(p.busy?"Выполняется…":p.live?"В работе":p.running?"Нет связи":p.draft?"Среда не запущена":"Остановлен")
  const zoom=p.full?"Вернуть обычный размер":"Развернуть рабочую область"
  const source=editing?"Редактор · "+p.file:"Файлы контейнера"
  const explain=editing?"Сохранить текст редактора в контейнер и проверить его":"Проверить файлы в контейнере без записи черновика"
  return <>
    <span className="lamp"/><b id="environment">{p.draft?p.file:"Bash"}</b>
    <span id="status" title={status}>{status}</span><span className="space"/>
    <a id="grafana" target="_blank" rel="noopener noreferrer" hidden={!p.dashboard} href={p.dashboard}>Grafana ↗</a>
    <select id="workFont" title="Размер текста редактора и терминала" aria-label="Размер текста редактора и терминала"
      value={p.fontSize} onChange={event=>p.resize(Number(event.target.value))}>
      {[12,13,14,15,16,17,18,19,20].map(n=><option key={n} value={n}>{n} px</option>)}
    </select>
    <button id="overview" disabled={p.busy||!p.running} onClick={p.inspect} title="Контейнеры этой задачи">Стенд</button>
    <button id="clear" hidden={editing} disabled={!p.live} onClick={p.clear} title="Очистить экран терминала" aria-label="Очистить экран терминала"><Trash2 size={16}/></button>
    <button id="zoom" title={zoom} aria-label={zoom} aria-pressed={p.full} onClick={p.zoom}>{p.full?<Minimize2 size={16}/>:<Maximize2 size={16}/>}</button>
    {createPortal(<>
      <button id="edit" aria-pressed={editing} aria-controls="editor" title="Редактор (Alt + `)" aria-keyshortcuts="Alt+`" disabled={p.busy} onClick={()=>p.select(true)}>
        <FileCode2 size={15}/><span>{p.file||"Код"}</span>
      </button>
      <button id="shell" aria-pressed={!editing} aria-controls="terminal" title="Терминал (Alt + `)" aria-keyshortcuts="Alt+`" disabled={disabled} onClick={()=>p.select(false)}>
        <Terminal size={15}/>Терминал
      </button>
      <span className="space"/>
      <button id="save" disabled={disabled||!editing} onClick={()=>p.execute("save")} title="Записать в контейнер (⌘S или Ctrl+S)" aria-keyshortcuts="Meta+S Control+S"><Save size={15}/>Записать</button>
    </>,p.tabs)}
    {createPortal(<>
      <button id="load" disabled={disabled} onClick={()=>p.execute("load")}>Из контейнера</button>
      <button id="undo" disabled={p.busy} onClick={p.restore}>Шаблон</button>
      <button id="export" title="Скачать текущий текст" onClick={p.download}><Download size={14}/>Скачать</button>
      <span id="saved">{p.saved}</span>
    </>,p.files)}
    {createPortal(<>
      <button id="reset" title="Сбросить окружение" aria-label="Сбросить окружение" disabled={p.busy||!p.running} onClick={()=>p.execute("reset")}><RotateCcw size={16}/></button>
      <button id="stop" title="Остановить окружение" aria-label="Остановить окружение" disabled={p.busy||!p.running} onClick={()=>p.execute("stop")}><Square size={15}/></button>
      <span id="checkSource" title={explain}>{source}</span>
      <button className="primary" id="check" title={explain+" (⌘ Enter или Ctrl Enter)"} aria-describedby="checkSource"
        aria-keyshortcuts="Meta+Enter Control+Enter" disabled={disabled} onClick={()=>p.execute("check")}>Проверить решение</button>
    </>,p.actions)}
  </>
}
let root:Root|undefined
export function renderTools(props:Tools){
  const view=root??=createRoot(props.bar)
  flushSync(()=>view.render(<Workbench {...props}/>))
}
