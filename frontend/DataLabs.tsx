import {useState,type ReactElement} from "react"
import {Range} from "./Operations"

type Cells=(string|number)[]
function Table({caption,columns,rows}:{caption:string;columns:string[];rows:Cells[]}){
  return <div className="dataScroll"><table aria-label={caption}>
    <thead><tr>{columns.map(name=><th key={name} scope="col">{name}</th>)}</tr></thead>
    <tbody>{rows.map((row,i)=><tr key={i}>{row.map((value,k)=>
      <td key={k} className={value==="Ждём"?"pending":value==="Да"?"returned":undefined}>{value}</td>)}</tr>)}</tbody>
  </table></div>
}

function Host(){
  const [host,setHost]=useState("api.test"),[path,setPath]=useState("/health")
  const replies:Record<string,string>={
    "api.test/health":"200 · ready — приложение готово.",
    "admin.test/health":"200 · admin-ready — ответила панель.",
    "api.test/empty":"204 · Запрос выполнен без тела ответа. Проверка на точный код 200 не пройдёт.",
    "api.test/orders":"503 · busy — маршрут найден, сервис занят."
  }
  return <section className="hostDemo virtualHost">
    <b>Два сайта на 127.0.0.1:8080</b>
    <p>Оставь путь <code>/health</code> и смени имя сайта. Адрес соединения остаётся тем же. В этом примере сервер выбирает сайт по заголовку <code>Host</code>, затем ищет путь на выбранном сайте.</p>
    <select aria-label="Имя сайта" value={host} onChange={e=>setHost(e.target.value)}>
      {["api.test","admin.test","127.0.0.1"].map(h=><option key={h}>{h}</option>)}</select>
    <select aria-label="Путь запроса" value={path} onChange={e=>setPath(e.target.value)}>
      {["/health","/orders","/empty","/missing"].map(p=><option key={p}>{p}</option>)}</select>
    <div className="requestLine"><code data-http-request="">{"GET "+path+" HTTP/1.1\nHost: "+host+":8080"}</code></div>
    <output aria-live="polite">{replies[host+path]||"404 · missing — у этого сайта нет такого маршрута."}</output>
  </section>
}

function Access(){
  const [id,select]=useState("reports"),[active,set]=useState("yes")
  const failure=id==="none"?"Токен отсутствует":active==="no"?"active = false":id==="audit"?"Токен выдан для другого API":""
  const rows=["GET","POST","DELETE"].map(method=>{
    const allowed=method==="GET"||method==="POST"&&id==="billing"
    return [method,failure?401:allowed?204:403,failure||(allowed?"Разрешено":"Нет права на метод")]
  })
  return <section className="hostDemo accessDemo">
    <b>Доступ к /orders</b>
    <label>Клиент <select name="apiClient" value={id} onChange={e=>select(e.target.value)}>
      <option>reports</option><option>billing</option><option>audit</option><option value="none">Без токена</option>
    </select></label>
    <label>Токен <select name="tokenState" disabled={id==="none"} value={active} onChange={e=>set(e.target.value)}>
      <option value="yes">Активен</option><option value="no">Неактивен</option>
    </select></label>
    <Table caption="Запросы к /orders" columns={["Метод","HTTP","Причина"]} rows={rows}/>
    <output aria-live="polite">{failure?"401 возникает до проверки прав. Для этого API нужен действующий токен с правильной аудиторией.":
      "API принял токен. Для каждого метода он проверяет права отдельно. Код 403 означает, что клиент распознан, но вызов ему запрещён."}</output>
  </section>
}

function Conversion(){
  const [orders,set]=useState([1,0,0,0])
  const buyers=orders.filter(n=>n>0).length
  return <section className="hostDemo metricDemo">
    <b>Повторная покупка и конверсия</b>
    <p>Из четырёх клиентов пока заплатил один. Добавь оплату первому клиенту, затем второму. Для конверсии каждый покупатель учитывается один раз.</p>
    <div>Оплаты по клиентам · {orders.join(" / ")}</div>
    {orders.map((_,k)=><button key={k} onClick={()=>set(prev=>prev.map((n,i)=>n+Number(i===k)))}>Клиент {k+1}</button>)}
    <button onClick={()=>set([1,0,0,0])}>Сбросить</button>
    <output aria-live="polite">Оплат {orders.reduce((a,b)=>a+b)} · Покупателей {buyers} из 4 · Конверсия {buyers*25}%</output>
  </section>
}

