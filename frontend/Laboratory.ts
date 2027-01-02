type FileOperation="load"|"save"|"submit"
type Lifecycle="start"|"reset"|"stop"
type Operation=Lifecycle|"check"|"load"|"save"
type Target={id:string;run:string|null;key:string;token:string}
type Check={ok:boolean;progress?:[number,number];detail?:string;solution?:string}
type FileResult={revision:string;text?:string}
type Instance={run:string|null;dashboard?:string;revision?:string}
type StoragePort=Pick<Storage,"getItem"|"setItem">
type LabView={
  target:()=>Target
  busy:()=>boolean;lock:(locked:boolean)=>void
  release:()=>Promise<boolean>;flush:()=>void
  file:()=>string|undefined;editing:()=>boolean;source:()=>string
  hasDraft:()=>boolean;load:(text:string)=>void;saved:()=>void
  preparing:()=>void;stage:(text:string)=>void;message:(text:string)=>void
  switched:(data:Instance,fresh:boolean)=>void;connect:()=>void
  expired:()=>void;restoreEditor:()=>void;update:()=>void
  checked:(data:Check,file:string|undefined,outdated:boolean)=>void
  activity:()=>number
}
const baseKey="forge-file-base"
const errorText=(error:unknown)=>error instanceof Error?error.message:String(error)
function post(t:Target,op:string,headers:Record<string,string>={},body?:string,signal?:AbortSignal){
  return fetch("/"+op+"/"+encodeURIComponent(t.id),{
    method:"POST",headers:{"X-Forge":t.token,"X-Run":t.run||"",...headers},body,signal
  })
}
async function decode(res:Response){
  if(res.status===413)throw Error("Файл слишком большой. Лимит редактора — 48 000 байт.")
  if(res.status===403)throw Error("Сервер перезапущен. Обнови страницу.")
  if(res.status===404)throw Error("Обнови страницу после перезапуска сервера Forge.")
  try{return await res.json()}
  catch{throw Error("Не удалось прочитать ответ сервера Forge (HTTP "+res.status+").")}
}

// A parked laboratory belongs to another task. Its response must never expire the active one.
export async function stopParked(id:string,run:string,token:string){
  const res=await post({id,run,token,key:""},"stop")
  const data=await decode(res)
  if(!res.ok)throw Error(data.error||"Не удалось остановить лабораторию.")
}

