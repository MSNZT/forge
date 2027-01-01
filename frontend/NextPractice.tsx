import {Headphones,Shuffle,ArrowRight} from "lucide-react"
import {completed,shifts,type Catalog} from "./Practice"

export type Training={
  modules:Catalog["modules"];progress:Catalog["progress"];engine:boolean;kind:boolean
  setup:(mode:string,preset?:string)=>void
}

export function NextPractice({training,lesson}:{training:Training;lesson?:string}){
  const {modules,progress,setup}=training
  const eligible=modules.filter(m=>(!m.engine||training.engine)&&(!m.kind||training.kind)&&completed(m,progress))
  const practice=lesson?eligible.some(m=>m.id===lesson):eligible.length>0
  const available=shifts(modules,progress,training).filter(d=>d.ready&&(!lesson||
    d.id===lesson||modules.find(m=>m.id===d.id)?.requires?.includes(lesson)))
  if(!practice&&!available.length)return null
  return <section className="nextPractice" aria-label="Рекомендуемая тренировка">
    {practice&&<button data-mode="practice" type="button" onClick={()=>setup("Практика",lesson??"completed")}>
      <Shuffle size={19} aria-hidden/><span><b>Практика без подсказок</b>
      <small>{lesson?"Закрепи этот урок в случайном порядке":"Уроков в подборке · "+eligible.length}</small></span><ArrowRight size={18} aria-hidden/>
    </button>}
    {available.length>0&&<button data-mode="shift" type="button" onClick={()=>setup("Дежурство",available.length===1?available[0].id:"ready")}>
      <Headphones size={19} aria-hidden/><span><b>Можно на дежурство</b>
      <small>{available.length===1?available[0].title:"Подготовлено тем · "+available.length}</small></span><ArrowRight size={18} aria-hidden/>
    </button>}
  </section>
}
