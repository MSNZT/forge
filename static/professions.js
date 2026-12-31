"use strict";

// Blocks reference canonical lessons. A task has the same ID across both paths.
const professions = [
  {
    key:"backend", name:"Go-бэкенд", result:"Собери API бронирования и проверь, что два клиента не купят последнее место.",
    blocks:[
      ["Язык Go","Посчитай стоимость заказа, обработай скидку и сгруппируй позиции.",[76,77,78,79]],
      ["Рабочая среда","Найди данные в журнале, проверь права и автоматизируй обработку.",[1,2,3,4,5,6,7,115,8,116]],
      ["Командная разработка","Разреши конфликт, восстанови ветку и найди причину регрессии.",[9,80,146,112,113,114]],
      ["Проект на Go","Собери программу из нескольких пакетов и поймай ошибку в расчёте скидки.",[88]],
      ["Данные и ошибки Go","Разбери поток ввода, не потеряв данные и причину ошибки.",[34,83,84,35]],
      ["Как Go хранит данные","Проследи путь байтов из потока в память и выясни, кто может менять их после чтения.",[121,122,123,124,129]],
      ["Первые запросы и кеш","Собери выборку на SQL, найди клиентов без покупок и прочитай ключи Redis.",[102,103,11,98]],
      ["Проектирование БД","Нормализуй данные проката, затем спроектируй свою схему для счетов типографии.",[106,89,105,107,108,109,110,90,111]],
      ["Конкурентность","Ограничь число обработчиков, останови их и найди узкое место.",[36,37]],
      ["Планировщик и диагностика Go","Проследи за горутинами и временем жизни объектов. Измерь стоимость обработки запроса.",[125,126,127,128,69]],
      ["HTTP от клиента до обработчика","Найди нужный хост, реализуй API и проверь обработчик за Nginx.",[10,81,117,38,73,32,118]],
      ["Хранение заказов","Свяжи Go с PostgreSQL, разбери блокировки и обновление кеша.",[21,22,39,52,40]],
      ["Как PostgreSQL выполняет запрос","Собери индекс для ленты отправлений и прочитай фактический план.",[134,135]],
      ["Конкурентные операции в PostgreSQL","Сравни снимки, найди блокирующую сессию и восстанови транзакцию после ошибки.",[94,136,137,138]],
      ["Надёжность сервиса","Ограничь повторы и параллельную нагрузку. Заверши принятые запросы перед выпуском.",[85,86,87]],
      ["Алгоритмы для сервиса","Выбери структуру для поиска, очереди и кеша. Обоснуй стоимость.",[42,43,44,45,46,47]],
      ["Деревья, графы и динамика","Отличи кратчайший путь по числу переходов от самого дешёвого. Разбери, когда жадный выбор подводит.",[48,49,50,51]],
      ["Алгоритмы в работе","Измерь длительность перегрузки, учти возвраты, найди склад и выбери брони.",[130,131,132,133]],
      ["Контракты и доступ","Свяжи сервисы по gRPC и проверь права клиента.",[41,70,56,75]],
      ["Обмен событиями","Пройди путь от записи в БД до доставки события и повторной обработки.",[53,54,64,55,65,66]],
      ["Упаковка и выпуск","Собери образ и запусти несколько сервисов с общей конфигурацией.",[12,13,14,119,120,82,15]],
      ["Наблюдаемость","От запроса с высокой задержкой доберись до конкретного участка кода.",[57,67,71,58,68]],
      ["Восстановление витрины","Сравни HTTP-ответ с данными, верни потерянный товар и сохрани заказы.",[99,101,100]],
      ["Журнал и восстановление PostgreSQL","Верни заказ из физической копии и журнала без замены рабочего кластера.",[139,140]],
      ["Склад и доставка","Передай заказ по TCP, проверь бизнес-правило и обработай повторный ответ банка.",[93,95,96,97]],
      ["Проект · бронирование","Прими заказ один раз даже при повторах и конкурирующих запросах.",[60]],
      ["Checkout · сервис под нагрузкой","Проследи путь заказа до Redis, собери графики и найди причину отказа по журналу и трассе.",[141,142,143,144,145]]
    ]
  },
  {
    key:"platform", name:"DevOps для разработчика", result:"Пройди путь от терминала до выпуска в локальный Kubernetes и восстановления сервиса.",
    blocks:[
      ["Зачем команде DevOps","Узнай, почему после выпуска пропал каталог, и верни магазин в рабочее состояние.",[104]],
      ["Среда Linux","Найди файлы сервиса и восстанови доступ с минимальными правами.",[1,2,3]],
      ["Журналы и резервные копии","Извлеки данные из логов и проверь восстановление.",[4,5,6]],
      ["Процессы и Bash","Разберись с зависшим процессом и обработай сбой команды.",[7,115,8,116,17]],
      ["Изменения в Git","Собери коммит, разреши конфликт и отмени ошибочную правку.",[9,80,146,112,113,114]],
      ["Сеть и прокси","Отличи недоступный порт от ошибки маршрута в Nginx.",[10,81,117,32,118]],
      ["Образы и данные","Подготовь образ и сохрани состояние при замене контейнера.",[12,13,14,119,120]],
      ["YAML и Compose","Проверь итоговую конфигурацию и разверни группу сервисов.",[82,15,18,63]],
      ["Выпуск и откат","Останови конвейер при ошибке и переключи версию без потери данных.",[31,62]],
      ["Kubernetes","Проверь манифесты и восстанови выпуск в локальном кластере kind.",[59,72]],
      ["Метрики и трассировка","Найди причину замедления по метрикам и трассе запроса.",[57,67,71]],
      ["Данные магазина","От первой выборки и кеша до восстановления заказа из архива.",[102,103,98,99,101]],
      ["Аварийное восстановление PostgreSQL","Подготовь физическую копию и примени WAL до выбранной точки.",[139,140]],
      ["Практикум · дежурство","Локализуй поломку, восстанови ответ API и проверь результат.",[16,61,100]],
      ["Checkout · наблюдаемость","От клиента k6 до локального уведомления. Проверь доступность через Nginx и восстановление по графикам.",[141,142,143,144,145]]
    ]
  }
];
const blockModules = block => block[2].map(n=>moduleBy(String(n).padStart(2,"0")));
// Keep earned exam credits when an existing block gains more lessons.
const blockKey = (role,block) => role.key + "-" +
  (block[2].includes(89) ? 89 : block[2].includes(21) ? 11 : block[2][0]) +
  (block[2].includes(83) ? "-methods" : "");
