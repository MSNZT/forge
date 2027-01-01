import type {JSX,ReactNode} from "react"

type Props={kind:string}

function Arrow({id,x1,y1,x2,y2,curve=false,dashed=false}:{id:string;x1:number;y1:number;x2:number;y2:number;curve?:boolean;dashed?:boolean}){
  const mid=(x1+x2)/2
  const d=curve?`M ${x1} ${y1} C ${mid} ${y1}, ${mid} ${y2}, ${x2} ${y2}`:`M ${x1} ${y1} L ${x2} ${y2}`
  return <path d={d} className="fLine" markerEnd={`url(#${id})`} strokeDasharray={dashed?"5 4":undefined}/>
}

function Frame({id,label,title,children}:{id:string;label:string;title:string;children:ReactNode}){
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
    <figcaption>{title}</figcaption>
  </figure>
}

function Box({x,y,w,h,title,lines=[],tone="fb"}:{x:number;y:number;w:number;h:number;title:string;lines?:string[];tone?:string}){
  return <g>
    <rect x={x} y={y} width={w} height={h} rx="11" className={tone}/>
    <text x={x+12} y={y+21} className="fText">{title}</text>
    {lines.map((line,i)=><text key={i} x={x+12} y={y+40+i*15} className="fSmall">{line}</text>)}
  </g>
}

function Reliability(){
  const id="figRel"
  return <Frame id={id} label="Устойчивый сервис: повторы, ограничитель и дедлайн" title="Этапы устойчивого обработчика: лимит мест, повторы с паузой и общий дедлайн запроса.">
    <text x="28" y="32" className="fSmall">HTTP-запрос → httpapi.New → gate.Limiter → upstream.Fetch → сервис</text>
    <Box x={24} y={52} w={130} h={62} title="httpapi.New" lines={["/health · /work","timeout → 504"]}/>
    <Box x={190} y={52} w={128} h={62} title="gate.Limiter" lines={["TryAcquire","нет места → 503"]} tone="fAccent"/>
    <Box x={354} y={52} w={138} h={62} title="upstream.Fetch" lines={["502 · 503 · 504","повтор до attempts"]} tone="fGood"/>
    <Box x={528} y={52} w={160} h={62} title="внешний сервис" lines={["ответ или ошибка"]}/>
    <Arrow id={id} x1={154} y1={83} x2={188} y2={83}/>
    <Arrow id={id} x1={318} y1={83} x2={352} y2={83}/>
    <Arrow id={id} x1={492} y1={83} x2={526} y2={83}/>
    <text x="28" y="150" className="fSmall">Бюджет времени запроса: 500 мс</text>
    <rect x="28" y="164" width="662" height="34" rx="8" className="fb"/>
    <rect x="28" y="164" width="210" height="34" rx="8" className="fGood"/>
    <rect x="246" y="164" width="46" height="34" rx="6" className="fWarm"/>
    <rect x="300" y="164" width="200" height="34" rx="8" className="fGood"/>
    <rect x="514" y="164" width="176" height="34" rx="8" className="fAccent"/>
    <text x="60" y="186" className="fText">Попытка 1 · 200 мс</text>
    <text x="250" y="186" className="fSmall">пауза</text>
    <text x="324" y="186" className="fText">Попытка 2 · 180 мс</text>
    <text x="536" y="186" className="fText">резерв 50 мс</text>
    <text x="28" y="232" className="fSmall">policy.Backoff: base × 2^attempt, но не больше limit. Отменённый ctx прекращает ожидание и новые попытки.</text>
  </Frame>
}

