import {useState} from "react"
import type {JSX,ReactNode} from "react"

type Props={kind:string}

function Arrow({id,x1,y1,x2,y2,curve=false,dashed=false}:{id:string;x1:number;y1:number;x2:number;y2:number;curve?:boolean;dashed?:boolean}){
  const mid=(x1+x2)/2
  const d=curve?`M ${x1} ${y1} C ${mid} ${y1}, ${mid} ${y2}, ${x2} ${y2}`:`M ${x1} ${y1} L ${x2} ${y2}`
  return <path d={d} className="fLine" markerEnd={`url(#${id})`} strokeDasharray={dashed?"5 4":undefined}/>
}

function Frame({id,label,title,children,control}:{id:string;label:string;title:string;children:ReactNode;control?:ReactNode}){
  return <figure className="lessonFigure">
    <svg viewBox="0 0 720 260" role="img" aria-label={label}>
      <title>{label}</title>
      <defs>
        <marker id={id} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 0 L 10 5 L 0 10 z" fill="#7b8fa5"/>
        </marker>
      </defs>
      <rect x="1" y="1" width="718" height="258" rx="18" className="fBg"/>
      {children}
    </svg>
    {control}
    <figcaption aria-live={control?"polite":undefined}>{title}</figcaption>
  </figure>
}

function Box({x,y,w,h,title,lines=[],tone="fb"}:{x:number;y:number;w:number;h:number;title:string;lines?:string[];tone?:string}){
  return <g>
    <rect x={x} y={y} width={w} height={h} rx="11" className={tone}/>
    <text x={x+12} y={y+21} className="fText">{title}</text>
    {lines.map((line,i)=><text key={i} x={x+12} y={y+40+i*15} className="fSmall">{line}</text>)}
  </g>
}

function Adjust({label,value,min,max,step=1,change}:{
  label:string;value:number;min:number;max:number;step?:number;change:(n:number)=>void
}){
  return <label className="projectAdjust">{label}
    <input type="range" min={min} max={max} step={step} value={value}
      onChange={event=>change(event.currentTarget.valueAsNumber)}/>
    <strong>{value}</strong>
  </label>
}

function Reliability(){
  const [budget,setBudget]=useState(500)
  const result=budget===200?"Даже если первый ответ уже получен, времени на повтор не осталось.":budget<200?"Дедлайн наступает до обработки первого ответа.":
    budget<=270?"После ответа 503 срок истекает во время паузы. Второго запроса нет.":
    budget===450?"Ответ и дедлайн приходятся на одну границу. Результат зависит от того, какое событие обработано первым.":budget<450?"Второй запрос начался, но для получения ответа не хватило времени.":
    "Вторая попытка завершается успешно. До дедлайна остаётся "+(budget-450)+" мс."
  const x=60+budget
  return <Frame id="figRel" label="Две попытки GET и общий дедлайн" title={result}
    control={<Adjust label="Дедлайн, мс" min={125} max={600} step={25} value={budget} change={setBudget}/>}>
    <text x="60" y="46" className="projectLabel">Две попытки GET · пауза 70 мс</text>
    {[[0,200,"503 · 200 мс"],[200,70,"70"],[270,180,"200 · 180 мс"]].map(([start,width,title],i)=>
      <g key={i}>
        <rect x={60+Number(start)} y="90" width={Number(width)-2} height="60" rx="8" className={["fWarm","fb","fAccent"][i]}/>
        <text x={60+Number(start)+Number(width)/2} y="126" textAnchor="middle" className="projectValue">{title}</text>
      </g>)}
    <rect x={x} y="89" width={660-x} height="62" fill="#f8fbfd" opacity=".8"/>
    <path d={"M"+x+" 68v102"} stroke="#ac4252" strokeWidth="3" />
    {[0,200,270,450,600].map(n=><text key={n} x={60+n} y="196" textAnchor="middle" className="projectValue">{n}</text>)}
    <text x="60" y="235" className="projectValue">Красная линия — момент отмены. Правее — план без отмены.</text>
  </Frame>
}

