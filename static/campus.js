"use strict";
const campus = $("#campus"),
  E = element;
let tracks, scope, routing, lessonText;
const tasksFor = m => m.items;
const trackFor = (m) => tracks.find((t) => t.ids.includes(m.id));
const missing = (m) =>
  m.requires
    .map(moduleBy)
    .filter((x) => !x.items.every(done));
const heading = (label, title, desc) => {
  let d = E("div", "", "heading");
  d.append(E("small", label), E("h1", title), E("p", desc));
  return d;
};
function closeDrawer() {
  $("#modeMenu").dispatchEvent(new Event("dismiss"));
}
function openPage(kind) {
  document.body.classList.remove("full", "show", "reading");
  document.body.classList.add("portal");
  campus.className = "wrap " + kind;
  ForgeTask.unmountLibrary();
  ForgeTask.clearCareers();
  campus.replaceChildren();
  window.scrollTo(0, 0);
  $("#professions").classList.remove("current");
  $("#topics").classList.add("current");
  closeDrawer();
}
function workspace(mode) {
  document.body.classList.remove("portal");
  closeDrawer();
  $("#topics").classList.remove("current");
  $("#professions").classList.toggle("current",!!careerBlock(moduleNow));
  if (!session) {
    draftStore.setItem("campusLab", scope);
    draftStore.setItem("career:"+item.id,careerBlock(moduleNow) ? career.key : "");
    remember(moduleNow, mode === "theory" ? 1 : mode === "recap" ? 3 : 2);
  }
  requestAnimationFrame(() => {
    if (!document.body.classList.contains("portal")) size();
  });
}
function remember(m, step) {
  draftStore.setItem(
    "campus:" + scope,
    JSON.stringify([m.id, step, item?.id]),
  );
}
function saved(key) {
  try {
    const value = JSON.parse(draftStore.getItem("campus:" + key));
    return Array.isArray(value) ? value : [];
  } catch {
    return [];
  }
}
function bootCampus(data) {
  tracks = data.school.tracks;
  lessonText=ForgeTask.createSearch({tracks,modules:data.modules,coaching:data.school.coaching,route:()=>routing,trackFor});
  routing=ForgeTask.createNavigation({
    get busy(){return busy},get run(){return run},set run(value){run=value},
    get passedRun(){return passedRun},get token(){return state.token},
    get item(){return item},get moduleNow(){return moduleNow},get session(){return session},
    get career(){return career},set career(value){career=value},
    store:roundStore,byID,locate,done,roleBy,trackFor,catalog,hasTrack:key=>tracks.some(t=>t.key===key),
    showRole,showProfessions,select,transition,read,focus:lessonText.focus,watch,
    missing(link){
      openPage("missing");
      campus.append(heading("404","Урок не найден","Проверь адрес или выбери тему из каталога."),link);
    }
  });
  ForgeTask.mountModeMenu($("#modeMenu"));
  $("#brand").onclick = $("#topics").onclick = () => catalog();
  $("#professions").onclick = () => {
    const b=moduleNow && careerBlock(moduleNow);
    if (b && !document.body.classList.contains("portal")) return showRole(career,career.blocks.indexOf(b));
    showProfessions();
  };
  return routing.init(data);
}
function training(){
  if(session||state.reading)return;
  return {modules:state.modules,progress:state.progress,engine:state.engine,kind:state.kind,setup};
}
function mountCatalogue(host,plan,query,banner){
  const courses=tracks.map(t=>{
    const tasks=t.ids.flatMap(moduleByItems);
    return {key:t.key,name:t.name,description:t.description,lessons:t.ids.length,
      total:tasks.length,passed:tasks.filter(done).length};
  });
  ForgeTask.mountLibrary(host,{
    plan,courses,query,banner,training:training(),art:"/static/workshop.svg",reading:!!state.reading,remember:value=>routing.rememberSearch(value),
    search:lessonText.search
  });
}
const moduleByItems = id => moduleBy(id).items;
function catalog(key,query="") {
  career=null;
  openPage("tracks");
  const g = tracks.find((t) => t.key === key);
  if(!g&&query)routing.rememberSearch(query);
  else routing.catalogue(g);
  if (!g) {
    const lastTrack = tracks.find(t => t.key === draftStore.getItem("campusLab")) || tracks[0];
    const [lastLesson,lastMode,lastTask] = saved(lastTrack.key);
    const selected = lastTrack.ids.includes(lastLesson) && moduleBy(lastLesson);
    const savedRole = roleBy(draftStore.getItem("career:"+(lastTask || draftStore.getItem("forge-last"))));
    const sequence = savedRole?.blocks.flatMap(blockModules) || [];
    const resumeIndex = sequence.indexOf(selected);
    const start = resumeIndex >= 0 ?
        sequence.slice(resumeIndex).concat(sequence.slice(0,resumeIndex)).find(m=>!m.items.every(done)) :
        selected && !selected.items.every(done) ? selected :
        lastTrack.ids.map(moduleBy).find(m => !m.items.every(done));
    const focusTask = selected === start && start && lastMode === 2 &&
      start.items.includes(byID(lastTask)) && !done(byID(lastTask)) ? byID(lastTask) : null;
    const active = session ? byID(session.ids[session.pos]) : run ? item : routing.parkedTask();
    const current = active || focusTask;
    const lesson = current ? locate(current) : start;
    const first=!current && !selected && !session && !state.modules.some(m=>m.items.some(done));
    const banner=first ? {first:routing.lessonPath(moduleBy("76"),roleBy("backend"))} :
      lesson ? {
        solved:lesson.items.filter(done).length,total:lesson.items.length,
        track:trackFor(lesson).name,title:current?.title || lesson.title,
        description:current ? lesson.title : lesson.summary,
        label:active ? "Вернуться в лабораторию →" : selected ? "Продолжить →" : "Начать урок →",
        resume(){
          const target=current || lesson.items.find(t=>!done(t));
          career=roleBy(session?.assessment?.role) || (savedRole?.blocks.some(b=>b[2].includes(Number(lesson.id))) ?
            savedRole : roleBy(draftStore.getItem("career:"+target?.id))) || null;
          if(active) return active===item ? read($("#read").dataset.mode || "task") : select(active);
          return focusTask ? launch(focusTask) : enterLesson(lesson);
        }
      } : undefined;
    mountCatalogue(campus,session ? undefined : careerView(savedRole || roleBy("backend")),query,banner);
    return;
  }
  const [last,step,tid]=saved(g.key);
  const lessons=g.ids.map(moduleBy);
  const prev=lessons.find(m=>m.id===last);
  const next=prev && !prev.items.every(done) ? prev : lessons.find(m=>!m.items.every(done));
  let resume;
  if(next){
    const task=next===prev && step===2 && next.items.find(t=>t.id===tid && !done(t));
    const mode=next!==prev?"theory":step===3?"recap":step===2?"task":"theory";
    resume={id:next.id,label:(prev?"Продолжить":"Начать")+" · "+next.title,
      path:routing.taskPath(task||next.items.find(t=>!done(t)),mode)};
  }
  ForgeTask.mountCourse(campus,{
    title:g.title,name:g.name,description:g.description,model:g.key==="model",
    intro:introductions[g.key]||[g.title,g.description],resume,
    lessons:lessons.map(m=>({
      id:m.id,title:m.title,summary:m.summary,path:routing.lessonPath(m),
      tasks:m.items.map(t=>({id:t.id,title:t.title,done:done(t),path:routing.taskPath(t)}))
    }))
  });
}
function useBank(t) {
  scope = trackFor(locate(t)).key;
}
function launch(t) {
  if (!t || busy) return;
  if (session) {
    if (confirm("Завершить серию, удалить её черновики и перейти к уроку?"))
      return transition(t, null);
    return;
  }
  return select(t);
}
function taskPosition() {
  const a = session ? session.ids.map(byID) : tasksFor(moduleNow);
  return "Задание " + (a.indexOf(item) + 1) + " из " + a.length;
}
function nextCaption() {
  return tasksFor(moduleNow).at(-1) === item ? "Итог урока →" : "Далее →";
}
function courseMove(delta) {
  const a = tasksFor(moduleNow),
    t = a[a.indexOf(item) + delta];
  if (t && delta === 1 && run && run === passedRun) return transition(t, null, true);
  if (t) return launch(t);
  learn(moduleNow, delta < 0 ? 1 : 3);
}
async function learn(m, step=0) {
  if (!m || busy) return;
  if (!session && moduleNow === m && item && (!done(item) || run || step === 3 || !document.body.classList.contains("portal"))) {
    useBank(item);
    read(step === 3 ? "recap" : "theory");
    return;
  }
  const target = m.items.find(t => !done(t)) || m.items[0];
  const mode=step===3?"recap":"theory";
  if(!session)return select(target,false,mode);
  await launch(target);
  if (!session && item === target) read(mode);
}
function writingProps(mode,m){
  const key=mode==="notes"?"forge-note-"+item.id:"recall:"+m.id;
  const shared={draft:draftStore.getItem(key)||"",save:value=>draftStore.setItem(key,value)};
  if(mode==="notes")return {...shared,type:mode,title:item.title};
  const x=state.school.coaching[m.id]||m.example;
  const block=careerBlock(m);
  const sequence=block?blockModules(block):trackFor(m).ids.map(moduleBy);
  const next=sequence[sequence.indexOf(m)+1];
  const following=block && career.blocks[career.blocks.indexOf(block)+1];
  const destination=next || (following && blockModules(following)[0]);
  return {...shared,type:"recap",lesson:m.id,training:training(),title:m.title,reading:!!state.reading,
    tasks:m.items.map(t=>({id:t.id,title:t.title,done:done(t),path:routing.taskPath(t)})),
    question:x.question,answer:x.answer,format:formatLessonText,
    open:id=>launch(byID(id)),block:!!block,endBlock:!!block&&!next,back:returnToOutline,
    next:destination && {title:destination.title,summary:destination.summary,go:()=>enterLesson(destination)}
  };
}