export function laboratory(view:LabView,store:StoragePort){
  let revision=""
  function current(t:Target){
    const now=view.target()
    return t.id===now.id&&t.run===now.run&&t.key===now.key&&t.token===now.token
  }
  function guard(t:Target){
    if(!current(t))throw Error("Задание или окружение изменилось. Ответ пропущен.")
  }
  function rememberRevision(value=""){
    const {run,key}=view.target()
    revision=value
    store.setItem(baseKey,JSON.stringify([run,key,revision]))
  }
  function restoredRevision(){
    const t=view.target()
    try{
      const [run,key,value]=JSON.parse(store.getItem(baseKey)||"[]")
      if(t.run&&t.run===run&&t.key===key&&typeof value==="string")return value
    }catch{}
    return ""
  }
  async function reply(res:Response,t:Target){
    const data=await decode(res)
    guard(t)
    if(data.expired){
      revision=""
      view.expired()
      if(!view.busy())view.update()
      throw Error(data.error||"Срок лаборатории истёк. Запусти её снова.")
    }
    if(!res.ok)throw Error(data.error||"Ошибка сервера "+res.status)
    return data
  }
  async function fileRequest(op:"submit",expected?:string,text?:string):Promise<FileResult&Check>
  async function fileRequest(op:"load"|"save",expected?:string,text?:string):Promise<FileResult>
  async function fileRequest(op:FileOperation,expected=revision,text=view.source()){
    const t=view.target()
    if(!t.run)throw Error("Для работы с файлом запусти лабораторию.")
    for(;;){
      guard(t)
      const res=await post(t,op,{"X-Revision":expected},op==="load"?undefined:text)
      if(res.status===409&&op!=="load"){
        const conflict=await decode(res.clone())
        guard(t)
        if(conflict.conflict&&typeof conflict.revision==="string"){
          if(view.source()!==text)throw Error("Черновик изменился. Повтори запись.")
          if(!confirm("Файл в контейнере изменился. Заменить его текстом из редактора? Отмена сохранит обе версии."))
            throw Error("Запись отменена. Скачай черновик, затем выбери «Из контейнера» для просмотра другой версии.")
          expected=conflict.revision
          continue
        }
      }
      const data=await reply(res,t)
      if(typeof data.revision!=="string")throw Error("Сервер не подтвердил версию файла.")
      if(op==="load"){
        if(typeof data.text!=="string")throw Error("Сервер не вернул содержимое файла.")
        if(view.source()!==text)throw Error("Черновик изменился во время загрузки. Текст в редакторе сохранён.")
        view.load(data.text)
      }
      rememberRevision(data.revision)
      if(op==="load"||view.source()===text)view.saved()
      return data
    }
  }
  async function change(t:Target,op:Lifecycle){
    let res=await post(t,op)
    if(res.status===428){
      const permission=await decode(res)
      guard(t)
      if(!permission.approval||!permission.message)throw Error("Не получены условия запуска стенда.")
      if(!confirm(permission.message))throw Error("Запуск отменён.")
      res=await post(t,op,{"X-Approval":permission.approval})
      if(res.status===428)throw Error("Окружение изменилось. Повтори запуск.")
    }
    const data:Instance=await reply(res,t)
    if(op!=="stop"&&!data.run)throw Error("Сервер не вернул идентификатор лаборатории.")
    const fresh=data.run!==t.run
    view.switched(data,fresh)
    revision=""
    if(!data.run)return
    if(view.file()){
      if(fresh)rememberRevision(data.revision)
      else{
        revision=restoredRevision()
        if(!view.hasDraft()){
          const active=view.target()
          try{await fileRequest("load")}
          catch(error){
            if(!current(active))throw error
            view.message(errorText(error))
          }
        }
      }
    }
    if(view.target().run===data.run)view.connect()
  }
  function watch(t:Target){
    const controller=new AbortController()
    let pending=false
    const timer=setInterval(async()=>{
      if(pending||!current(t))return
      pending=true
      try{
        const data=await (await fetch("/preparation",{signal:controller.signal})).json()
        if(!controller.signal.aborted&&current(t)&&data.stage)view.stage(data.stage)
      }catch{/* Progress is optional. Only the launch request determines success. */}
      finally{pending=false}
    },800)
    return ()=>{clearInterval(timer);controller.abort()}
  }
  async function action(op:Operation){
    if(view.busy())return false
    const t=view.target(),editing=view.editing(),preparing=op==="start"||op==="reset"
    let stopWatch:(()=>void)|undefined
    view.lock(true)
    try{
      if(preparing&&!await view.release())return false
      guard(t)
      if(preparing||op==="stop")view.preparing()
      view.message("")
      view.update()
      if(preparing)stopWatch=watch(t)
      if(op==="load"||op==="save")await fileRequest(op)
      else if(op==="check"){
        const file=editing?view.file():undefined,text=view.source(),activity=view.activity()
        const data:Check=file?await fileRequest("submit",revision,text):await reply(await post(t,"check"),t)
        guard(t)
        if(typeof data.ok!=="boolean")throw Error("Сервер не вернул результат проверки.")
        view.checked(data,file,activity!==view.activity()||!!file&&text!==view.source())
      }else await change(t,op)
      return true
    }catch(error){
      if(current(t)||!view.target().run)view.message(errorText(error))
      return false
    }finally{
      stopWatch?.()
      if(editing&&current(t))view.restoreEditor()
      view.lock(false)
      view.update()
      view.flush()
    }
  }
  async function overview(signal:AbortSignal){
    const t=view.target()
    const res=await post(t,"overview",{},undefined,signal)
    if(signal.aborted)throw Error("Окно закрыто.")
    const data=await reply(res,t)
    if(!Array.isArray(data.containers))throw Error("Не удалось получить список контейнеров.")
    return data.containers
  }
  async function example(source:string){
    if(view.busy())throw Error("Дождись завершения текущей операции.")
    const before=view.target()
    if(!before.run&&!await action("start"))throw Error("Не удалось запустить среду. Проверь сообщение в панели стенда.")
    const t=view.target()
    if(!t.run||before.id!==t.id||before.key!==t.key||before.token!==t.token||view.busy())
      throw Error("Окружение изменилось. Запусти пример снова.")
    view.lock(true)
    try{
      view.update()
      const data=await reply(await post(t,"example",{},source),t)
      if(typeof data.ok!=="boolean"||typeof data.output!=="string")throw Error("Нет результата выполнения.")
      return {ok:data.ok as boolean,output:data.output as string}
    }finally{
      view.lock(false)
      view.update()
      view.flush()
    }
  }
  return {example,overview,action,fileRequest,rememberRevision,restoredRevision,
    get revision(){return revision},set revision(value:string){revision=value}}
}