const orders=[
  {id:1,day:1,client:1,status:"paid",amount:100},
  {id:2,day:2,client:2,status:"new",amount:200},
  {id:3,day:3,client:1,status:"paid",amount:300},
  {id:4,day:3,client:3,status:"paid",amount:200},
  {id:5,day:3,client:3,status:"cancelled",amount:200},
  {id:6,day:3,client:1,status:"paid",amount:100}
]
export function RevenueExample(){
  const paid=orders.filter(row=>row.status==="paid")
  return <div className="revenueExample">
    <table><caption>До группировки · заказы за 1–3 января</caption>
      <thead><tr><th>id</th><th>День</th><th>Клиент</th><th>Статус</th><th>Коп.</th></tr></thead>
      <tbody>{orders.map(o=><tr key={o.id} data-paid={o.status==="paid"}>
        <td>{o.id}</td><td>{o.day} янв.</td><td>{o.client}</td><td>{o.status}</td><td>{o.amount}</td>
      </tr>)}</tbody>
    </table>
    <table><caption>После группировки · учитываем только оплаты</caption>
      <thead><tr><th>Понедельник</th><th>Оплат</th><th>Коп.</th><th>Покупателей</th></tr></thead>
      <tbody><tr data-paid="true"><td>29.12.2025</td><td>{paid.length}</td>
        <td>{paid.reduce((total,row)=>total+row.amount,0)}</td><td>{new Set(paid.map(row=>row.client)).size}</td>
      </tr></tbody>
    </table>
  </div>
}

function Analytics(){
  const [day,setDay]=useState(3)
  const complete=day+3<=6
  const days=[day+1,day+2,day+3]
  const result=complete?"Все три дня известны. Клиент входит в знаменатель, даже если больше не платил.":
    "Доступно дней из трёх — "+days.filter(n=>n<=6).length+". Исключаем клиента из расчёта, даже если видна повторная оплата."
  return <Frame id="figAna" label="От первой оплаты до конца наблюдений 6 января" title={result}
    control={<Adjust label="Первая оплата, январь" value={day} min={1} max={6} change={setDay}/>}>
    <text x="32" y="40" className="projectLabel">Окно возврата · три дня после оплаты</text>
    {Array.from({length:9},(_,i)=>i+1).map(n=><g key={n} transform={"translate("+(32+73*n-73)+",0)"}>
      <rect x="0" y="66" width="65" height="88" rx="10" className={n===day?"fAccent":days.includes(n)?n>6?"fWarm":"fGood":"fb"}/>
      <text x="32" y="99" textAnchor="middle" className="projectLabel">{n}</text>
      <text x="32" y="132" textAnchor="middle" className="projectValue">{n===day?"D0":days.includes(n)?"+"+(n-day):"·"}</text>
    </g>)}
    <path d="M466 52v125" stroke="#ad5061" strokeWidth="3" strokeDasharray="5 4"/>
    <text x="32" y="208" className="projectValue">Выгрузка по 6 января включительно</text>
    <text x="484" y="208" className="projectValue">Данных ещё нет</text>
  </Frame>
}

function Choices({title,options,index,onSelect}:{
  title:string;options:string[];index:number;onSelect:(i:number)=>void
}){
  return <div role="group" aria-label={title} className="projectChoices">
    {options.map((name,i)=><button type="button" key={name} aria-pressed={i===index}
      onClick={()=>onSelect(i)}>{name}</button>)}
  </div>
}