const examPassed = (role,block) => draftStore.getItem("exam:"+blockKey(role,block)) === "passed";
const roleBy = key => professions.find(p=>p.key===key);
let career = null;

function careerBlock(m) {
  return career?.blocks.find(b=>b[2].includes(Number(m.id)));
}

function returnToOutline() {
  const block=careerBlock(moduleNow);
  if(block) showRole(career,career.blocks.indexOf(block));
  else catalog(scope);
}
function roleNavigation() {
  $("#topics").classList.remove("current");
  $("#professions").classList.add("current");
}
function showProfessions() {
  career=null;
  openPage("professions");
  routing.record("/careers","Профессии");
  roleNavigation();
  campus.append(heading("Профессии","Чему хочешь научиться?","Выбери маршрут или открой отдельную тему в направлениях. Решённые задания сохраняются в обоих маршрутах."));
  const cards = E("div","","roleCards");
  for (const role of professions) {
    const n=role.blocks.filter(b=>examPassed(role,b)).length;
    const card=routing.link("",routing.rolePath(role),"roleCard");
    card.append(E("small", role.blocks.length+" блоков"),E("h2",role.name),
      E("p",role.result),E("b",n ? "Сдано блоков · "+n+" →" : "Смотреть программу →"));
    cards.append(card);
  }
  campus.append(cards);
}

function showRole(role, index) {
  openPage("program");
  routing.record(routing.rolePath(role,index),role.name);
  roleNavigation();
  career=role;
  const passed=role.blocks.filter(b=>examPassed(role,b)).length;
  const first=role.blocks.findIndex(b=>!examPassed(role,b));
  const active=index ?? (first<0 ? 0 : first);
  campus.append(B("← Все профессии",showProfessions,"back"),
    heading("Экзамены · "+passed+" / "+role.blocks.length,role.name,role.result));
  const info=E("section","","guide");
  const go=role.key==="backend";
  const nextLesson=role.blocks.flatMap(blockModules).find(m=>!m.items.every(done));
  info.append(E("h2",go?"Что происходит после нажатия «Купить»":"Как доставить изменение до покупателя"),
    E("p",go?"Бэкенд принимает запрос, проверяет условия покупки и сохраняет заказ. Если последнее место выбрали двое, именно сервер с базой должны решить, кому оно достанется. К этому примеру вернёмся в итоговом проекте.":"DevOps — подход к совместной работе разработки и эксплуатации. Команда договаривается, как проверить изменение, выпустить его, заметить сбой и восстановить сервис. Начнём с магазина, у которого после обновления перестал открываться каталог."),
    E("p",go?"Начни с функций. Как только расчёт заработает, попробуй найти файл в Linux и сохранить правку в Git. Эти два блока можно проходить параллельно с Go. После первых запросов SQL спроектируй таблицы, затем подключай базу к обработчику.":"Сначала разберись со сбоем на модели в Bash. Затем научись читать журналы Linux и проверять, куда Nginx отправляет запрос. Docker понадобится для упаковки версии, Kubernetes — для управления запущенными копиями. Для вложенного Docker и kind подготовь учебную виртуальную машину."),
    E("p","Уроки открыты в любом порядке. Экзамен нужен только для зачёта блока. В нём и во входной проверке нет подсказок."));
  if(nextLesson) info.append(B("К уроку · "+nextLesson.title+" →",()=>learn(nextLesson),"cta"));
  campus.append(info);
  role.blocks.forEach((block,i)=>{
    const lessons=blockModules(block);
    const total=lessons.flatMap(m=>m.items), solved=total.filter(done).length;
    const box=E("section","","phase"+(i===active?" focus":""));
    const label=E("div","","phaseTitle"), desc=E("div");
    desc.append(E("b",block[0]),E("span",block[1]));
    label.append(E("i",examPassed(role,block)?"✓":String(i+1)),desc,E("em",solved+" / "+total.length));
    const content=E("div","","blockBody");
    for(const m of lessons) {
      const row=routing.link("",routing.lessonPath(m,role),"lessonLink");
      row.append(E("span",m.items.every(done)?"✓":"○"),E("b",m.title),E("em",m.items.filter(done).length+" / "+m.items.length));
      content.append(row);
    }
    const checks=E("div","","blockActions");
    if(!state.reading) {
      checks.append(B("Проверить уровень",()=>assessment(role,block,false)),
        B(examPassed(role,block)?"Пересдать экзамен":"Экзамен",()=>assessment(role,block,true)));
    }
    if(lessons.some(m=>m.engine||m.kind)) checks.append(E("span","Нужна учебная VM"));
    content.append(checks);
    box.append(label,content);
    campus.append(box);
    if(index===i) requestAnimationFrame(()=>box.scrollIntoView({block:"start"}));
  });
}

function enterLesson(m) {
  return learn(m);
}

function assessment(role,block,exam) {
  if(session) {
    summary();
    return;
  }
  const ids=assessmentIds(block,exam);
  const kind=exam?"Экзамен":"Проверка уровня";
  const independent=ids.filter(id=>byID(id).assessmentOnly).length;
  show(kind+" · "+block[0], "Заданий без подсказок — "+ids.length+". "+(exam ?
    "Для зачёта реши все за одну серию. Можно повторять проверки." :
    "В конце увидишь, какие уроки стоит повторить. Зачёт экзамена не выставляется."));
  panel.append(E("p", independent===ids.length
    ? "Здесь отдельные условия. Результат серии не меняет отметки в обычной практике."
    : independent ? "Часть задач взята из практики. Отдельных условий в этой серии — "+independent+"."
    : "В этой серии используются задачи из практики. Ты мог встречать их в уроках."));
  for(const id of ids) panel.append(E("p",byID(id).title));
  panel.append(B("Начать",()=>transition(byID(ids[0]),{
    kind,ids,pos:0,start:Date.now(),attempts:0,passed:{},blind:true,
    assessment:{role:role.key,key:blockKey(role,block),exam}
  }),"primary"));
}