function Cohort(){
  const [end,set]=useState(6)
  const rows:Cells[]=[]
  let observed=0,returned=0
  for(const [i,dates] of [[1,2,2],[1,3],[1],[5,6],[6]].entries()){
    const visible=dates.filter(day=>day<=end)
    if(!visible.length)continue
    const d1=visible[0]+1,ready=d1<=end,back=visible.includes(d1)
    observed+=Number(ready)
    returned+=Number(back)
    rows.push([i+1,visible.join(", "),d1,!ready?"Ждём":back?"Да":"Нет"])
  }
  return <section className="hostDemo metricDemo cohortDemo">
    <b>Граница наблюдения</b>
    <p>D1 — следующий календарный день после первой оплаты. Считаем долю клиентов, снова оплативших в этот день. При двух оплатах за день клиент всё равно учитывается один раз.</p>
    <Range name="Данные полны по" unit=" января" min={1} max={7} value={end} set={set}/>
    <Table caption="Оплаты по календарным дням января" columns={["Клиент","Дни оплат","Дата D1","Возврат"]} rows={rows}/>
    <output aria-live="polite">D1 · {observed?returned+" из "+observed+" · "+(100*returned/observed).toLocaleString("ru-RU",{maximumFractionDigits:2})+"%":"нет завершённых наблюдений · NULL"}. Ожидают следующего дня — {rows.length-observed}.</output>
    <p>Сравни 6 и 7 января. Новых оплат нет, но для клиента 5 становится известен результат. Теперь он входит в знаменатель.</p>
  </section>
}

function Frames(){
  const stream=[0,2,79,75,0,1,65]
  const [offset,set]=useState(0)
  const parsed:string[]=[]
  let i=0
  while(offset-i>=2){
    const size=stream[i]*256+stream[i+1]
    if(offset-i<2+size)break
    parsed.push(String.fromCharCode(...stream.slice(i+2,i+2+size)))
    i+=2+size
  }
  const done=offset===stream.length
  const waiting=done?"Поток разобран.":offset-i<2?"Для длины нужно ещё байтов — "+(2-offset+i)+".":
    "Для тела нужно ещё байтов — "+(stream[i]*256+stream[i+1]+2-offset+i)+"."
  return <section className="hostDemo metricDemo frameDemo">
    <b>Два сообщения в одном потоке</b>
    <p>Первые два байта каждого сообщения задают длину тела. Старший байт идёт первым, поэтому 0 и 2 означают два байта. Дважды прочитай по три байта. Обрати внимание, где закончился первое сообщение приложения.</p>
    <div className="frameBytes">{stream.map((value,k)=>{
      const header=[0,1,4,5].includes(k)
      return <span key={k} className={(header?"size":"data")+(k<offset?" seen":"")}>{header?value:String.fromCharCode(value)}</span>
    })}</div>
    {[1,3].map(n=><button key={n} disabled={done} onClick={()=>set(prev=>Math.min(prev+n,stream.length))}>
      {n===1?"Прочитать 1 байт":"Прочитать до 3 байтов"}</button>)}
    <button onClick={()=>set(0)}>Сначала</button>
    <output aria-live="polite">Прочитано {offset} из 7. Готовые сообщения — {parsed.join(", ")||"пока нет"}. {waiting}</output>
  </section>
}

function Isolation(){
  const [step,set]=useState(0)
  const labels=["Касса Б продаёт одну коробку","Повторить чтение в А","Начать новую транзакцию в А","Сначала"]
  const notes=["Касса А начала транзакцию и прочитала остаток. Сравни два уровня изоляции для одного и того же отчёта.",
    "Б уже зафиксировала продажу. Какое число увидит А при повторном чтении?",
    "В Read Committed новый SELECT получает новый снимок и видит продажу. В Repeatable Read сохраняется снимок первого чтения.",
    "Теперь обе новые транзакции видят продажу."]
  return <section className="hostDemo metricDemo snapshotDemo">
    <b>Два снимка одной продажи</b>
    <div aria-live="polite">
      <output data-isolation="rc">Read Committed · {["5","5 → ?","5 → 4","5 → 4 → 4"][step]}</output>
      <output data-isolation="rr">Repeatable Read · {["5","5 → ?","5 → 5","5 → 5 → 4"][step]}</output>
      <div>{notes[step]}</div>
    </div>
    <button onClick={()=>set(i=>(i+1)%4)}>{labels[step]}</button>
  </section>
}

function Sale(){
  const [stock,set]=useState(5),[commit,decide]=useState(true)
  const left=commit?stock-2:stock,enough=left>=4
  return <section className="hostDemo metricDemo queryDemo saleRace">
    <b>Два UPDATE на одну строку</b>
    <p>Касса А списывает две коробки, Б — четыре. Каждая проверяет достаточность остатка в WHERE того же UPDATE. Касса Б фиксирует успешную продажу.</p>
    <Range name="Коробок до продажи" min={2} max={9} value={stock} set={set}/>
    <select aria-label="Чем закончится продажа А" value={commit?"commit":"rollback"} onChange={e=>decide(e.target.value==="commit")}>
      <option value="commit">А фиксирует продажу</option><option value="rollback">А отменяет продажу</option>
    </select>
    <Table caption="Две транзакции Read Committed" columns={["Шаг","Касса А","Касса Б"]} rows={[
      [1,"Списала 2, осталось "+(stock-2),"—"],
      [2,"Держит строку",stock>=4?"Ждёт строку":"Сразу отказ"],
      [3,commit?"COMMIT":"ROLLBACK",stock>=4?"Проверяет "+left+" ≥ 4":"Без ожидания"],
      [4,"—",enough?"Вернула "+(left-4):"Нет строк"]
    ]}/>
    <output aria-live="polite">Остаток после обеих касс — {enough?left-4:left}. {stock<4?
      "Ещё до продажи А было меньше четырёх коробок. Строка не подходит под WHERE, ждать незачем.":enough?
      "После снятия блокировки условие выполнено. Б списывает четыре. Даже если осталось ноль, RETURNING возвращает строку.":
      "Б дождалась фиксации А. Повторная проверка условия не прошла, поэтому списания Б нет."}</output>
  </section>
}