function lessonBody(root,m){
  ForgeTask.mountTheory(root,{
    lesson:m,runExample:state.reading||(!item?.go&&item?.file!=='answer.sql')?undefined:lab.example,coach:state.school.coaching[m.id],model:ForgeTask.goExamples[m.id],format:formatLessonText,
    deps:(session?[]:missing(m)).map(pre=>({title:trackFor(pre).name+" / "+pre.title,open:()=>learn(pre)}))
  });
}

const introductions = {
  go:["Язык и стандартная библиотека","Сначала разберись, как объявлять функции, передавать значения и обрабатывать ошибки. Затем переходи к работе с файлами, параллельному выполнению и сетевым сервисам. Если уже пишешь на Go, проверь себя на срезах, интерфейсах и контексте отмены."],
  systems:["Выполнение программы","Время ответа складывается из работы процессора и ожидания. Чтобы различать эти затраты, нужно понимать, как программа обращается к памяти, выполняет системные вызовы и распределяет работу между потоками. Для чтения примеров пригодятся срезы и горутины Go."],
  linux:["Управление процессами и файлами","Bash — командная оболочка. Она разбирает введённые команды, запускает программы и связывает их потоки данных. Начни с путей и файлов, затем переходи к правам, журналам и диагностике процессов."],
  data:["Запросы и транзакции","SQL описывает, какие данные требуется получить или изменить. PostgreSQL выбирает способ выполнения запроса и согласует параллельные изменения. До изучения индексов и блокировок разберись, какие строки возвращают фильтры, соединения и группировки."],
  model:["От требований к схеме","Проектирование базы начинается с фактов, которые нужно хранить, и правил, которые должны выполняться при любой записи. Определи, что означает одна строка, как её отличить от других и какие изменения допустимы. Для реализации схемы пригодятся основы SQL."],
  analytics:["Определение метрики","Единица наблюдения определяет смысл результата. Доля заказов с возвратом и доля клиентов, вернувших хотя бы один заказ, требуют разных знаменателей. До написания запроса определи период, состав выборки и правила учёта повторов."],
  containers:["Упаковка и запуск сервисов","Docker позволяет собрать приложение с зависимостями и запускать один образ в разных средах. Compose описывает совместный запуск нескольких сервисов. Kubernetes поддерживает заданное состояние приложения в кластере и организует замену экземпляров. Начни с процессов, файлов и сети Linux."],
  algo:["Сложность и выбор структуры данных","Для выбора алгоритма важны размер входа, частота операций и доступная память. Построение индекса может стоить дороже одного линейного поиска и окупиться при повторных запросах. Для реализации решений на Go понадобятся циклы, срезы и map."],
  web:["Сетевое соединение и HTTP","DNS связывает имя сервиса с сетевым адресом. Транспорт обеспечивает обмен данными, а HTTP определяет смысл запроса и ответа. Разделение этих уровней позволяет отличить сбой соединения от ошибки маршрутизации в Nginx или ответа приложения."],
  reliability:["Устойчивость к частичным отказам","У сетевой операции может быть неизвестный результат. Пока клиент ждёт ответ, сервер уже мог сохранить данные. Разбери ограничения времени, отмену и условия безопасного повтора. Для практики понадобятся HTTP и конкурентность в Go."],
  design:["Границы ответственности","Архитектурное решение определяет, какой компонент владеет данными, от кого он зависит и где проходит граница транзакции. Оценивай решение по тому, какие части системы придётся менять вместе и какие гарантии сохранятся при отказе."],
  events:["Асинхронный обмен","Брокер сообщений позволяет отправителю передать работу получателю, который обработает её позднее. Успешная публикация ещё не подтверждает выполнение операции. При изучении Kafka и RabbitMQ следи за моментом подтверждения, порядком доставки и последствиями повтора."],
  ops:["Эксплуатация и выпуск","DevOps объединяет разработку и эксплуатацию вокруг общего процесса выпуска. Команда делает сборки воспроизводимыми, проверяет изменения до публикации и наблюдает за работой сервиса после неё. Для диагностики понадобятся Linux, HTTP и контейнеры."],
  git:["История изменений и совместная работа","Git сохраняет версии проекта и отношения между ними. Сначала научись видеть разницу между сохранённым файлом и подготовленным коммитом. Затем разбери независимую работу в ветках, объединение изменений и обмен с удалённым репозиторием."],
};

// Live accessors keep the router, editor and study controller on the same session.
let session=null, career=null;
const {
  modal,loadCourse,locate,byID,moduleBy,roleBy,blockModules,blockKey,professions,careerView,careerBlock,
  assessmentIds,assessment,showRole,showProfessions,enterLesson,returnToOutline,restoreSession,
  watch,codeKey,transition,markCheck,openRoundTask,move,summary,setup,inspectLab,roadmap
}=ForgeTask.mountStudy({
  draftStore,roundStore,openPage,done,trackFor,catalog,courseMove,learn,action,select,
  overview:lab.overview,localAtlas:window.localAtlas,
  get state(){return state}, get tracks(){return tracks}, get routing(){return routing},
  get moduleNow(){return moduleNow}, get item(){return item}, resetItem(){item=null},
  get run(){return run}, get passedRun(){return passedRun},
  get session(){return session}, set session(value){session=value},
  get career(){return career}, set career(value){career=value},
  get scope(){return scope}, set scope(value){scope=value},
  get busy(){return busy}, set busy(value){busy=value}
});
