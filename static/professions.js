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
function careerView(role){
  return {
    key:role.key,name:role.name,result:role.result,path:routing.rolePath(role),
    blocks:role.blocks.map((block,index)=>{
      const modules=blockModules(block);
      return {
        name:block[0],goal:block[1],path:routing.rolePath(role,index),
        passed:examPassed(role,block),vm:modules.some(m=>m.engine||m.kind),
        lessons:modules.map(m=>({
          title:m.title,path:routing.lessonPath(m,role),
          solved:m.items.filter(done).length,total:m.items.length
        }))
      };
    })
  };
}

function showProfessions() {
  career=null;
  openPage("professions");
  routing.record("/careers","Профессии");
  roleNavigation();
  ForgeTask.renderCareers(campus,{careers:professions.map(careerView)});
}

function showRole(role,index) {
  openPage("program");
  routing.record(routing.rolePath(role,index),role.name);
  roleNavigation();
  career=role;
  ForgeTask.renderCareers(campus,{
    role:careerView(role),index,remember:path=>routing.record(path,role.name),
    assess:state.reading ? undefined : (i,exam)=>assessment(role,role.blocks[i],exam)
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
  show(kind+" · "+block[0], "Заданий без подсказок — "+ids.length+". "+(exam ?
    "Для зачёта реши все за одну серию. Можно повторять проверки." :
    "В конце увидишь, какие уроки стоит повторить. Зачёт экзамена не выставляется."));
  ForgeTask.renderRound(panel,{
    type:"assessment",exam,reading:!!state.reading,
    tasks:ids.map(id=>({id,title:byID(id).title,independent:!!byID(id).assessmentOnly})),
    start:()=>transition(byID(ids[0]),{
      kind,ids,pos:0,start:Date.now(),attempts:0,passed:{},checks:{},blind:true,
      assessment:{role:role.key,key:blockKey(role,block),exam}
    })
  });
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
