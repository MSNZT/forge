import {useState} from "react"
import type {ExampleResult,Runner} from "./GoPlayground"

type TableResult=ExampleResult & {columns:string[];rows:(string|null)[][]}
function QueryTable({result,title}:{result:TableResult;title:string}){
  return <div className="queryTable" role="region" aria-label={title} tabIndex={0}>
    <table>
      <caption>{title} · {result.more?"первые 50 строк":"строк: "+result.rows.length}</caption>
      <thead><tr>{result.columns.map((name,i)=><th key={i} scope="col">{name}</th>)}</tr></thead>
      <tbody>{result.rows.map((row,i)=><tr key={i}>{row.map((value,j)=>
        <td key={j}>{value===null?<i>NULL</i>:value===""?<i>пустая строка</i>:value}</td>)}</tr>)}</tbody>
    </table>
  </div>
}

export function SQLExample({source,run}:{source:string;run:Runner}){
  const [query,edit]=useState(source)
  const [open,show]=useState(false)
  const [pending,lock]=useState(false)
  const [error,warn]=useState("")
  const [original,remember]=useState<TableResult>()
  const [changed,update]=useState<TableResult>()
  const modified=query!==source
  function change(text:string){
    edit(text)
    update(undefined)
    warn("")
  }
  async function execute(){
    if(pending||!query.trim())return
    lock(true)
    warn("")
    try{
      const data=await run(query)
      if(!data.ok||!Array.isArray(data.columns)||!Array.isArray(data.rows))
        throw Error(data.output||"Запрос не вернул таблицу.")
      const table={...data,columns:data.columns,rows:data.rows}
      if(modified)update(table)
      else remember(table)
    }catch(error){warn(error instanceof Error?error.message:String(error));show(true)}
    finally{lock(false)}
  }
  return <section className="sqlExample" aria-label="Пример PostgreSQL">
    <div className="queryActions">
      <button type="button" disabled={pending||!query.trim()} onClick={execute}>
        {pending?"Выполняется…":modified?"Выполнить изменения":"Выполнить запрос"}
      </button>
      <button type="button" aria-expanded={open} onClick={()=>show(!open)}>{open?"Свернуть редактор":"Изменить запрос"}</button>
      {modified&&<button type="button" disabled={pending} onClick={()=>change(source)}>Вернуть исходный</button>}
    </div>
    <small>PostgreSQL · один запрос на чтение в новой копии магазина. Файл answer.sql остаётся без изменений.</small>
    {open&&<textarea value={query} readOnly={pending} aria-label="SQL для эксперимента" spellCheck={false}
      rows={Math.min(14,Math.max(4,query.split("\n").length+1))} onChange={e=>change(e.target.value)}
      onKeyDown={e=>{if((e.metaKey||e.ctrlKey)&&e.key==="Enter"&&!e.nativeEvent.isComposing){e.preventDefault();void execute()}}}/>}
    <div aria-live="polite">
      {error&&<div className="queryError">{error}</div>}
      {original&&<QueryTable result={original} title="Исходный запрос"/>}
      {changed&&<QueryTable result={changed} title="Изменённый запрос"/>}
    </div>
  </section>
}