function blockReport() {
  const a=session.assessment;
  const role=roleBy(a.role);
  const i=role.blocks.findIndex(b=>blockKey(role,b)===a.key);
  const gaps=[...new Set(session.ids.filter(id=>!session.passed[id]).map(id=>locate(byID(id))))];
  panel.append(E("h2",gaps.length?"Повтори перед следующей попыткой":a.exam?"Блок сдан":"Можно переходить к экзамену"));
  for(const m of gaps) panel.append(B(m.title+" · открыть урок →",async()=>{
    if(!confirm("Завершить серию и перейти к уроку? Черновики серии удалятся.")) return;
    await transition(item,null);
    if(!session) {
      career=role;
      await learn(m);
    }
  },"line"));
  const advance=!gaps.length && a.exam && i+1<role.blocks.length;
  panel.append(B(advance?"Закончить серию и открыть следующий блок":"Закончить серию и вернуться в блок",async()=>{
    if(!confirm("Завершить серию? Её черновики удалятся. Зачёты сохранятся.")) return;
    await transition(item,null);
    if(!session) showRole(role,advance?i+1:i);
  },"primary"));
}

// Entry probes and exit tasks are intentionally different. Never pick by list order.
const assessmentPairs = {
  1:"pwd append",2:"copy find",3:"exec audit",4:"count status",5:"port tsv",6:"list compare",
  7:"pid env",8:"default pipeline",9:"stage revert",10:"body probe",11:"pick join",
  12:"once log",13:"cmd script",14:"read http",15:"config scale",16:"logs atomic",
  17:"fd term",18:"pids health",21:"missing cursor",22:"qty unique",31:"lint canary",
  32:"health host",34:"snapshot dedup",35:"wrap limit",36:"send deadline",37:"count pool",
  38:"parse middleware",39:"rows race",40:"present aside",41:"codes stream",42:"prefix diff",
  43:"two sub",44:"fixed chars",45:"balance fifo",46:"heap lru",47:"lower capacity",
  48:"height bst",49:"bfs topo",50:"dijkstra rooms",51:"coins bag",
  134:"feed partial",135:"plan stats",136:"versions vacuum",137:"blockers nowait",
  141:"repeat outbox",142:"observe rate",143:"latency dashboard",144:"missing trace",145:"load recover",
  138:"undo recover",139:"bytes flush",140:"base target",
  130:"peak duration",131:"prefix ledger",132:"nearest route",133:"compatible revenue",
  52:"plan locked",53:"peak pool",54:"key commit",55:"ack retry",56:"auth owner",
  57:"counter budget",58:"p95 gate",59:"probe roll",61:"link port",62:"pipe publish",
  63:"log grace",64:"seek group",65:"routing dlx",66:"relay inbox",67:"fraction board",
  68:"smoke threshold",69:"metric retain",70:"unary watch",71:"child error",72:"service undo",
  73:"copy handler",75:"token policy",76:"add batch",77:"limit debit",78:"count filter",
  79:"lookup freq",80:"review merge",81:"admin probe",82:"env verify",
  83:"subtotal batch",84:"last index",85:"budget fetch",86:"offer limit",87:"health drain",89:"sku line",90:"snapshot split",91:"base daily",92:"first weighted",
  93:"length exchange",94:"snapshot claim",95:"rule decorator",96:"timeout history",97:"lock apply",
  98:"read once",99:"inventory repair",100:"format missing",101:"body conditional",102:"names latest",103:"receipt revenue",104:"inspect restore",105:"guest resale",
  106:"owner frame",107:"unpack empty",108:"frames parts",109:"hubs move",110:"split conflict",111:"history audit",
  146:"fetch integrate",112:"rescue file",113:"pick replay",114:"locate repair",
  115:"trace rotate",116:"status atomic",117:"observe decide",118:"fallback audit",
  119:"alias switch",120:"archive restore",
  121:"decode pages",122:"count header",123:"counter reuse",124:"window clone",
  125:"admit join",126:"publish handoff",127:"mark prune",128:"format label",129:"normalize unwrap"
};
function assessmentIds(block,exam) {
  return blockModules(block).flatMap(m => {
    if(m.assessments){
      const phase=exam?"exam":"entry";
      return m.assessments.filter(t=>t.assessmentOnly===phase).map(t=>t.id);
    }
    if(m.id==="88") return exam ? ["88-import","88-boundary"] : ["88-init","88-build"];
    if(m.id==="60") return exam ? ["60-reserve","60-final"] : ["60-input","60-stock"];
    const slug=assessmentPairs[Number(m.id)].split(" ")[Number(exam)];
    return [m.id+"-"+slug];
  });
}

// A prediction aid only. HTTP lab checks still run against the local server.
function hostDiagram() {
  const box=E("section","","hostDemo");
  const host=picker(["api.test","admin.test","127.0.0.1"].map(h=>[h,h]));
  const path=picker(["/health","/orders","/empty","/missing"].map(p=>[p,p]));
  host.setAttribute("aria-label","Имя сайта");
  path.setAttribute("aria-label","Путь запроса");
  const code=E("pre"), answer=E("output");
  answer.setAttribute("aria-live","polite");
  function paint() {
    code.textContent="GET "+path.value+" HTTP/1.1\nHost: "+host.value+":8080";
    const key=host.value+path.value;
    answer.textContent={
      "api.test/health":"200 · ready — приложение готово.",
      "admin.test/health":"200 · admin-ready — ответила панель.",
      "api.test/empty":"204 · Ответ без тела. Условие HTTP 200 не выполнено.",
      "api.test/orders":"503 · busy — маршрут найден, сервис занят."
    }[key] || "404 · missing — у этого сайта нет такого маршрута.";
  }
  host.onchange=path.onchange=paint;
  box.append(E("b","Прогноз для 127.0.0.1:8080"),host,path,code,answer);
  paint();
  return box;
}

