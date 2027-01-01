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
  const id="figNg"
  return <Frame id={id} label="Смена Nginx:diagnostics" title="Диагностика прокси: разделяй 502, 404 и неверные данные до правки конфигурации.">
    <Box x={22} y={38} w={154} h={66} title="502 Bad Gateway" lines={["upstream не ответил","порт или процесс"]} tone="fWarm"/>
    <Box x={196} y={38} w={154} h={66} title="404 Not Found" lines={["location или путь","сравни с :9000"]} tone="fAccent"/>
    <Box x={370} y={38} w={154} h={66} title="200, но старые данные" lines={["Host или кеш","сверь тело"]} tone="fb"/>
    <Box x={544} y={38} w={150} h={66} title="нет X-Request-ID" lines={["proxy_set_header","add_header always"]} tone="fGood"/>
    <text x="24" y="138" className="fSmall">Один и тот же URI до и после прокси</text>
    <rect x="24" y="150" width="150" height="42" rx="9" className="fGood"/>
    <text x="36" y="176" className="fMono">/api/orders/7</text>
    <Arrow id={id} x1={178} y1={171} x2={246} y2={171}/>
    <text x="188" y="160" className="fSmall">location /api/</text>
    <rect x="250" y="150" width="150" height="42" rx="9" className="fWarm"/>
    <text x="262" y="176" className="fMono">/orders/7</text>
    <text x="414" y="168" className="fSmall">если в proxy_pass есть / —</text>
    <text x="414" y="184" className="fSmall">префикс заменяется</text>
    <text x="24" y="230" className="fSmall">Проверка до перезагрузки: nginx -t -p "$PWD/" -c nginx.conf; после — curl к реальному адресу.</text>
  </Frame>
}

function PgShift(){
  const id="figPg"
  return <Frame id={id} label="Смена PostgreSQL: блокировка, outbox и частичный индекс" title="Ожидающая сессия ждёт блокирующую; восстановление событий идемпотентно; индекс совпадает с условием запроса.">
    <Box x={20} y={44} w={160} h={68} title="holder (stock)" lines={["BEGIN; SELECT … FOR UPDATE","удерживает строку 1"]} tone="fWarm"/>
    <Box x={228} y={44} w={160} h={68} title="checkout (ожидает)" lines={["UPDATE stock …","pg_blocking_pids → holder"]} tone="fAccent"/>
    <Arrow id={id} x1={182} y1={78} x2={226} y2={78}/>
    <text x="24" y="140" className="fSmall">Сначала найди пару PID, не завершая жертву вслепую</text>
    <Box x={414} y={38} w={280} h={80} title="repair.sql · идемпотентно" lines={["INSERT INTO events(order_id)","SELECT … WHERE NOT EXISTS (…)","повторный запуск не создаёт дублей"]} tone="fGood"/>
    <rect x="414" y="142" width="280" height="64" rx="10" className="fb"/>
    <text x="428" y="164" className="fText">orders_paid_day_idx</text>
    <text x="428" y="181" className="fSmall">ON orders(day) WHERE status='paid'</text>
    <text x="428" y="197" className="fSmall">частичный индекс для отчёта</text>
    <text x="24" y="190" className="fSmall">Проверка создаёт блокировку заново,</text>
    <text x="24" y="206" className="fSmall">поэтому искать конфликт нужно во время запроса.</text>
    <text x="24" y="238" className="fSmall">В рабочей базе большой индекс строят через CREATE INDEX CONCURRENTLY и отдельно проверяют план.</text>
  </Frame>
}

function GitShift(){
  const id="figGit"
  return <Frame id={id} label="Смена Git и выпуска: reflog, symlink и контрольная сумма" title="Потерянный коммит остаётся в reflog; активный релиз — это проверенная цель ссылки current.">
    <line x1="30" y1="82" x2="330" y2="82" className="fLine"/>
    {["c1","c2","c3"].map((c,i)=><g key={c}>
      <circle cx={60+i*110} cy="82" r="12" className={c==="c3"?"fWarm":"fGood"}/>
      <text x={53+i*110} y="87" className="fMono">{c}</text>
      <text x={40+i*110} y="116" className="fSmall">{c==="c1"?"initial":c==="c2"?"price 100":"price 150"}</text>
    </g>)}
    <path d="M 280 82 C 250 145, 150 145, 110 100" className="fLine" markerEnd={`url(#${id})`} strokeDasharray="5 4"/>
    <text x="202" y="150" className="fSmall">reset --hard HEAD~1</text>
    <rect x="390" y="38" width="300" height="66" rx="10" className="fAccent"/>
    <text x="404" y="61" className="fText">git branch release-fix HEAD@{1}</text>
    <text x="404" y="80" className="fSmall">возвращает ссылку на потерянный коммит</text>
    <text x="404" y="94" className="fSmall">рабочее дерево не меняется</text>
    <rect x="390" y="126" width="142" height="58" rx="10" className="fb"/>
    <text x="402" y="148" className="fText">current → r1</text>
    <text x="402" y="166" className="fSmall">проверенная цель symlink</text>
    <rect x="548" y="126" width="142" height="58" rx="10" className="fGood"/>
    <text x="560" y="148" className="fText">sha256sum -c</text>
    <text x="560" y="166" className="fSmall">оба артефакта OK</text>
    <text x="24" y="206" className="fSmall">Скрипт выпуска: set -eu, check и probe кандидата, switch, затем probe активной версии.</text>
    <text x="24" y="224" className="fSmall">При ошибке на любом шаге прежняя версия остаётся рабочей.</text>
  </Frame>
}

function KubeShift(){
  const id="figKube"
  return <Frame id={id} label="Смена Kubernetes: Service, selector, проба и порт" title="Цепочка Service → selector → EndpointSlice → Pod → readinessProbe и targetPort.">
    <Box x={24} y={44} w={120} h={62} title="Service web" lines={["port: 80","selector app=web"]} tone="fAccent"/>
    <Box x={192} y={44} w={150} h={62} title="EndpointSlice" lines={["только Ready Pod","пусто при NotReady"]}/>
    <Box x={392} y={44} w={144} h={62} title="Pod api/web" lines={["labels app=web","httpd :8080"]} tone="fGood"/>
    <Box x={586} y={44} w={110} h={62} title="readiness" lines={["tcp :8080"]} tone="fWarm"/>
    <Arrow id={id} x1={144} y1={75} x2={190} y2={75}/>
    <Arrow id={id} x1={342} y1={75} x2={390} y2={75}/>
    <Arrow id={id} x1={536} y1={75} x2={584} y2={75}/>
    <text x="24" y="136" className="fSmall">Если selector неверный — нет адресов; если проба смотрит на 8081 — Pod не Ready.</text>
    <rect x="24" y="152" width="300" height="58" rx="10" className="fWarm"/>
    <text x="38" y="174" className="fText">targetPort 8081 ≠ port Pod 8080</text>
    <text x="38" y="192" className="fSmall">исправляй поле Service, сохраняя UID</text>
    <rect x="358" y="152" width="336" height="58" rx="10" className="fb"/>
    <text x="372" y="174" className="fText">kubectl rollout undo deployment/api</text>
    <text x="372" y="192" className="fSmall">после отката проверь command и readyReplicas</text>
    <text x="24" y="238" className="fSmall">Одноузловой kind проверяет объекты API и готовность, но не перенос нагрузки при отказе узла.</text>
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
