type Store=Pick<Storage,"getItem"|"setItem"|"removeItem">
type Assessment={role:string;key:string;exam:boolean}
export type Round={
  kind:string;ids:string[];pos:number;start:number;attempts:number;blind:boolean
  passed:Record<string,boolean>;checks?:Record<string,number>;legacyCounts?:boolean
  reserve?:string;assessment?:Assessment
}
const key="forge-round-3"
export function codeKey(round:Round|null,id:string){
  return round?"forge-session-"+round.start+"-"+id:"forge-code-"+id
}
function counters(value:unknown,ids:Set<string>,passes=false){
  return !!value && typeof value==="object" && !Array.isArray(value) &&
    Object.entries(value).every(([id,n])=>ids.has(id)&&(passes?typeof n==="boolean":Number.isSafeInteger(n)&&n>=0))
}
export function restore(store:Store,current:string|undefined,known:(id:string)=>boolean):Round|null{
  try{
    const s=JSON.parse(store.getItem(key)||"null")
    if(!Array.isArray(s?.ids)||!s.ids.length||!s.ids.every((id:unknown)=>typeof id==="string"&&known(id)))return null
    const ids=new Set<string>(s.ids)
    if(ids.size!==s.ids.length||!Number.isInteger(s.pos)||!s.ids[s.pos]||(current&&s.ids[s.pos]!==current))return null
    if(typeof s.kind!=="string"||typeof s.blind!=="boolean"||!Number.isFinite(s.start)||
       !Number.isSafeInteger(s.attempts)||s.attempts<0||!counters(s.passed,ids,true)||
       (s.checks!==undefined&&!counters(s.checks,ids)))return null
    const a=s.assessment
    if(a&&(typeof a.key!=="string"||typeof a.role!=="string"||typeof a.exam!=="boolean"||!s.blind))return null
    if(!s.checks&&s.attempts>0)s.legacyCounts=true
    return s
  }catch{return null}
}
function persist(store:Store,round:Round|null){
  if(round)store.setItem(key,JSON.stringify(round))
  else store.removeItem(key)
}
export function change(store:Store,drafts:Store,previous:Round|null,next:Round|null){
  if(previous&&previous.start!==next?.start){
    for(const id of previous.ids)drafts.removeItem(codeKey(previous,id))
  }
  persist(store,next)
  return next
}
export function record(store:Store,drafts:Store,round:Round,id:string,ok:boolean,solution?:string){
  if(round.ids[round.pos]!==id)return
  round.attempts++
  round.checks??={}
  round.checks[id]=(round.checks[id]||0)+1
  if(ok){
    round.passed[id]=true
    if(id==="60-reserve"&&solution)round.reserve=solution
    if(round.assessment?.exam&&round.ids.every(k=>round.passed[k]))
      drafts.setItem("exam:"+round.assessment.key,"passed")
  }
  persist(store,round)
}
export function create(kind:string,ids:string[],blind:boolean,assessment?:Assessment):Round{
  return {kind,ids,pos:0,start:Date.now(),attempts:0,passed:{},checks:{},blind,assessment}
}

type Lesson={id:string;requires?:string[];engine?:boolean;kind?:boolean;go?:boolean;title:string;items:{id:string;services?:unknown}[]}
type Track={key:string;name:string;ids:string[]}
export type Catalog={
  modules:Lesson[];tracks:Track[];current?:string;engine:boolean;kind:boolean
  progress:Record<string,[number,boolean|number]>
}
export type Selection={topic:string;area:string;pool:string}
export const areas:[string,string][]=[
  ["both","Все инциденты"],["61","HTTP и Linux"],["100","Витрина · PostgreSQL и Redis"],
  ["74","Kafka и RabbitMQ"],["145","Checkout · тревога 503"],
  ["151","Nginx и маршруты"],["152","PostgreSQL под нагрузкой"],
  ["153","Git и выпуск"],["154","Kubernetes и пробы"]
]
export function candidates(c:Catalog,duty:boolean,{topic,area,pool}:Selection){
  const track=c.tracks.find(t=>topic==="topic:"+t.key||(topic==="alg"&&t.key==="algo"))
  const ready=duty&&area==="ready"?new Set(shifts(c.modules,c.progress,c).filter(d=>d.ready).map(d=>d.id)):null
  const result=new Set<string>()
  for(const m of c.modules){
    if((m.engine&&!c.engine)||(m.kind&&!c.kind))continue
    if(duty){
      if(!areas.some(([id])=>id===m.id))continue
      if(ready?!ready.has(m.id):area!=="both"&&area!==m.id)continue
    }else if(topic==="completed"){
      if(!completed(m,c.progress))continue
    }else if(!(topic==="any"||topic===m.id||track?.ids.includes(m.id)||
      (topic==="here"&&m.id===c.current)||(topic==="live"&&m.items.some(t=>t.services))||
      (topic==="go"&&(m.go||m.id==="88"||m.id==="142"))))continue
    for(const {id} of m.items){
      if(duty?id==="145-load":topic==="go"&&id==="142-rate")continue
      const [attempts,done]=c.progress[id]||[0,false]
      if(duty||pool==="all"||(pool==="review"&&done)||(pool==="todo"&&!done)||
        (pool==="failed"&&attempts>(done?1:0)))result.add(id)
    }
  }
  return [...result]
}
export function sample(ids:string[],size:number){
  const pool=ids.slice()
  for(let i=pool.length-1;i>0;i--){
    const j=Math.floor(Math.random()*(i+1))
    ;[pool[i],pool[j]]=[pool[j],pool[i]]
  }
  return pool.slice(0,size)
}

type Progress=Catalog["progress"]
type LessonStatus=Pick<Lesson,"id"|"title"|"items"|"requires"|"engine"|"kind">
export function completed(lesson:LessonStatus,progress:Progress){
  return lesson.items.length>0 && lesson.items.every(t=>!!progress[t.id]?.[1])
}
const skills:Record<string,string>={
  "61":"Отличить отказ соединения от HTTP 503, найти процесс и проверить журнал.",
  "100":"Сравнить цену в PostgreSQL, Redis и ответе API. Исправить источник расхождения.",
  "74":"Проверить доставку события и восстановить обработку без повторного эффекта.",
  "145":"Связать ошибку заказа с метриками и трассировкой, проверить снятие тревоги.",
  "151":"Отличить ошибку прокси от ошибки приложения и починить маршрут, путь или заголовок.",
  "152":"Найти ожидающие процессы, восстановить пропущенные события и создать частичный индекс.",
  "153":"Вернуть активный релиз, сверить контрольные суммы, найти коммит в reflog и закрыть дыру в конвейере.",
  "154":"Починить selector, пробу готовности, порт Service и откатить плохую ревизию Deployment."
}
export function shifts(modules:LessonStatus[],progress:Progress,env:Pick<Catalog,"engine"|"kind">){
  const lessons=new Map(modules.map(m=>[m.id,m]))
  return areas.slice(1).flatMap(([id,title])=>{
    const incident=lessons.get(id)
    if(!incident)return []
    const required=incident.requires??[]
    const pending=required.filter(key=>{
      const lesson=lessons.get(key)
      return !lesson||!completed(lesson,progress)
    })
    const blocked=incident.kind&&!env.kind?"Нужен стенд kind":incident.engine&&!env.engine?"Нужен вложенный Docker":""
    return [{id,title,skill:skills[id],total:required.length,blocked,ready:!blocked&&required.length>0&&!pending.length,
      pending:pending.map(key=>({id:key,title:lessons.get(key)?.title??key}))}]
  })
}