// Local models. Actual deliveries are checked by the broker labs.
function brokerDemo(id){
  const kafka=id==="64";
  const box=E("section","","hostDemo brokerDemo");
  const controls=E("div","","brokerInputs"),wrap=E("div","","dataScroll wideData");
  const table=E("table"),output=E("output");
  const select=(title,choices)=>{
    const label=E("label",title),input=picker(choices);
    label.append(input);
    controls.append(label);
    input.onchange=paint;
    return input;
  };
  const action=kafka?select("Что успел сделать обработчик",[
    ["failed","save вернула ошибку"],["saved","Сохранить без commit"],["committed","Сохранить и зафиксировать позицию"]
  ]):select("Ключ публикации",[["paid","paid"],["void","void"]]);
  const mode=kafka?select("Кто читает дальше",[
    ["new","Новый клиент той же группы"],["same","Тот же клиент"]
  ]):select("Обязательная маршрутизация",[["yes","mandatory = true"],["no","mandatory = false"]]);
  table.createCaption().textContent=kafka?"Один раздел · автофиксация отключена":"Один обменник direct · привязка paid";
  const body=table.createTBody();
  function row(name,value){
    const tr=body.insertRow(),th=E("th",name);
    th.scope="row";
    tr.append(th);
    tr.insertCell().textContent=value;
  }
  function paint(){
    body.replaceChildren();
    if(kafka){
      const saved=action.value!=="failed",committed=action.value==="committed";
      const repeat=mode.value==="new"&&!committed;
      row("Результат pay",saved?"Сохранён":"Не сохранён");
      row("Позиция после чтения",8);
      row("Позиция группы",committed?8:7);
      row("Следующая запись",repeat?"7 · pay":"8 · ship");
      output.textContent=repeat?(saved?"Эффект уже сохранён. Повтор pay не должен применить его второй раз.":"После перезапуска можно заново обработать pay."):
        committed?"Новая позиция группы совпадает с позицией клиента.":
        saved?"Клиент продвинулся. При перезапуске до фиксации pay придёт снова.":"Клиент уже перешёл к ship. Фиксация более поздней позиции без восстановления pay приведёт к пропуску работы.";
    }else{
      const routed=action.value==="paid",returned=!routed&&mode.value==="yes";
      row("Publisher confirm","Ack");
      row("Возврат basic.return",returned?"Да":"Нет");
      row("Очередь invoices",routed?"1 сообщение":"Пуста");
      output.textContent=routed?"Ключ совпал. Работа доступна в очереди. Подтверждение обработки от работника ещё не получено.":
        returned?"Маршрута нет. Издатель получает возврат до положительного подтверждения публикации.":
        "Маршрута нет, возврат отключён. Издатель видит Ack, хотя задание не попало в очередь.";
    }
  }
  output.setAttribute("aria-live","polite");
  wrap.append(table);
  box.append(E("b",kafka?"Откуда продолжится чтение":"Что видит издатель RabbitMQ"),
    E("p",kafka?"В разделе две записи, 7 · pay и 8 · ship. Группа сохранила позицию 7. Клиент только что прочитал pay. Измени результат работы и выбери, кто получит следующую запись.":
      "Очередь invoices привязана по ключу paid. Других маршрутов нет. Брокер работает штатно, подтверждения включены, работников пока нет. Измени ключ и флаг mandatory."),controls,wrap,output);
  paint();
  return box;
}

function accessDemo() {
  const box=E("section","","hostDemo accessDemo");
  const client=picker([["reports","reports"],["billing","billing"],["audit","audit"],["none","Без токена"]]);
  const active=picker([["yes","Активен"],["no","Неактивен"]]);
  const label=(title,field)=>{
    const node=E("label",title+" ");
    node.append(field);
    return node;
  };
  const wrap=E("div","","dataScroll wideData"), table=E("table"), result=E("output");
  result.setAttribute("aria-live","polite");
  table.createCaption().textContent="Запросы к /orders";
  const head=table.createTHead().insertRow();
  for(const name of ["Метод","HTTP","Причина"]){
    const th=E("th",name);
    th.scope="col";
    head.append(th);
  }
  const body=table.createTBody();
  function paint(){
    const id=client.value;
    active.disabled=id==="none";
    const failure=id==="none"?"Токен отсутствует":active.value==="no"?"active = false":
      id==="audit"?"Токен выдан для другого API":"";
    body.replaceChildren();
    const codes=[];
    for(const method of ["GET","POST","DELETE"]){
      const allowed=method==="GET" || (method==="POST" && id==="billing");
      const code=failure?401:allowed?204:403;
      const row=body.insertRow();
      const th=E("th",method);
      th.scope="row";
      row.append(th);
      row.insertCell().textContent=code;
      row.insertCell().textContent=failure || (allowed?"Разрешено":"Нет права на метод");
      codes.push(method+" "+code);
    }
    result.textContent=(failure?"Проверка прав не выполняется. ":"Клиент распознан. ")+codes.join(", ")+".";
  }
  client.onchange=active.onchange=paint;
  wrap.append(table);
  box.append(E("b","Модель доступа к заказам"),label("Клиент",client),label("Токен",active),wrap,result);
  paint();
  return box;
}