function Analytics(){
  const id="figAna"
  return <Frame id={id} label="Отчётность магазина: недели, когорты, сегменты и накопление" title="Четыре разреза одного набора заказов и граница наблюдаемости когорты.">
    <Box x={22} y={44} w={132} h={72} title="clients" lines={["id · name"]} />
    <Box x={22} y={138} w={132} h={72} title="orders" lines={["client_id · amount","status · day"]} tone="fAccent"/>
    <Arrow id={id} x1={154} y1={84} x2={205} y2={60} curve/>
    <Arrow id={id} x1={154} y1={164} x2={205} y2={196} curve/>
    <Box x={220} y={38} w={150} h={64} title="weekly" lines={["date_trunc('week', day)","FILTER (status='paid')"]}/>
    <Box x={390} y={38} w={150} h={64} title="cohorts" lines={["first_buy → d + 1…3","наблюдаемость до 6 янв"]} tone="fAccent"/>
    <Box x={220} y={118} w={150} h={64} title="segments" lines={["vip / regular / small","CASE после GROUP BY"]}/>
    <Box x={390} y={118} w={150} h={64} title="running" lines={["sum(revenue) OVER","ORDER BY day"]} tone="fGood"/>
    <text x="578" y="48" className="fSmall">Когорта 1 января</text>
    <line x1="578" y1="78" x2="690" y2="78" className="fLine"/>
    {["D0","D1","D2","D3"].map((d,i)=><g key={d}>
      <circle cx={590+i*31} cy="78" r="5" className={i===0?"fDark":i===3?"fGood":"fAccent"}/>
      <text x={583+i*31} y="98" className="fMono">{d}</text>
    </g>)}
    <text x="558" y="128" className="fSmall">6 января —</text>
    <text x="558" y="143" className="fSmall">последний полный день</text>
    <text x="558" y="158" className="fSmall">выгрузки</text>
    <rect x="554" y="170" width="144" height="48" rx="9" className="fWarm"/>
    <text x="566" y="190" className="fText">D1 не наступил</text>
    <text x="566" y="207" className="fSmall">для старта 6 января</text>
    <text x="24" y="238" className="fSmall">Одна строка orders — один заказ; один client — одна единица наблюдения. Знаменатель удержания не включает неполные окна.</text>
  </Frame>
}

function Release(){
  const id="figRel2"
  return <Frame id={id} label="Конвейер выпуска и отката" title="Проверка кандидата, атомарное переключение current и возврат на прежнюю версию.">
    <text x="24" y="32" className="fSmall">Проверяем кандидата до переключения</text>
    {["v1","v2","v3","v4"].map((v,i)=>{
      const fail=v==="v2"||v==="v4"
      return <g key={v}>
        <rect x={28+i*142} y="50" width="120" height="82" rx="11" className={v==="v3"?"fGood":fail?"fWarm":"fb"}/>
        <text x={40+i*142} y="74" className="fText">releases/{v}</text>
        <text x={40+i*142} y="94" className="fMono">{v==="v2"?"catalog=missing":v==="v4"?"check fail":"catalog=ready"}</text>
        <text x={40+i*142} y="114" className="fSmall">{v==="v2"?"probe 503":v==="v4"?"тесты не прошли":v==="v3"?"check + probe OK":"пройдена"}</text>
      </g>
    })}
    <text x="24" y="166" className="fSmall">Порядок: check → probe → временный файл → mv -Tf current → probe active</text>
    <rect x="24" y="182" width="322" height="48" rx="10" className="fb"/>
    <text x="38" y="202" className="fText">current → releases/v1</text>
    <text x="38" y="219" className="fSmall">прежняя рабочая версия</text>
    <Arrow id={id} x1={348} y1={206} x2={398} y2={206}/>
    <rect x="400" y="182" width="294" height="48" rx="10" className="fGood"/>
    <text x="414" y="202" className="fText">current → releases/v3</text>
    <text x="414" y="219" className="fSmall">после check v3 и probe v3</text>
    <path d="M 540 180 C 500 140, 360 140, 294 180" className="fLine" markerEnd={`url(#${id})`} strokeDasharray="5 4"/>
    <text x="392" y="143" className="fSmall">ошибка после switch → вернуть сохранённую версию</text>
  </Frame>
}

