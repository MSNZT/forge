import {Snippet} from "./Snippet"
import {Fragment,useMemo,useState} from "react"

export type ProjectSpec={
  brief:[string,string[]][];contract:string
  store:Pick<Storage,"getItem"|"setItem">
}
type Field={primary:boolean;to?:string}
type Link={from:string;to:string}
function parseDesign(text:string){
  const tables=new Map<string,Map<string,Field>>(),links:Link[]=[],warnings:string[]=[],advice:string[]=[]
  const id=/^[\p{L}_][\p{L}\d_]*$/u;
  const lines=text.split("\n");
  for(let i=0;i<lines.length;i++) {
    if(!lines[i].trim())continue;
    const [name,body,extra]=lines[i].split(":").map(s=>s.trim());
    if(!id.test(name)||!body||extra!==undefined||tables.has(name)){
      warnings.push("Строка "+(i+1)+". Укажи уникальное имя таблицы, двоеточие и поля.");
      continue;
    }
    const fields=new Map<string,Field>();
    tables.set(name,fields);
    for(const input of body.split(",")){
      const [raw,to,tail]=input.split(">").map(s=>s.trim());
      const primary=raw.startsWith("*"), field=primary?raw.slice(1).trim():raw;
      if(!id.test(field)||fields.has(field)||tail!==undefined){
        warnings.push("Строка "+(i+1)+". Проверь имя или повтор поля «"+input.trim()+"».");
        continue;
      }
      fields.set(field,{primary,to});
      if(to!==undefined) links.push({from:name+"."+field,to});
    }
    if(![...fields.values()].some(f=>f.primary))warnings.push("У "+name+" пока нет первичного ключа.");
  }
  for(const {from,to} of links){
    const [table,key,extra]=to.split(".")
    const fields=tables.get(table),target=fields?.get(key)
    if(extra!==undefined||!fields||!target){
      warnings.push("Проверь ссылку "+from+" → "+(to||"?")+". Такого поля нет.")
      continue
    }
    const primary=[...fields].filter(([,v])=>v.primary).map(([name])=>name)
    if(target.primary&&primary.length>1){
      advice.push(to+" входит в составной ключ ("+primary.join(", ")+"). Для ссылки на весь ключ укажи все его поля в одном FOREIGN KEY. Для ссылки только на "+key+" нужна отдельная гарантия уникальности.")
    }else if(!target.primary){
      advice.push("Проверь уникальность "+to+" в SQL. Эскиз не описывает ограничения UNIQUE.")
    }
  }
  return {tables,links,warnings,advice:[...new Set(advice)]}
}
type Model=ReturnType<typeof parseDesign>

function Diagram({model}:{model:Model}){
  const pos=new Map<string,number>()
  let y=10,width=300
  const boxes=[...model.tables].map(([name,fields])=>{
    const top=y
    width=Math.max(width,name.length*10+104)
    y+=35
    const entries=[...fields].map(([field,info])=>{
      const center=y+10
      pos.set(name+"."+field,center)
      width=Math.max(width,field.length*10+104)
      y+=27
      return {field,center,...info}
    })
    y+=25
    return {name,top,entries}
  })
  const edges=model.links.flatMap(({from,to})=>{
    const a=pos.get(from),b=pos.get(to)
    return a===undefined||b===undefined?[]:[{a,b,from,to}]
  })
  const x=width+5
  return <>
    <div className="erCanvas" tabIndex={0} role="region" aria-label="Схема таблиц">
      <svg role="img" width={width+36+edges.length*14} height={y}>
        <title>Стрелка ведёт от внешнего ключа к полю родительской таблицы</title>
        {boxes.map(({name,top,entries})=><g key={name}>
          <rect x={5} y={top} width={width} height={40+entries.length*27} rx={10} fill="white" stroke="#b8c5e1"/>
          <text x={17} y={top+23} fill="#364e86" fontWeight={700}>{name}</text>
          {entries.map(({field,center,primary,to})=><g key={field}>
            <text x={17} y={center+5} fill="#20283f">{field}</text>
            <text x={width-8} y={center+5} textAnchor="end" fill="#435b89" fontSize={12}>
              {[primary?"PK":"",to!==undefined?"FK":""].filter(Boolean).join(" · ")}
            </text>
          </g>)}
        </g>)}
        {edges.map(({from,to,a,b},i)=>{
          const lane=x+16+i*14,color=["#465da0","#875b9f","#996223"][i%3]
          return <g key={from}>
            <title>{from+" → "+to}</title>
            <path d={a===b?`M${x} ${a-8} H${lane} V${b} H${x}`:`M${x} ${a} H${lane} V${b} H${x}`} fill="none" stroke={color} strokeWidth={1.8}/>
            <path d={`M${x} ${b} l7 -4 v8 z`} fill={color}/>
          </g>
        })}
      </svg>
    </div>
    {!!edges.length&&<samp>{edges.map(edge=>edge.from+" → "+edge.to).join("\n")}</samp>}
  </>
}

export function DesignProject({id,project}:{id:string;project:ProjectSpec}){
  const {store,brief,contract}=project,key="forge-design-"+id
  const [text,set]=useState(()=>store.getItem(key)||"")
  const model=useMemo(()=>parseDesign(text),[text])
  return <section className="designProject">
    {brief.map(([title,lines])=><Fragment key={title}>
      <h2>{title}</h2><ul>{lines.map(line=><li key={line}>{line}</li>)}</ul>
    </Fragment>)}
    <section className="referenceBlock"><h3>Интерфейс приложения</h3><Snippet>{contract}</Snippet></section>
    <h2>Мой ER-эскиз</h2>
    <p>Одна строка соответствует одной таблице. Отметь звёздочкой каждое поле первичного ключа (PK). Для внешнего ключа (FK) после знака &gt; укажи таблицу и поле. В примере каждая книга ссылается на автора.</p>
    <samp>{"authors: *id, name\nbooks: *id, author_id > authors.id, title"}</samp>
    <textarea aria-label="Таблицы и связи" spellCheck={false} maxLength={4000} placeholder="Имя таблицы: *ключ, поле"
      defaultValue={text} onInput={e=>{const value=e.currentTarget.value;store.setItem(key,value);set(value)}}/>
    <output aria-live="polite">{model.warnings.join("\n")||(model.tables.size?
      "Таблиц — "+model.tables.size+". Ссылок — "+model.links.length+".":"Введи первую таблицу, чтобы увидеть схему.")}</output>
    {model.advice.map(note=><div className="designAdvice" key={note}>{note}</div>)}
    {!!model.tables.size&&<Diagram model={model}/>}
    <h3>Почему схема устроена так</h3>
    <textarea aria-label="Обоснование ключей" defaultValue={store.getItem(key+"-note")||""}
      placeholder="Почему выбрал эти ключи? Что останется в старом счёте после смены цены?"
      onInput={e=>store.setItem(key+"-note",e.currentTarget.value)}/>
    <p>Эскиз помогает проверить имена и ссылки. Он не подтверждает 3НФ и не изменяет SQL. Для автоматической проверки перенеси структуру, ключи и ограничения в migration.sql.</p>
  </section>
}