// Small models for predicting a result before opening the exercise.
function loadExperiment(id) {
  const retry=id==="85";
  const box=E("section","","hostDemo loadDemo");
  const slider=E("input");
  const title=retry ? "Пауза перед повтором" : "Среднее время обработки";
  Object.assign(slider,{type:"range",min:retry?0:50,max:retry?250:1000,
    step:retry?10:50,value:retry?100:150});
  slider.setAttribute("aria-label",title);
  const label=E("b"), bar=E("progress"), result=E("output");
  bar.max=retry?150:20;
  bar.setAttribute("aria-label",retry?"Оставшееся время в мс":"Занятые места в модели");
  result.setAttribute("aria-live","polite");
  function paint() {
    const ms=Number(slider.value);
    label.textContent=title+" · "+ms+" мс";
    slider.setAttribute("aria-valuetext",ms+" мс");
    if(retry) {
      const remaining=Math.max(0,150-ms);
      bar.value=remaining;
      result.textContent="На повтор осталось "+remaining+" мс. "+
        (remaining>=80?"Можно выделить 80 мс на попытку.":"Для попытки нужно 80 мс. Остановись или сократи паузу.");
      box.classList.toggle("tight",remaining<80);
    } else {
      const demand=100*ms/1000;
      bar.value=Math.min(20,demand);
      result.textContent="100 × "+(ms/1000).toLocaleString("ru-RU")+" с → в среднем нужно "+demand+" мест из 20. "+
        (demand>20?"При такой нагрузке очередь будет расти, если принимать все запросы.":
          demand===20?"Запаса на всплески нет.":"Есть запас. Короткий всплеск всё равно может занять все места.");
      box.classList.toggle("tight",demand>=20);
    }
  }
  slider.oninput=paint;
  box.append(E("p",retry?"Из 500 мс уже потрачено 300. Оставь 50 мс на отправку ответа. При какой паузе ещё поместится повтор?":
    "Приходит 100 запросов в секунду. Одновременно можно обрабатывать 20. Увеличь время обработки и найди предел."),label,slider,bar,result);
  paint();
  return box;
}

function cohortDemo() {
  const box=E("section","","hostDemo metricDemo cohortDemo");
  const slider=E("input"), label=E("label"), stamp=E("strong"), summary=E("output");
  slider.type="range";
  slider.min="1";
  slider.max="7";
  slider.value="6";
  summary.setAttribute("aria-live","polite");
  label.append("Данные полны по ",stamp,slider);
  const wrap=E("div","","dataScroll"), table=E("table");
  table.createCaption().textContent="Оплаты по календарным дням января";
  const head=table.createTHead().insertRow();
  for(const name of ["Клиент","Дни оплат","Дата D1","Возврат"]){
    const th=E("th",name);
    th.scope="col";
    head.append(th);
  }
  const body=table.createTBody();
  wrap.append(table);
  // A separate example. Two payments on the same day still count once.
  const visits=[[1,2,2],[1,3],[1],[5,6],[6]];
  function render(){
    const end=Number(slider.value);
    stamp.textContent=end+" января";
    slider.setAttribute("aria-valuetext",stamp.textContent);
    let observed=0, returned=0, pending=0;
    body.replaceChildren();
    visits.forEach((dates,i)=>{
      const visible=dates.filter(day=>day<=end);
      if(!visible.length) return;
      const d1=visible[0]+1;
      const ready=d1<=end, back=visible.includes(d1);
      if(ready) observed++;
      else pending++;
      if(back) returned++;
      const tr=body.insertRow(), name=E("th",String(i+1));
      name.scope="row";
      tr.append(name);
      tr.insertCell().textContent=visible.join(", ");
      tr.insertCell().textContent=String(d1);
      const status=tr.insertCell();
      status.textContent=!ready?"Ждём":back?"Да":"Нет";
      status.className=!ready?"pending":back?"returned":"";
    });
    const ratio=observed
      ? returned+" из "+observed+" · "+(100*returned/observed).toLocaleString("ru-RU",{maximumFractionDigits:2})+"%"
      : "нет завершённых наблюдений · NULL";
    summary.textContent="D1 · "+ratio+". Ожидают следующего дня — "+pending+".";
  }
  slider.oninput=render;
  box.append(E("b","Граница наблюдения"),
    E("p","В отдельном примере пять покупателей. Перемещай дату отчёта. В таблице видны только покупки, которые уже произошли к концу выбранного дня."),
    label,wrap,summary,
    E("p","Сравни 6 и 7 января. Новых оплат нет, но для клиента 5 становится известен результат. Теперь он входит в знаменатель."));
  render();
  return box;
}

function metricDemo() {
  const box=E("section","","hostDemo metricDemo");
  const count=E("p"), answer=E("output");
  answer.setAttribute("aria-live","polite");
  let orders=[1,0,0,0];
  const buttons=orders.map((_,i)=>B("Клиент "+(i+1),()=>{
    orders[i]++;
    paint();
  }));
  function paint() {
    const total=orders.reduce((sum,n)=>sum+n,0);
    const buyers=orders.filter(n=>n>0).length;
    count.textContent="Оплаты по клиентам · "+orders.join(" / ");
    answer.textContent="Оплат "+total+" · Покупателей "+buyers+" из 4 · Конверсия "+buyers*25+"%";
  }
  box.append(E("b","Повторная покупка и конверсия"),E("p","В отдельном примере из четырёх клиентов пока заплатил один. Добавь оплату первому клиенту, затем второму. Сравни долю покупателей."),
    count,...buttons,B("Сбросить",()=>{orders=[1,0,0,0];paint()}),answer);
  paint();
  return box;
}

// These are local timelines. The SQL exercise opens independent database sessions.
function snapshotDemo() {
  const box=E("section","","hostDemo metricDemo snapshotDemo");
  const button=B("",advance);
  const a=E("output"), b=E("output"), caption=E("p");
  const labels=["Касса Б продаёт одну коробку","Повторить чтение в А","Начать новую транзакцию в А","Сначала"];
  const notes=[
    "А открыла транзакцию и прочитала остаток. Сравни два варианта одного отчёта.",
    "Б уже зафиксировала продажу. Какое число увидит А при повторном чтении?",
    "В первом случае запрос видит свежую продажу. Во втором продолжает читать прежний снимок.",
    "Теперь обе новые транзакции видят продажу."
  ];
  let step=0;
  function advance() {step=(step+1)%4;paint()}
  function paint() {
    button.textContent=labels[step];
    caption.textContent=notes[step];
    a.textContent="Read Committed · "+["5","5 → ?","5 → 4","5 → 4 → 4"][step];
    b.textContent="Repeatable Read · "+["5","5 → ?","5 → 5","5 → 5 → 4"][step];
  }
  const live=E("div");
  live.setAttribute("aria-live","polite");
  live.append(a,b,caption);
  box.append(E("b","Два снимка одной продажи"),live,button);
  paint();
  return box;
}