function NginxProject(){
  const id="figProj"
  return <Frame id={id} label="Каталог за Nginx: маршруты, сервис и журнал" title="Один запрос проходит через Nginx, приложение и файл данных; журнал фиксирует request_id, status и URI.">
    <Box x={20} y={42} w={112} h={66} title="Клиент" lines={["GET /api/orders/17"]} />
    <Box x={174} y={34} w={190} h={104} title="Nginx :8080" lines={["/health → 200 ok","/assets/ → root .","/api/ → proxy :9000"]} tone="fAccent"/>
    <Arrow id={id} x1={132} y1={75} x2={172} y2={75}/>
    <Box x={420} y={34} w={150} h={66} title="Сервис :9000" lines={["/api/orders/<id>","путь и заголовки"]} tone="fGood"/>
    <Box x={592} y={34} w={106} h={66} title="Ответ JSON" lines={["path · host"]}/>
    <Arrow id={id} x1={364} y1={67} x2={418} y2={67}/>
    <Arrow id={id} x1={570} y1={67} x2={590} y2={67}/>
    <Box x={174} y={154} w={190} h={58} title="assets/" lines={["build.txt → release-17"]}/>
    <Arrow id={id} x1={310} y1={110} x2={250} y2={152} dashed/>
    <rect x="20" y="154" width="112" height="58" rx="9" className="fWarm"/>
    <text x="32" y="176" className="fText">access.log</text>
    <text x="32" y="194" className="fMono">id 200 uri</text>
    <text x="420" y="132" className="fSmall">заголовки: Host $host</text>
    <text x="420" y="148" className="fSmall">X-Request-ID $request_id</text>
    <text x="420" y="164" className="fSmall">X-Real-IP $remote_addr</text>
    <text x="24" y="238" className="fSmall">Проверка: nginx -t проверяет синтаксис, а запросы к каждому маршруту — фактическое поведение.</text>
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
  const id="figAlgoProj"
  return <Frame id={id} label="Проект планировщика смен" title="Входные работы проходят объединение окон, взвешенное расписание и сводку, затем CLI печатает JSON.">
    <Box x={20} y={42} w={150} h={72} title="jobs JSON" lines={["start · end · value","[0,3) · [3,5)"]} />
    <Box x={202} y={42} w={148} h={72} title="windows.Merge" lines={["сортировка копии","[0,5)"]} tone="fAccent"/>
    <Box x={382} y={42} w={160} h={72} title="schedule.Best" lines={["dp по End","p(i) двоичным поиском"]} tone="fGood"/>
    <Box x={574} y={42} w={126} h={72} title="CLI JSON" lines={["best · by_start"]} tone="fWarm"/>
    <Arrow id={id} x1={172} y1={78} x2={200} y2={78}/>
    <Arrow id={id} x1={352} y1={78} x2={380} y2={78}/>
    <Arrow id={id} x1={544} y1={78} x2={572} y2={78}/>
    <text x="24" y="148" className="fSmall">dp[i] = max(dp[i-1], value[i] + dp[p(i)])</text>
    <rect x="24" y="162" width="672" height="60" rx="10" className="fb"/>
    <text x="38" y="184" className="fText">Границы, которые проверяет проект</text>
    <text x="38" y="202" className="fSmall">start ≥ end отбрасывается · соприкасающиеся окна объединяются · пустой вход → [] и пустой объект</text>
    <text x="24" y="246" className="fSmall">Пакеты не зависят от CLI: windows, schedule, summary проверяются отдельно, CLI связывает их через JSON.</text>
  </Frame>
}

function SystemsProject(){
  const id="figSysProj"
  return <Frame id={id} label="Проект разборщика бинарного журнала" title="Кадр Kind + длина + payload разбирается с проверкой границ, затем сводка попадает в JSON.">
    <rect x="24" y="42" width="222" height="76" rx="11" className="fAccent"/>
    <text x="38" y="64" className="fText">Бинарный кадр</text>
    <text x="38" y="84" className="fMono">Kind | Len (2 байта) | Payload</text>
    <text x="38" y="103" className="fSmall">Kind=0 → ErrKind · Len&gt;1024 → ErrSize</text>
    <Box x={286} y={42} w={162} h={76} title="frame.Decode" lines={["Packet{Kind,Payload}","остаток потока"]} tone="fGood"/>
    <Box x={482} y={42} w={214} h={76} title="report.Summarize" lines={["map Kind → байты","пустой объект для пустого входа"]} tone="fWarm"/>
    <Arrow id={id} x1={248} y1={80} x2={284} y2={80}/>
    <Arrow id={id} x1={450} y1={80} x2={480} y2={80}/>
    <text x="24" y="154" className="fSmall">Проверка границ до нарезки data[3:3+n]:</text>
    <rect x="24" y="166" width="318" height="54" rx="10" className="fb"/>
    <text x="38" y="188" className="fMono">len(data) &lt; 3+n → ErrShort</text>
    <text x="38" y="206" className="fSmall">payload и rest копируются, не делят память с data</text>
    <rect x="372" y="166" width="324" height="54" rx="10" className="fGood"/>
    <text x="386" y="188" className="fText">CLI cmd/audit</text>
    <text x="386" y="206" className="fSmall">packets · bytes · by_kind → JSON; ошибка → stderr + ненулевой код</text>
    <text x="24" y="246" className="fSmall">pool.Collect заранее считает total и собирает части в один буфер; AppendInt не создаёт промежуточную строку.</text>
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
