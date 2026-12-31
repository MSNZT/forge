import {useState} from "react"

type Cell=string|number|boolean|null
export type DataSet=[number,string,[string,string,Cell[][]][],string]
export function DataExample({data:[,title,tables,note]}:{data:DataSet}){
  return <figure className="dataExample"><figcaption>{title}</figcaption>
    {tables.map(([caption,columns,rows],i)=>{
      const wide=columns.length>19||rows.some(row=>row.map(String).join(" ").length>20)
      return <div key={i} className={wide?"dataScroll wideData":"dataScroll"}>
        <table><caption>{caption}</caption>
          <thead><tr>{columns.split(" ").map((field,j)=><th key={j} scope="col">
            {/[а-я]/i.test(field)?field.replaceAll("_"," "):field}
          </th>)}</tr></thead>
          <tbody>{rows.map((row,j)=><tr key={j}>{row.map((v,k)=>
            <td key={k} className={v===null?"missingValue":undefined}>{v===null?"NULL":String(v)}</td>
          )}</tr>)}</tbody>
        </table>
      </div>
    })}
    <p>{note}</p>
  </figure>
}

export type GoModel={after:number;title:string;columns:string[];choices:string[];run:(i:number)=>[Cell[][],number,string]}
export function GoExample({model}:{model:GoModel}){
  const [selected,choose]=useState(0)
  const [rows,focus,text]=model.run(selected)
  return <section className="rentalDemo goExample">
    <small>GO  /  МОДЕЛЬ</small><h3>{model.title}</h3>
    <div className="demoControls">{model.choices.map((name,i)=>
      <button key={i} aria-pressed={i===selected} onClick={()=>choose(i)}>{name}</button>)}</div>
    <div className="demoGrid"><table aria-label={model.title}>
      <thead><tr>{model.columns.map((name,i)=><th key={i} scope="col">{name}</th>)}</tr></thead>
      <tbody>{rows.length?rows.map((row,i)=><tr key={i}>{row.map((v,j)=>
        <td key={j} className={focus===i?"changed":undefined}>{String(v)}</td>)}</tr>):
        <tr><td colSpan={model.columns.length}>Нет итераций</td></tr>}</tbody>
    </table></div>
    <output aria-live="polite">{text}</output>
  </section>
}

export function Ticket(){
  const [qty,set]=useState(3)
  return <div className="experiment"><strong>Измени число билетов</strong>
    <button aria-label="Убрать билет" disabled={qty===0} onClick={()=>set(qty-1)}>−</button>
    <b>{qty}</b><button aria-label="Добавить билет" disabled={qty===9} onClick={()=>set(qty+1)}>+</button>
    <output aria-live="polite">Cost(80, {qty}) → {qty*80} ₽</output>
  </div>
}

const initial={head:1,index:1,file:2,message:"В файле уже есть правка."}
export function GitIndex(){
  const [s,set]=useState(initial)
  const {head,index,file,message}=s
  const status=(head===index?" ":"M")+(index===file?" ":"M")
  return <section className="indexLab">
    <h3>Какую версию сохранит Git?</h3>
    <p>В модели один файл <code>version</code>. Подготовь v2 через <code>git add</code>, измени файл ещё раз и сделай коммит. Сравни три значения. Репозиторий в терминале останется без изменений.</p>
    <div className="snapshots">{["HEAD","Индекс","Файл"].map((label,i)=>
      <div key={label}><small>{label}</small><strong>v{[head,index,file][i]}</strong></div>)}</div>
    <button className="thinkAction" onClick={()=>set({...s,file:file+1,message:"Обновился только файл."})}>Изменить файл</button>
    <button className="thinkAction" onClick={()=>set({...s,index:file,message:"В индекс записана текущая версия файла."})}>git add version</button>
    <button className="thinkAction" onClick={()=>set({...s,head:index,message:index===head?"Нечего коммитить.":"Сохранён снимок v"+index+"."})}>git commit -m update</button>
    <button className="thinkAction" onClick={()=>set({...s,index:head,message:"Индекс снова совпадает с HEAD."})}>git restore --staged version</button>
    <button className="thinkAction" onClick={()=>set(initial)}>Сначала</button>
    <output aria-live="polite">{[message,status.trim()?"git status --short → "+status+" version":"Рабочая папка чиста",
      head===index?"Для коммита пока нет изменений.":"В коммит попадёт v"+index+"."].join("\n")}</output>
  </section>
}