function checkoutAlertDemo(){
  const box=E("section","","hostDemo alertRuleDemo");
  const controls=E("div"),timeline=E("ol"),result=E("output");
  const slider=(title,max,value)=>{
    const label=E("label"),text=E("b"),input=E("input");
    Object.assign(input,{type:"range",min:0,max,step:1,value});
    input.setAttribute("aria-label",title);
    input.oninput=paint;
    label.append(text,input);
    controls.append(label);
    return {text,input,title};
  };
  const total=slider("Запросы за окно",30,10);
  const errors=slider("Из них 5xx",10,3);
  const age=slider("Секунды с первой оценки",5,2);
  function paint(){
    const n=Number(total.input.value);
    errors.input.max=String(n);
    const bad=Number(errors.input.value),sec=Number(age.input.value);
    for(const field of [total,errors,age]) field.text.textContent=field.title+" · "+field.input.value;
    const eligible=n>=5 && bad*5>n;
    const pct=n?(100*bad/n).toLocaleString("ru-RU",{maximumFractionDigits:2})+" %":"нет данных";
    timeline.replaceChildren();
    for(let i=0;i<=5;i++){
      const state=!eligible?"inactive":i<3?"pending":"firing";
      const item=E("li","",state);
      item.append(E("span",i+" с"),E("strong",state));
      if(i===sec)item.setAttribute("aria-current","step");
      timeline.append(item);
    }
    const reason=n===0?"Доля не определена.":n<5?"В окне меньше пяти запросов.":
      bad*5<=n?"Доля не превышает 20 %.":sec<3?"До firing ещё "+(3-sec)+" с при сохранении условия.":
      "Оба условия держатся не меньше трёх секунд. Правило перешло в firing.";
    result.textContent="Доля 5xx · "+pct+". "+reason;
  }
  result.setAttribute("aria-live","polite");
  timeline.setAttribute("aria-label","Оценки правила раз в секунду");
  box.append(E("b","Порог CheckoutErrors"),E("p","Упрощённая модель. На каждом шаге оценка за последние 10 секунд одинакова. В момент 0 правило проверено впервые. На шкале выделена выбранная секунда."),controls,timeline,result,
    E("small","На стенде окно сдвигается. При нарушении условия отсчёт pending начинается заново со следующего превышения. Доставка уведомления в эту шкалу не входит."));
  paint();
  return box;
}

function percentileDemo(){
  const box=E("section","","hostDemo percentileDemo");
  const slider=E("input"),title=E("b"),bars=E("div"),result=E("output");
  Object.assign(slider,{type:"range",min:0,max:5,value:1,step:1});
  slider.setAttribute("aria-label","Число медленных запросов");
  bars.setAttribute("role","img");
  bars.className="latencyBars";
  result.setAttribute("aria-live","polite");
  function paint(){
    const slow=Number(slider.value),fast=20-slow;
    const p95=fast>=19?80:2000;
    title.textContent="Ответов за 2 секунды · "+slow+" из 20";
    bars.replaceChildren();
    for(let i=1;i<=20;i++){
      const bar=E("span","",i>fast?"slow":"fast");
      if(i===19)bar.classList.add("rank");
      bars.append(bar);
    }
    bars.setAttribute("aria-label",fast+" запросов по 80 мс, "+slow+" по 2000 мс. Ранг 19 — "+p95+" мс.");
    result.textContent="p95 = "+p95+" мс · среднее = "+((fast*80+slow*2000)/20)+" мс · доля медленных = "+slow*5+" %";
  }
  slider.oninput=paint;
  box.append(E("b","Какая задержка попадёт в p95"),E("p","20 ответов отсортированы от быстрых к медленным. Низкий столбец — 80 мс, высокий — 2000 мс. Рамкой отмечен 19-й ответ. Добавь второй медленный запрос."),title,slider,bars,result);
  paint();
  return box;
}

function shutdownDemo(){
  const box=E("section","","hostDemo shutdownDemo");
  const slider=E("input"),title=E("b"),output=E("output");
  Object.assign(slider,{type:"range",min:0,max:240,step:10,value:50});
  slider.setAttribute("aria-label","Время на остановку, мс");
  output.setAttribute("aria-live","polite");
  const ns="http://www.w3.org/2000/svg";
  const svg=document.createElementNS(ns,"svg");
  svg.setAttribute("viewBox","0 0 360 118");
  svg.setAttribute("role","img");
  function mark(tag,attrs,value=""){
    const node=document.createElementNS(ns,tag);
    for(const [key,val] of Object.entries(attrs))node.setAttribute(key,val);
    node.textContent=value;
    svg.append(node);
  }
  function paint(){
    const grace=Number(slider.value);
    title.textContent="Срок ожидания · "+grace+" мс";
    slider.setAttribute("aria-valuetext",grace+" мс");
    svg.replaceChildren();
    for(const [y,label,end,color] of [[15,"Активный запрос",120,"#5140ba"],[62,"Ожидание Shutdown",grace,"#087264"]]){
      mark("text",{x:10,y,fill:"#282441","font-size":13},label+" · "+end+" мс");
      mark("rect",{x:10,y:y+7,width:340,height:12,rx:4,fill:"#dddaf0"});
      mark("rect",{x:10,y:y+7,width:end*340/240,height:12,rx:4,fill:color});
    }
    const x=10+grace*340/240;
    mark("line",{x1:x,x2:x,y1:20,y2:91,stroke:"#a54616","stroke-width":2,"stroke-dasharray":"3 3"});
    for(const t of [0,120,240])mark("text",{x:10+t*340/240,y:108,"text-anchor":t===0?"start":t===120?"middle":"end","font-size":12,fill:"#413960"},t+" мс");
    const note=grace<120?"Срок истекает на "+(120-grace)+" мс раньше ответа. Shutdown вернёт ошибку срока. Обработчик ещё работает.":
      grace===120?"Запаса нет. При совпадении событий результат зависит от того, когда сервер заметит завершение запроса.":
      "После ответа остаётся "+(grace-120)+" мс, чтобы сервер успел заметить освобождение соединения. Если успеет, Shutdown вернёт nil.";
    output.textContent=note;
    svg.setAttribute("aria-label","До конца запроса 120 мс. Срок ожидания "+grace+" мс.");
  }
  slider.oninput=paint;
  box.append(E("b","Остановка при активном запросе"),E("p","В момент 0 сервер снял готовность и начал Shutdown. Единственный запрос завершится через 120 мс. Процесс остаётся запущенным. Зелёная полоса показывает доступное время, пунктир отмечает дедлайн."),title,slider,svg,output);
  paint();
  return box;
}

