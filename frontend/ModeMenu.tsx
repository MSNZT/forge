import {useEffect,useRef,useState} from "react"
import {createRoot} from "react-dom/client"
import {flushSync} from "react-dom"
import {BookOpen,Ellipsis,GitBranch,Headphones,MessagesSquare,Play,SquareTerminal} from "lucide-react"

const entries=[
  ["practice","Практика",SquareTerminal],
  ["shift","Дежурство",Headphones],
  ["interview","Собеседование",MessagesSquare],
  ["atlas","Анимации алгоритмов",Play],
  ["path","Связи между темами",GitBranch],
  ["help","Помощь",BookOpen]
] as const

function ModeMenu({host}:{host:HTMLElement}){
  const [open,setOpen]=useState(false)
  const trigger=useRef<HTMLButtonElement>(null)
  const menu=useRef<HTMLDivElement>(null)
  useEffect(()=>{
    function close(){setOpen(false)}
    function outside(e:Event){if(e.target instanceof Node&&!host.contains(e.target))close()}
    host.addEventListener("dismiss",close)
    document.addEventListener("click",outside)
    document.addEventListener("focusin",outside)
    return ()=>{
      host.removeEventListener("dismiss",close)
      document.removeEventListener("click",outside)
      document.removeEventListener("focusin",outside)
    }
  },[host])
  function move(index:number){
    const buttons=menu.current!.querySelectorAll("button")
    buttons[(index+buttons.length)%buttons.length].focus()
  }
  return <div onKeyDown={e=>{
    if(e.key==="Escape"&&open){
      e.preventDefault()
      setOpen(false)
      trigger.current?.focus()
      return
    }
    if(!["ArrowUp","ArrowDown","Home","End"].includes(e.key))return
    e.preventDefault()
    const index=Array.from(menu.current!.querySelectorAll("button")).indexOf(document.activeElement as HTMLButtonElement)
    if(!open)flushSync(()=>setOpen(true))
    move(e.key==="Home"?0:e.key==="End"?-1:e.key==="ArrowUp"?(index<0?-1:index-1):index+1)
  }}>
    <button id="more" ref={trigger} aria-label="Дополнительные режимы" aria-controls="drawer"
      aria-expanded={open} onClick={()=>setOpen(!open)}><Ellipsis size={21} aria-hidden/></button>
    <div id="drawer" ref={menu} hidden={!open}>
      {entries.map(([key,title,Icon])=><button key={key} onClick={()=>{
        setOpen(false)
        trigger.current?.focus()
        document.getElementById(key)?.click()
      }}><Icon size={17} aria-hidden/>{title}</button>)}
    </div>
  </div>
}
export function mountModeMenu(host:HTMLElement){
  const root=createRoot(host)
  flushSync(()=>root.render(<ModeMenu host={host}/>))
}
