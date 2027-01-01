import {createRoot} from "react-dom/client"
import {flushSync} from "react-dom"
import {stopParked} from "./Laboratory"

type Tab="task"|"theory"|"notes"|"recap"
type Task={id:string;title:string;assessmentOnly?:boolean}
type Lesson={id:string;title:string;items:Task[]}
type Track={name:string;key:string}
type Role=Track&{blocks:[string,string,number[]][]}
type Round={pos:number;ids:string[];blind?:boolean;assessment?:{role:string};passed:Record<string,boolean>}
type Parked={current?:string;run?:string}
type Context={
  busy:boolean;run:string|null;passedRun:string|null;token:string
  item:Task;moduleNow:Lesson;session:Round|null;career:Role|null
  store:Pick<Storage,"getItem"|"setItem">
  byID:(id:string)=>Task|undefined;locate:(task:Task)=>Lesson;done:(task:Task)=>boolean
  roleBy:(key:string|null)=>Role|undefined;trackFor:(m:Lesson)=>Track
  catalog:(key?:string,query?:string)=>void;hasTrack:(key:string)=>boolean
  showRole:(role:Role,index?:number)=>void;showProfessions:()=>void
  select:(task:Task,restore:boolean,tab:Tab)=>Promise<boolean|undefined>
  transition:(task:Task,next:null,advance?:boolean)=>Promise<void>
  read:(tab:Tab)=>void;focus:(query:string)=>void;watch:(name:string)=>void
  missing:(link:HTMLAnchorElement)=>void
}
const offline=location.protocol==="file:"
const address=()=>offline?location.hash.slice(1)||"/":location.pathname+location.search
export const href=(path:string)=>offline?"#"+path:path
export const link=(path:string)=>({href:href(path),"data-forge":path})
const parse=(path:string)=>new URL(path,"https://forge.invalid/")
const byId=(id:string)=>document.getElementById(id)!
const tabs={task:"Задание",theory:"Теория",notes:"Заметки",recap:"Итог"}
const overlays=["practice","shift","interview","path","help"]
const portal=()=>document.body.classList.contains("portal")
const blockIndex=(role:Role,m:Lesson)=>role.blocks.findIndex(b=>b[2].includes(Number(m.id)))
const label=(name:string)=>{document.title=name+" · Forge"}