function outboxDemo(){
  const box=E("section","","hostDemo outboxDemo");
  const outcome=picker([["commit","A фиксирует изменения"],["rollback","Вставка у A отклонена"]]);
  outcome.setAttribute("aria-label","Исход первой транзакции");
  const step=E("input"),title=E("b"),output=E("output");
  Object.assign(step,{type:"range",min:0,max:4,step:1,value:2});
  step.setAttribute("aria-label","Шаг транзакций");
  output.setAttribute("aria-live","polite");
  const wrap=E("div","","dataScroll wideData"),table=E("table");
  table.createCaption().textContent="Заказ 42 · два события paid";
  const head=table.createTHead().insertRow();
  for(const name of ["Участник","Наблюдаемое состояние"]){
    const th=E("th",name);
    th.scope="col";
    head.append(th);
  }
  const body=table.createTBody();
  function paint(){
    const i=Number(step.value),ok=outcome.value==="commit";
    const [a,b,note]=[
      ["Читает pending с блокировкой","Ещё не начал","Обработчик A заблокировал только строку 42."],
      ["Обновил до confirmed","Ждёт строку 42","Обычный SELECT на третьем соединении по-прежнему видит старую зафиксированную версию."],
      ok?["Записал ship","Ждёт строку 42","Обе записи пока видны только A."]:["Ошибка вставки ship","Ожидает результат A","У A произошла ошибка. Изменения не фиксируются. B может продолжить после снятия блокировки."],
      ok?["COMMIT","Прочитал confirmed","B получил уже обновлённую строку. Повтор paid не требует команды."]:["ROLLBACK","Прочитал pending","B первым сможет зафиксировать оплату. В этой модели сбой вставки был только у A."],
      [ok?"COMMIT":"ROLLBACK",ok?"COMMIT без изменений":"COMMIT с записью ship","Итог одинаковый. Команду записал обработчик "+(ok?"A":"B")+". Доставка на склад ещё не подтверждена."]
    ][i];
    const visible=i===4 || (i===3 && ok);
    body.replaceChildren();
    for(const [name,value] of [["A",a],["B",b],["deliveries",visible?"confirmed":"pending"],["dispatch_outbox",visible?"(42, ship)":"пусто"]]){
      const row=body.insertRow(),th=E("th",name);
      th.scope="row";row.append(th);
      row.insertCell().textContent=value;
    }
    title.textContent="Шаг "+(i+1)+" из 5";
    step.setAttribute("aria-valuetext",title.textContent);
    output.textContent=note;
  }
  outcome.onchange=step.oninput=paint;
  wrap.append(table);
  box.append(E("b","Два обработчика одного платежа"),E("p","Выбери исход A и перемещай ползунок. Последние две строки показывают, что увидит отдельный читатель при новом запросе в режиме Read Committed."),outcome,title,step,wrap,output);
  paint();
  return box;
}

function sagaDemo() {
  const box=E("section","","hostDemo metricDemo sagaDemo");
  const output=E("output"), history=E("ol"), controls=E("div");
  const states={pending:"Ждём ответ банка",unknown:"Проверяем платёж",confirmed:"Заказ оплачен",
    releasing:"Ждём освобождения резерва",cancelled:"Резерв снят",review:"Нужна ручная сверка"};
  const events={timeout:"Время вышло",paid:"Оплата прошла",declined:"Банк отказал",released:"Резерв снят"};
  const commands={check:"запросить статус",ship:"отправить товар",release:"снять резерв"};
  const rules={
    pending:{timeout:["unknown","check"],paid:["confirmed","ship"],declined:["releasing","release"]},
    unknown:{paid:["confirmed","ship"],declined:["releasing","release"]},
    releasing:{released:["cancelled"],paid:["review"]},
    cancelled:{paid:["review"]}
  };
  let state="pending";
  function paint() {output.textContent=states[state]+" · "+state}
  function apply(event) {
    const [next,command]=rules[state]?.[event] || [state];
    const action=command ? command+" · "+commands[command] : next===state ? "без изменений" : "без новой команды";
    state=next;
    history.append(E("li",events[event]+" → "+state+" · "+action));
    if(history.children.length>6) history.firstChild.remove();
    paint();
  }
  for(const [event,name] of Object.entries(events)) controls.append(B(name,()=>apply(event)));
  controls.append(B("Сначала",()=>{state="pending";history.replaceChildren();paint()}));
  output.setAttribute("aria-live","polite");
  box.append(E("b","Один заказ, разные исходы"),E("p","Дождись таймаута, затем дважды подтверди оплату. Сколько команд отгрузки сформирует координатор?"),
    output,controls,history,E("small","На экране последние шесть событий. Отдельно попробуй отказ, снятие резерва и запоздалую оплату."));
  paint();
  return box;
}