function Query(){
  const [step,set]=useState(0)
  const source:[number,number,string][]=[[1,100,"paid"],[2,200,"new"],[3,300,"paid"],[4,200,"paid"],[5,200,"cancelled"],[6,100,"paid"]]
  const labels=["Оставить оплаченные","Отсортировать","Взять первые две","Сначала"]
  const tips=["У каждой строки есть номер, сумма и статус. До ORDER BY порядок вывода не гарантирован.",
    "Заказы 2 и 5 исключены по статусу. Как поставить самую крупную сумму первой?",
    "У заказов 1 и 6 поровну. Второй ключ сортировки ставит меньший номер выше.",
    "Остались номера 3 и 4. Исходные данные не изменились."]
  let rows=step?source.filter(r=>r[2]==="paid"):source
  if(step>1)rows.sort((a,b)=>b[1]-a[1]||a[0]-b[0])
  if(step>2)rows=rows.slice(0,2)
  return <section className="hostDemo metricDemo queryDemo">
    <b>Два самых дорогих оплаченных заказа</b>
    <code>{["SELECT id, amount, status FROM orders","WHERE status = 'paid'","ORDER BY amount DESC, id","LIMIT 2"].slice(0,step+1).join("\n")+";"}</code>
    <Table caption="Результат запроса по шагам" columns={["id","amount","status"]} rows={rows}/>
    <output aria-live="polite">{tips[step]}</output>
    <button onClick={()=>set(s=>(s+1)%4)}>{labels[step]}</button>
  </section>
}

function Join(){
  const [filter,set]=useState("on")
  const on=filter==="on",either=filter==="either"
  const orders=[{id:7,client:1,status:"paid"},{id:8,client:1,status:"new"},{id:9,client:2,status:"new"}]
  const rows:Cells[]=[]
  for(const [i,name] of ["Анна","Илья","Олег"].entries()){
    const matches=orders.filter(o=>o.client===i+1&&(!on||o.status==="paid"))
    for(const order of matches.length?matches:[null]){
      if(!on&&order?.status!=="paid"&&!(either&&!order))continue
      rows.push([name,order?.id??"NULL",order?.status??"NULL"])
    }
  }
  return <section className="hostDemo metricDemo queryDemo joinDemo">
    <b>Вернуть всех клиентов и показать только их оплаты</b>
    <p>У Анны оплачен заказ 7 и открыт заказ 8. У Ильи только новый заказ 9. У Олега заказов нет. Перенеси проверку статуса и проследи за Ильёй.</p>
    <select aria-label="Где проверять статус заказа" value={filter} onChange={e=>set(e.target.value)}>
      <option value="on">В ON</option><option value="where">В WHERE</option><option value="either">В WHERE или NULL</option>
    </select>
    <code>{"SELECT c.name, o.id, o.status\nFROM clients c LEFT JOIN orders o\n  ON c.id = o.client_id"+
      (on?" AND":"\nWHERE")+" o.status = 'paid'"+(either?" OR o.id IS NULL":"")+"\nORDER BY c.id, o.id;"}</code>
    <Table caption="Строки после соединения и отбора" columns={["name","id заказа","status"]} rows={rows}/>
    <output aria-live="polite">{on?"В ON мы ищем только оплаты. Для Ильи и Олега совпадений нет, поэтому LEFT JOIN создаёт для каждого строку с NULL.":
      either?"Олег вернулся. У Ильи есть совпадение по номеру клиента, поэтому строку с NULL соединение не создало. Заказ 9 не проходит ни одну часть WHERE.":
      "У Ильи после соединения остался новый заказ, у Олега статус NULL. WHERE сохраняет только строки, где сравнение дало истину. Оба исчезли."}</output>
  </section>
}

const labs:Record<string,()=>ReactElement>={
  "before:81:0":Host,"before:93:0":Frames,"before:94:0":Isolation,
  "explain:75:5":Access,"explain:91:2":Conversion,"explain:92:4":Cohort,
  "after:94:4":Sale,"after:102:3":Query,"after:103:5":Join
}
export function dataLab(stage:string,id:string,position:number){
  const Demo=labs[stage+":"+id+":"+position]
  return Demo?<Demo key={id}/>:null
}