export function createNavigation(c:Context){
  const trail=createRoot(byId("crumb"))
  const reader=byId("read")
  let current="",restoring=false,pending=false,sequence=0
  let parked:{id:string;run:string}|null=null
  function taskPath(t:Task,mode:Tab="task",role?:Role|null){
    const path="/learn/"+encodeURIComponent(t.id)+"/"+mode
    return role&&blockIndex(role,c.locate(t))>=0?path+"?career="+encodeURIComponent(role.key):path
  }
  function lessonPath(m:Lesson,role?:Role|null){
    return taskPath(m.items.find(t=>!c.done(t))||m.items[0],"theory",role)
  }
  function rolePath(role:Role,index:number){
    const first=role.blocks[index]?.[2][0]
    return "/careers/"+role.key+(first===undefined?"":"?block="+first)
  }
  function record(path:string,name:string,replace=false){
    label(name)
    if(restoring){current=path;return}
    if(path===current&&path===address())return
    sequence++
    history[replace||!current?"replaceState":"pushState"]({forge:path},"",href(path))
    current=path
  }
  function anchor(text:string,path:string,cls=""){
    const a=document.createElement("a")
    a.className="routeLink "+cls
    a.href=href(path)
    a.dataset.forge=path
    a.textContent=text
    return a
  }
  function lesson(tab:Tab,name:string){
    const m=c.moduleNow,group=c.trackFor(m)
    const index=c.career?blockIndex(c.career,m):-1
    const role=index>=0?c.career:null
    record(taskPath(c.item,tab,role),name)
    const parent=role?rolePath(role,index):"/tracks/"+group.key
    flushSync(()=>trail.render(<>
      <a className="routeLink" {...link(parent)}>{role?.name||group.name}</a>
      <span aria-hidden="true">/</span>
      <a className="routeLink" {...link(taskPath(c.item,"theory",role))}>{m.title}</a>
      <span aria-hidden="true">/</span><b aria-current="page">{tabs[tab]}</b>
    </>))
  }
  function catalogue(group?:Track){record(group?"/tracks/"+group.key:"/",group?.name||"Направления")}
  function rememberSearch(value:string){record(value?"/?q="+encodeURIComponent(value):"/","Направления",true)}
  function park(data:Parked){
    if(data.current&&data.run)parked={id:data.current,run:data.run}
  }
  function resume(t:Task){
    if(!parked||parked.id!==t.id)return false
    c.run=parked.run
    parked=null
    return true
  }
  async function releaseParked(){
    if(!parked)return true
    const old=parked
    if(!confirm("В другом задании работает лаборатория «"+(c.byID(old.id)?.title||old.id)+"». Остановить её и удалить временные файлы перед запуском новой?"))return false
    await stopParked(old.id,old.run,c.token)
    if(parked!==old)return false
    parked=null
    return true
  }
  function panel(name:string|null){
    if(!current)return
    const u=parse(current)
    if(name)u.searchParams.set("panel",name)
    else u.searchParams.delete("panel")
    record(u.pathname+u.search,document.title.replace(/ · Forge$/,""),true)
  }
  async function openLesson(task:Task,mode:Tab,params:URLSearchParams,initial:boolean,direct:boolean){
    let t=task
    const round=c.session
    if(round&&round.ids[round.pos]!==t.id){
      if(initial)t=c.byID(round.ids[round.pos])||t
      else if(!confirm("Выйти из серии? Её черновики будут удалены."))return false
      else{
        await c.transition(t,null)
        if(c.session)return false
      }
    }
    const m=c.locate(t)
    if(t.assessmentOnly&&!c.session?.assessment){
      const role=c.roleBy(params.get("career"))||c.roleBy("backend")
      const block=role?blockIndex(role,m):-1
      if(role&&block>=0)c.showRole(role,block)
      else c.catalog(c.trackFor(m).key)
      return true
    }
    const previous=c.career
    const role=c.roleBy(c.session?.assessment?.role||params.get("career"))
    c.career=role&&blockIndex(role,m)>=0?role:null
    const tab=c.session?.blind&&(c.session.assessment||!c.session.passed[t.id])?"task":mode
    if(t===c.item&&!portal()){
      document.body.classList.remove("show")
      c.read(tab)
    }else{
      // History traversal must never discard files from a previous task.
      const advance=direct&&!c.session&&tab==="task"&&c.run&&c.passedRun===c.run&&!portal()&&
        c.moduleNow.items[c.moduleNow.items.indexOf(c.item)+1]===t
      if(advance)await c.transition(t,null,true)
      const ok=advance?c.item===t:await c.select(t,false,tab)
      if(!ok){c.career=previous;return false}
    }
    const query=params.get("find")
    if(tab==="theory"&&query&&c.item===t){
      const destination=parse(current)
      destination.searchParams.set("find",query)
      current=destination.pathname+destination.search
      c.focus(query)
    }
    return true
  }
  async function display(path:string,initial:boolean,direct:boolean){
    const url=parse(path),params=url.searchParams
    const page=url.pathname.replace(/\/+$/,"")||"/"
    const nodes=page.split("/").slice(1)
    const [kind,slug,mode]=nodes
    const role=kind==="careers"&&nodes.length===2?c.roleBy(slug):undefined
    const task=kind==="learn"&&nodes.length===3?c.byID(slug):undefined
    if(page==="/")c.catalog(undefined,params.get("q")||"")
    else if(page==="/careers")c.showProfessions()
    else if(kind==="tracks"&&nodes.length===2&&c.hasTrack(slug))c.catalog(slug)
    else if(role){
      const index=role.blocks.findIndex(b=>String(b[2][0])===params.get("block"))
      c.showRole(role,index<0?undefined:index)
    }else if(task&&Object.hasOwn(tabs,mode)){
      if(!await openLesson(task,mode as Tab,params,initial,direct))return false
    }else{
      c.career=null
      c.missing(anchor("К направлениям","/","cta"))
      record(path,"Страница не найдена",true)
      return true
    }
    const key=params.get("panel")
    if(key&&overlays.includes(key))byId(key).click()
    else if(key&&/^atlas-[a-zA-Z0-9_-]+$/.test(key))c.watch(key.slice(6))
    return true
  }
  async function go(path:string,fromBrowser=false,initial=false){
    if(restoring||c.busy){
      if(fromBrowser)pending=true
      return
    }
    if(!initial&&path===current&&path===address()){document.body.classList.remove("show");return}
    const previous=current,oldTitle=document.title,turn=++sequence
    const top=c.store.getItem("position:"+path)
    restoring=true
    try{
      for(const dialog of document.querySelectorAll<HTMLDialogElement>("dialog[open]"))dialog.close()
      if(!await display(path,initial,!initial&&!fromBrowser)){
        current=previous
        document.title=oldTitle
      }
      if(!pending){
        const method=initial||fromBrowser||current===previous?"replaceState":"pushState"
        history[method]({forge:current},"",href(current))
        if(fromBrowser&&top!==null&&Number.isFinite(Number(top))&&current===path){
          requestAnimationFrame(()=>{
            if(sequence!==turn||current!==path)return
            if(portal())window.scrollTo(0,Number(top))
            else reader.scrollTop=Number(top)
          })
        }
      }
    }finally{
      restoring=false
      flush()
    }
  }
  function flush(){
    if(!c.busy&&!restoring&&pending){
      pending=false
      queueMicrotask(()=>go(address(),true))
    }
  }
  function init(data:Parked){
    park(data)
    history.scrollRestoration="manual"
    function savePosition(event:Event){
      if(!current||restoring||pending)return
      if((event.currentTarget===window)!==portal())return
      c.store.setItem("position:"+current,String(portal()?scrollY:reader.scrollTop))
    }
    window.addEventListener("scroll",savePosition,{passive:true})
    reader.addEventListener("scroll",savePosition,{passive:true})
    window.addEventListener("message",event=>{
      const key=event.data?.forgeAlgorithm
      const iframe=document.querySelector<HTMLIFrameElement>("#screen iframe")
      if(iframe&&(byId("viewer") as HTMLDialogElement).open&&event.source===iframe.contentWindow&&
        typeof key==="string"&&/^[a-zA-Z0-9_-]+$/.test(key))panel("atlas-"+key)
    })
    window.addEventListener("popstate",()=>go(address(),true))
    if(offline)window.addEventListener("hashchange",()=>{if(address()!==current)go(address(),true)})
    document.addEventListener("click",event=>{
      if(!(event.target instanceof Element))return
      const a=event.target.closest<HTMLAnchorElement>("a[data-forge]")
      if(!a?.dataset.forge||event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||
        event.altKey||event.shiftKey||a.hasAttribute("download")||a.target&&a.target!=="_self")return
      event.preventDefault()
      void go(a.dataset.forge)
    })
    for(const key of overlays)byId(key).addEventListener("click",()=>{
      if(document.querySelector("dialog[open]"))panel(key)
    })
    for(const dialog of document.querySelectorAll("dialog")){
      dialog.addEventListener("close",()=>{
        if(!document.querySelector("dialog[open]")&&current&&parse(current).searchParams.has("panel"))panel(null)
      })
    }
    return go(address(),true,true)
  }
  return {link:anchor,taskPath,lessonPath,rolePath,record,catalogue,lesson,rememberSearch,init,flush,panel,
    park,resume,releaseParked,hasParked:()=>!!parked,parkedTask:()=>parked&&!c.byID(parked.id)?.assessmentOnly&&c.byID(parked.id)}
}