function frameDemo() {
  const box=E("section","","hostDemo metricDemo frameDemo");
  const stream=[0,2,79,75,0,1,65];
  const cells=E("div","","frameBytes");
  const output=E("output");
  output.setAttribute("aria-live","polite");
  let offset=0;
  const one=B("Прочитать 1 байт",()=>advance(1));
  const three=B("Прочитать до 3 байтов",()=>advance(3));
  function advance(n) {
    offset=Math.min(stream.length,offset+n);
    cells.replaceChildren();
    stream.forEach((value,i)=>{
      const header=[0,1,4,5].includes(i);
      const cell=E("span",header ? String(value) : String.fromCharCode(value),header?"size":"data");
      if(i<offset)cell.classList.add("seen");
      cells.append(cell);
    });
    const parsed=[];
    let i=0;
    while(offset-i>=2) {
      const size=stream[i]*256+stream[i+1];
      if(offset-i<2+size)break;
      parsed.push(String.fromCharCode(...stream.slice(i+2,i+2+size)));
      i+=2+size;
    }
    const waiting=offset===stream.length?"Поток разобран.":offset-i<2?
      "Для длины нужно ещё байтов — "+(2-offset+i)+".":
      "Для тела нужно ещё байтов — "+(stream[i]*256+stream[i+1]+2-offset+i)+".";
    output.textContent="Прочитано "+offset+" из 7. Готовые сообщения — "+(parsed.join(", ")||"пока нет")+". "+waiting;
    one.disabled=three.disabled=offset===stream.length;
  }
  box.append(E("b","Два сообщения в одном потоке"),E("p","Числа задают длину, буквы составляют тело. Дважды прочитай по три байта. Какое сообщение уже можно передать приложению?"),
    cells,one,three,B("Сначала",()=>{offset=0;advance(0)}),output);
  advance(0);
  return box;
}

// A worked example using the same six orders as the first SQL exercise.
function queryDemo() {
  const box=E("section","","hostDemo metricDemo queryDemo");
  const source=[
    [1,100,"paid"],[2,200,"new"],[3,300,"paid"],
    [4,200,"paid"],[5,200,"cancelled"],[6,100,"paid"]
  ];
  let step=0;
  const labels=["Оставить оплаченные","Отсортировать","Взять первые две","Сначала"];
  const tips=[
    "У каждой строки есть номер, сумма и статус. Сколько строк останется после фильтра?",
    "Заказы 2 и 5 исключены по статусу. Как теперь поставить самую крупную сумму первой?",
    "У заказов 1 и 6 поровну. Меньший номер оказался выше. Какие строки оставит LIMIT 2?",
    "Остались номера 3 и 4. Исходные данные не изменились."
  ];
  const code=E("code"), table=E("table"), body=E("tbody"), head=E("thead"), row=E("tr");
  const tip=E("p"), next=B("",()=>{step=(step+1)%4;render()});
  table.setAttribute("aria-label","Результат запроса по шагам");
  for(const name of ["id","amount","status"]) row.append(E("th",name));
  head.append(row);
  table.append(head,body);
  tip.setAttribute("aria-live","polite");
  function render() {
    let rows=source.slice();
    if(step>0) rows=rows.filter(r=>r[2]==="paid");
    if(step>1) rows.sort((a,b)=>b[1]-a[1] || a[0]-b[0]);
    if(step>2) rows=rows.slice(0,2);
    code.textContent=["SELECT id, amount, status FROM orders","WHERE status = 'paid'","ORDER BY amount DESC, id","LIMIT 2"].slice(0,step+1).join("\n")+";";
    body.replaceChildren();
    for(const values of rows) {
      const tr=E("tr");
      for(const value of values) tr.append(E("td",String(value)));
      body.append(tr);
    }
    tip.textContent=tips[step];
    next.textContent=labels[step];
  }
  box.append(E("b","Два самых дорогих оплаченных заказа"),code,table,tip,next);
  render();
  return box;
}

// A small, fixed fixture makes the order of LEFT JOIN and WHERE visible.
function joinDemo() {
  const box=E("section","","hostDemo metricDemo queryDemo joinDemo");
  const code=E("code"), table=E("table"), body=E("tbody"), head=E("thead"), row=E("tr");
  const tip=E("output");
  const filter=picker([["on","В ON"],["where","В WHERE"],["either","В WHERE или NULL"]]);
  filter.setAttribute("aria-label","Где проверять статус заказа");
  table.setAttribute("aria-label","Строки после соединения и отбора");
  tip.setAttribute("aria-live","polite");
  for(const name of ["name","id заказа","status"]) row.append(E("th",name));
  head.append(row);
  table.append(head,body);
  const clients=[[1,"Анна"],[2,"Илья"],[3,"Олег"]];
  const orders=[{id:7,client:1,status:"paid"},{id:8,client:1,status:"new"},{id:9,client:2,status:"new"}];
  function paint() {
    const on=filter.value==="on", either=filter.value==="either";
    code.textContent="SELECT c.name, o.id, o.status\nFROM clients c LEFT JOIN orders o\n  ON c.id = o.client_id"+
      (on?" AND":"\nWHERE")+" o.status = 'paid'"+(either?" OR o.id IS NULL":"")+"\nORDER BY c.id, o.id;";
    body.replaceChildren();
    for(const [id,name] of clients){
      const matches=orders.filter(o=>o.client===id && (!on||o.status==="paid"));
      for(const order of matches.length?matches:[null]){
        if(!on && order?.status!=="paid" && !(either&&!order))continue;
        const tr=E("tr");
        for(const value of [name,order?.id??"NULL",order?.status??"NULL"])
          tr.append(E("td",String(value)));
        body.append(tr);
      }
    }
    tip.textContent=on?"В ON мы ищем только оплаты. Для Ильи и Олега совпадений нет, поэтому LEFT JOIN создаёт для каждого строку с NULL.":either?"Олег вернулся. У Ильи есть совпадение по номеру клиента, поэтому строку с NULL соединение не создало. Заказ 9 не проходит ни одну часть WHERE.":"У Ильи после соединения остался новый заказ, у Олега статус NULL. Условие WHERE сохраняет только строки, где сравнение дало истину. Оба исчезли.";
  }
  filter.onchange=paint;
  box.append(E("b","Вернуть всех клиентов и показать только их оплаты"),
    E("p","У Анны оплачен заказ 7 и открыт заказ 8. У Ильи только новый заказ 9. У Олега заказов нет. Перенеси проверку статуса и проследи за Ильёй."),filter,code,table,tip);
  paint();
  return box;
}