function Release(){
  const [index,select]=useState(2)
  const scenarios=[
    {name:"v4",steps:["Отказ","—","—","—"],why:"Тесты v4 не прошли. Проверку каталога не запускаем."},
    {name:"v2",steps:["Успех","503","—","—"],why:"Тесты v2 прошли, но каталог недоступен. Переключения нет."},
    {name:"v3",steps:["Успех","200","v1 → v3","200"],why:"Кандидат v3 прошёл обе проверки. Активный каталог тоже отвечает."},
    {name:"v3",steps:["Успех","200","v1 → v3","503"],why:"После переключения произошёл сбой. Возвращаем v1, проверяем каталог и завершаем выпуск с ошибкой."}
  ]
  const scenario=scenarios[index]
  return <Frame id="figRel2" label="Решение о выпуске при исходной версии v1" title={scenario.why}
    control={<Choices title="Сценарий выпуска" options={["v4","v2","v3","v3 со сбоем"]} index={index} onSelect={select}/>}>
    <text x="30" y="42" className="projectLabel">Активна v1 · кандидат {scenario.name}</text>
    {scenario.steps.map((value,i)=><g key={i} transform={"translate("+(30+168*i)+",0)"}>
      <rect y="64" width="154" height="92" rx="10" className={value==="—"?"fb":value==="503"||value==="Отказ"?"fWarm":"fAccent"}/>
      <text x="77" y="98" textAnchor="middle" className="projectValue">{["check","probe "+scenario.name,"switch","probe"][i]}</text>
      <text x="77" y="132" textAnchor="middle" className="projectLabel">{value}</text>
    </g>)}
    <text x="30" y="212" className="projectLabel">{index===3?"Откат v3 → v1 · probe 200":index===2?"Активна v3":"Остаётся v1"}</text>
    <text x="685" y="212" textAnchor="end" className="projectValue">{index===2?"Код выхода 0":"Ненулевой код выхода"}</text>
  </Frame>
}

function NginxProject(){
  const [index,select]=useState(0)
  const parts=["","/","/v2/"]
  const path=(index===0?"/api/":parts[index])+"orders/17?full=1"
  const title=index===0?"После порта нет URI. Сервис получает исходный путь и параметры.":
    "Замена префикса /api/ на "+parts[index]+" сохраняет параметр full=1."
  return <Frame id="figProj" label="Путь запроса в префиксном location /api/" title={title}
    control={<Choices title="URI в proxy_pass" options={["Без URI","/","/v2/"]} index={index} onSelect={select}/>}>
    <text x="32" y="43" className="projectLabel">GET /api/orders/17?full=1</text>
    <rect x="30" y="65" width="660" height="91" rx="10" className="fAccent"/>
    <text x="53" y="100" className="projectValue">location /api/</text>
    <text x="53" y="133" className="projectCode">proxy_pass http://127.0.0.1:9000{parts[index]};</text>
    <text x="32" y="214" className="projectLabel">Сервис получает</text>
    <text x="260" y="214" className="projectCode">{path}</text>
  </Frame>
}

function NginxShift(){
  const [index,select]=useState(0)
  const [port,path,status,reason]=[
    ["9001","—","502","На 9001 никто не слушает. В proxy.log ищи connection refused. До приложения запрос не дошёл."],
    ["9000","/orders/7","200","Сервер вернул 200, но префикс /api/ исчез. Слеш после порта заменяет совпавшую часть URI."],
    ["9000","/api/orders/7","200","Приложение получило исходный путь. Сравни поле path с прямым запросом на 9000."],
  ][index]
  return <Frame id="figNg" label="Путь запроса от клиента до приложения" title={reason}
    control={<Choices title="Адрес в proxy_pass" options={[":9001",":9000/",":9000"]} index={index} onSelect={select}/>}>
    <text x="32" y="46" className="projectLabel">GET /api/orders/7</text>
    <Box x={30} y={80} w={180} h={80} title="Nginx · 8080" lines={["location /api/","proxy_pass"]}/>
    <Arrow id="figNg" x1={210} x2={267} y1={120} y2={120}/>
    <Box x={270} y={80} w={180} h={80} title={"127.0.0.1:"+port} lines={[index?"Соединение есть":"Отказ в соединении"]} tone={index?"fAccent":"fWarm"}/>
    {index>0 && <Arrow id="figNg" x1={450} x2={507} y1={120} y2={120}/>}
    <Box x={510} y={80} w={180} h={80} title="Поле path" lines={[path]} tone={index===2?"fGood":"fWarm"}/>
    <text x="32" y="214" className="projectLabel">Ответ клиенту · HTTP {status}</text>
  </Frame>
}

function PgShift(){
  const [index,select]=useState(0)
  const waiting=index===1
  const reason=[
    "Владелец держит две строки. Пока никто не пытается их обновить, список ожиданий пуст.",
    "Обе сессии ждут 731. Фильтр по имени checkout оставляет пару (812, 731). Первый PID принадлежит ожидающей сессии.",
    "ROLLBACK освободил строки. Текущий снимок уже не покажет, кто ждал. Для расследования сохрани пары PID во время инцидента.",
  ][index]
  return <Frame id="figPg" label="Какие сессии ждут освобождения строк stock" title={reason}
    control={<Choices title="Состояние транзакций" options={["FOR UPDATE","Два UPDATE","ROLLBACK"]} index={index} onSelect={select}/>}>
    <Box x={28} y={22} w={218} h={74} title="checkout · 812" lines={["stock.id = 1",waiting?"Ждёт":"Нет ожидания"]} tone={waiting?"fWarm":"fb"}/>
    <Box x={28} y={118} w={218} h={74} title="inventory · 815" lines={["stock.id = 2",waiting?"Ждёт":"Нет ожидания"]} tone={waiting?"fWarm":"fb"}/>
    {waiting && [59,155].map(y=><Arrow key={y} id="figPg" x1={246} x2={458} y1={y} y2={107}/>)}
    <Box x={460} y={70} w={232} h={74} title="holder · 731" lines={[index===2?"Строки освобождены":"Удерживает строки 1 и 2"]} tone="fAccent"/>
    <text x="28" y="232" className="projectCode">pg_blocking_pids(812) → {waiting?"{731}":"{}"}</text>
  </Frame>
}

function GitShift(){
  const [index,select]=useState(0)
  const reason=[
    "Вершина текущей ветки указывает на c3. Индекс и рабочая копия содержат цену 150.",
    "После reset ветка указывает на c2. Предыдущее положение HEAD пока можно найти в reflog.",
    "Ветка release-fix закрепляет c3. Рабочая копия по-прежнему содержит цену 100, поскольку текущая ветка не изменилась.",
  ][index]
  return <Frame id="figGit" label="Ссылки на коммиты при восстановлении из reflog" title={reason}
    control={<Choices title="Этап восстановления" options={["До reset","После reset","Создать ветку"]} index={index} onSelect={select}/>}>
    {[["c1","initial"],["c2","price=100"],["c3","price=150"]].map(([title,value],i)=>
      <Box key={title} x={32+240*i} y={86} w={176} h={70} title={title} lines={[value]} tone={i===2&&index===1?"fWarm":"fb"}/>)}
    {[270,510].map(x=><Arrow key={x} id="figGit" x1={x} x2={x-58} y1={120} y2={120}/>)}
    <text x={index?360:600} y="36" textAnchor="middle" className="projectLabel">Текущая ветка</text>
    <Arrow id="figGit" x1={index?360:600} x2={index?360:600} y1={45} y2={83}/>
    {index>0 && <><Arrow id="figGit" x1={600} x2={600} y1={203} y2={159} dashed={index===1}/>
      <text x="600" y="229" textAnchor="middle" className="projectCode">{index===1?"HEAD@{1}":"release-fix"}</text></>}
    <text x="32" y="228" className="projectCode">price.txt · price={index?100:150}</text>
  </Frame>
}

function KubeShift(){
  const [index,select]=useState(0)
  const reason=[
    "Нет совпадения по меткам. Исправь selector сервиса и дождись появления адреса в EndpointSlice.",
    "Адрес есть, но ready=false. Проба проверяет порт 8081, хотя процесс слушает 8080. Проверь события Pod.",
    "Адрес готов, но targetPort ведёт на закрытый порт. Сверь порт в EndpointSlice с командой запуска httpd.",
    "Метки совпали, проба успешна, порт назначения совпадает с портом процесса. Для проверки самого HTTP-ответа нужен отдельный запрос.",
  ][index]
  return <Frame id="figKube" label="Выбор Pod и порта для Service web" title={reason}
    control={<Choices title="Причина недоступности" options={["Selector","Проба","Порт","Исправлено"]} index={index} onSelect={select}/>}>
    <text x="28" y="46" className="projectLabel">Service web · TCP 80</text>
    <Box x={28} y={80} w={186} h={80} title="Service" lines={[index?"app=web":"app=wrong",index===2?"targetPort 8081":"targetPort 8080"]} tone={index%2?"fb":"fWarm"}/>
    <Box x={267} y={80} w={186} h={80} title="EndpointSlice" lines={index?[index===1?"ready=false":"ready=true",index===2?"TCP 8081":"TCP 8080"]:["Нет адресов"]} tone={index<2?"fWarm":"fAccent"}/>
    <Box x={506} y={80} w={186} h={80} title="Pod · app=web" lines={["httpd на 8080",index===1?"Проба на 8081":"Проба на 8080"]} tone={index===1?"fWarm":"fGood"}/>
    {index>0 && [214,453].map(x=><Arrow key={x} id="figKube" x1={x} x2={x+50} y1={120} y2={120} dashed={index!==3}/>)}
    <text x="28" y="220" className="projectLabel">{["Нет адресата","Pod не готов","Соединение отклонено","Порт доступен"][index]}</text>
  </Frame>
}

function AlgorithmProject(){
  const [value,setValue]=useState(11)
  const best=Math.max(value,13)
  const result=value===13?"Оба варианта дают 13. Для Best это один и тот же ответ.":
    value>13?"Одна работа B выгоднее пары A и C на "+(value-13)+".":"Две совместимые работы A и C дают 13. Это на "+(13-value)+" больше, чем B."
  return <Frame id="figAlgoProj" label="Выбор между одной длинной работой и двумя короткими" title={result}
    control={<Adjust label="Ценность работы B" value={value} min={4} max={20} change={setValue}/>}>
    {[0,1,2,3,4,5].map(n=><g key={n}>
      <text x={60+n*120} y="35" textAnchor="middle" className="projectValue">{n}</text>
      <path d={"M"+(60+n*120)+" 46v136"} stroke="#d7dced" strokeDasharray="4 3"/>
    </g>)}
    <rect x="60" y="56" width="238" height="48" rx="8" className={value<=13?"fAccent":"fb"}/>
    <rect x="302" y="56" width="358" height="48" rx="8" className={value<=13?"fAccent":"fb"}/>
    <rect x="60" y="122" width="600" height="48" rx="8" className={value>=13?"fAccent":"fb"}/>
    <text x="180" y="87" textAnchor="middle" className="projectLabel">A · 6</text>
    <text x="480" y="87" textAnchor="middle" className="projectLabel">C · 7</text>
    <text x="360" y="153" textAnchor="middle" className="projectLabel">B · {value}</text>
    <text x="360" y="222" textAnchor="middle" className="projectLabel">Best = max({value}, 6 + 7) = {best}</text>
  </Frame>
}

function SystemsProject(){
  const [length,setLength]=useState(2)
  const bytes=[1,0,length,65,66,9]
  const end=3+length
  const result=end>bytes.length?"ErrShort. Заголовок обещает "+length+" байт, доступно только 3. Срез data[3:"+end+"] вышел бы за границу массива.":
    "Первый кадр занимает "+end+" байт. Тело ["+bytes.slice(3,end).join(", ")+"] и остаток ["+bytes.slice(end).join(", ")+"] копируются отдельно."
  return <Frame id="figSysProj" label="Границы первого кадра в буфере из шести байтов" title={result}
    control={<Adjust label="Длина тела, байт" value={length} min={0} max={5} change={setLength}/>}>
    {bytes.map((b,i)=><g key={i} transform={"translate("+(30+i*110)+",0)"}>
      <text x="52" y="44" textAnchor="middle" className="projectValue">data[{i}]</text>
      <rect x="2" y="62" width="100" height="74" rx="10" className={i<3?"fAccent":i<end?"fWarm":"fb"}/>
      <text x="52" y="106" textAnchor="middle" className="projectLabel">{b}</text>
      <text x="52" y="165" textAnchor="middle" className="projectValue">{i===0?"Kind":i<3?"длина":i<end?"тело":"остаток"}</text>
    </g>)}
    <text x="360" y="222" textAnchor="middle" className="projectLabel">3 + {length} = {end} {end>6?">":"≤"} len(data) = 6</text>
  </Frame>
}

const figures:Record<string,()=>JSX.Element>={
  reliability:Reliability,
  analytics:Analytics,
  release:Release,
  nginxProject:NginxProject,
  nginxShift:NginxShift,
  pgShift:PgShift,
  gitShift:GitShift,
  kubeShift:KubeShift,
  algorithmProject:AlgorithmProject,
  systemsProject:SystemsProject,
}

export function LessonFigure({kind}:Props){
  const Figure=figures[kind]
  return Figure?<Figure/>:null
}
