"use strict";
const campus = $("#campus"),
  E = element,
  B = button;
let tracks, scope;
const tasksFor = m => m.items;
const locate = t => state.modules.find(m => m.items.includes(t) || m.assessments?.includes(t));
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
  $("#drawer").hidden = true;
  $("#more").setAttribute("aria-expanded", "false");
}
function openPage(kind) {
  document.body.classList.remove("full", "show", "reading");
  document.body.classList.add("portal");
  campus.className = "wrap " + kind;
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
  const menu = $("#drawer");
  for (const [id, title] of [
    ["practice", "Практика"],
    ["shift", "Дежурство"],
    ["interview", "Собеседование"],
    ["atlas", "Анимации алгоритмов"],
    ["path", "Связи между темами"],
    ["help", "Помощь"],
  ]) {
    menu.append(
      B(title, () => {
        closeDrawer();
        $("#" + id).click();
      }),
    );
  }
  $("#more").onclick = () => {
    menu.hidden = !menu.hidden;
    $("#more").setAttribute("aria-expanded", String(!menu.hidden));
  };
  document.addEventListener("click", (ev) => {
    if (!menu.contains(ev.target) && !ev.target.closest("#more")) closeDrawer();
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") closeDrawer();
  });
  $("#brand").onclick = $("#topics").onclick = () => catalog();
  $("#professions").onclick = () => {
    const b=moduleNow && careerBlock(moduleNow);
    if (b && !document.body.classList.contains("portal")) return showRole(career,career.blocks.indexOf(b));
    showProfessions();
  };
  return routing.init(data);
}
function lessonLink(m, key, ok, active = false) {
  const b = routing.link("",routing.lessonPath(m),"lessonLink");
  b.append(
    E("span", ok ? "✓" : "○"),
    E("b", m.title),
    E("em", active ? "Начать →" : "→"),
  );
  return b;
}
const moduleByItems = id => moduleBy(id).items;
function catalog(key) {
  career=null;
  openPage("tracks");
  const g = tracks.find((t) => t.key === key);
  routing.catalogue(g);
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
    if (lesson) {
      const banner = E("section","","resumeCard");
      const info = E("div");
      const t = trackFor(lesson);
      if (!current && !selected && !session && !state.modules.some(m=>m.items.some(done))) {
        info.append(E("small","Рекомендуемый маршрут · Go-бэкенд"),
          E("h1","Начни с первой функции на Go"),
          E("p","Посчитай стоимость билетов в редакторе справа. Параллельно осваивай терминал Linux и Git. Базы данных понадобятся, когда начнёшь сохранять заказы."),
          routing.link("Начать первый урок →",routing.lessonPath(moduleBy("76"),roleBy("backend")),"cta"),
          routing.link("Программа Go-бэкенда","/careers/backend","back"));
      } else info.append(E("small", t.name + "   /   Урок " + lesson.id),
        E("h1",current ? current.title : lesson.title),
        E("p",current ? lesson.title : lesson.summary),
        B(active ? "Вернуться в лабораторию →" : selected ? "Продолжить →" : "Начать урок →",
          () => {
            const target=current || lesson.items.find(t=>!done(t));
            career=roleBy(session?.assessment?.role) || (savedRole?.blocks.some(b=>b[2].includes(Number(lesson.id))) ? savedRole : roleBy(draftStore.getItem("career:"+target?.id))) || null;
            if(active) return active===item ? read($("#read").dataset.mode || "task") : select(active);
            return focusTask ? launch(focusTask) : enterLesson(lesson);
          }, "cta"));
      const art = E("img");
      art.src = "/static/workshop.svg";
      art.alt = "";
      banner.append(info,art);
      campus.append(banner);
    }
    if(!session) campus.append(studyPlan(savedRole || roleBy("backend")));
    campus.append(E("forge-library"));
    return;
  }
  campus.append(
    B("← Все направления", () => catalog(), "back"),
    heading(g.title, g.name, g.description),trackGuide(g),
  );
  if(g.key==="model") campus.append(modelMap());
  const [last, step, tid] = saved(g.key),
    prev = g.ids.includes(last) && moduleBy(last);
  const next =
    (prev && !prev.items.every(done) && prev) ||
    g.ids.map(moduleBy).find((m) => !m.items.every(done));
  if (next)
    campus.append(
      B(
        (prev ? "Продолжить" : "Начать") + " · " + next.title + " →",
        () => {
          scope = g.key;
          if (prev === next && step === 2 && next.items.includes(byID(tid)))
            return launch(
              done(byID(tid)) ? next.items.find((t) => !done(t)) : byID(tid),
            );
          learn(next, prev === next && [1, 3].includes(step) ? step : 0);
        },
        "cta",
      ),
    );
  for (const id of g.ids) {
    const m = moduleBy(id),
      d = E("section", "", "phase"),
      s = E("div","","phaseTitle");
    const txt = E("div");
    txt.append(E("b", m.title), E("span", m.summary));
    s.append(
      E("i", m.id),
      txt,
      E("em", m.items.filter(done).length + " / " + m.items.length),
    );
    d.append(s);
    if (m === next) d.classList.add("focus");
    d.append(routing.link("Открыть урок →",routing.lessonPath(m),"openLesson"));
    for(const t of m.items) d.append(routing.link((done(t) ? "✓  " : "") + t.title,routing.taskPath(t),"bankTask"));
    campus.append(d);
  }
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
  if (t) return launch(t);
  learn(moduleNow, delta < 0 ? 1 : 3);
}
function traceTicket() {
  const d = E("div", "", "experiment"),
    n = E("b", "3"),
    out = E("output"),
    sub = B("−", () => paint(-1)),
    add = B("+", () => paint(1));
  let qty = 3;
  function paint(change) {
    qty += change;
    n.textContent = qty;
    sub.disabled = !qty;
    add.disabled = qty === 9;
    out.textContent = "Cost(80, " + qty + ") → " + 80 * qty + " ₽";
  }
  sub.setAttribute("aria-label", "Убрать билет");
  add.setAttribute("aria-label", "Добавить билет");
  out.setAttribute("aria-live", "polite");
  d.append(E("strong", "Измени число билетов"), sub, n, add, out);
  paint(0);
  return d;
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
function recap(page, m, a, g) {
  const todo = a.filter((t) => !done(t)),
    x = state.school.coaching[m.id] || m.example;
  const block=careerBlock(m);
  const sequence=block ? blockModules(block).map(x=>x.id) : g.ids;
  const next=sequence[sequence.indexOf(m.id)+1];
  page.append(
    E(
      "h2",
      state.reading
        ? "Задания урока"
        : todo.length
          ? "Осталось закрепить"
          : "Практика пройдена",
    ),
    E(
      "p",
      state.reading
        ? "Автоматическая проверка доступна на сайте с Docker."
        : "Зачтено " + (a.length - todo.length) + " из " + a.length + ".",
    ),
  );
  for (const t of a)
    page.append(
      B((done(t) ? "✓  " : "○  ") + t.title, () => launch(t), "bankTask"),
    );
  page.append(E("h2", "Объясни своими словами"), E("p", x.question));
  const own = E("textarea");
  own.placeholder =
    "Сначала запиши свой ответ. По какому примеру ты бы его проверил?";
  own.setAttribute("aria-label", "Мой ответ");
  own.value = draftStore.getItem("recall:" + m.id) || "";
  own.oninput = () => draftStore.setItem("recall:" + m.id, own.value);
  page.append(own, E("small", "Заметка остаётся в этом браузере"));
  const compare=B("Сравнить с разбором",()=>{
    compare.replaceWith(E("h3","Разбор"),E("p",x.answer));
  },"thinkAction");
  const sync=()=>{compare.disabled=!own.value.trim();};
  own.addEventListener("input",sync);
  sync();
  page.append(compare);
  if (todo.length && !state.reading)
    page.append(B("Продолжить практику →", () => launch(todo[0]), "cta"));
  const following=block && career.blocks[career.blocks.indexOf(block)+1];
  const destination = next ? moduleBy(next) : following ? blockModules(following)[0] : null;
  if(block && !next && following) page.append(B("Программа и экзамен блока",returnToOutline,"back"));
  if (destination)
    page.append(E("p", "Дальше · " + destination.summary, "upNext"));
  page.append(
    B(
      destination ? "Дальше · " + destination.title + " →" : block ? "К экзамену блока" : "К направлению",
      () => destination ? enterLesson(destination) : returnToOutline(),
      todo.length && !state.reading ? "back" : "cta",
    ),
  );
}

// Both the reading edition and the live classroom use the same lesson.
function lessonBody(root, m) {
  const x = m.example;
  const intro = prediction(m.intro);
  const terms=[...intro.querySelectorAll(".concept")];
  const reasoning=intro.querySelector(".reasoning");
  reasoning.remove();
  for(const term of terms)term.remove();
  const deps=session?[]:missing(m);
  const section=(title,...nodes)=>{
    const part=E("section","","lessonSectionBlock");
    part.append(E("h3",title),...nodes);
    return part;
  };

  intro.querySelector("p").classList.add("goal");
  root.append(intro);
  if(m.id==="32") root.append(section("Зачем ставить Nginx перед приложением",E("p","Nginx принимает запрос клиента и может ответить файлом или передать запрос дальше, например в Go-сервис. Во втором случае он работает как обратный прокси. Если запрос напрямую проходит, а через Nginx возвращает 404, сравни путь, который отправил клиент, с путём, который увидел обработчик.")));
  if(m.id==="59") root.append(section("Зачем нужен Kubernetes",E("p","Когда копий сервиса несколько, приходится заменять упавшие экземпляры и обновлять их по очереди. В Kubernetes ты описываешь желаемое состояние. Pod объединяет один или несколько контейнеров, Deployment управляет развёртыванием и заменой копий, Service даёт им общий адрес. Начни с описания в YAML.")));
  if(m.id==="72") root.append(section("Что меняется в кластере",E("p","Здесь kind запускает локальный Kubernetes в Docker. Принятый манифест ещё не означает, что приложение отвечает. Проверь состояние Pod, события запуска и доступность через Service. Для этой лаборатории используй отдельную учебную виртуальную машину.")));
  if(m.id==="76") root.append(traceTicket());
  root.append(reasoning);
  const explain = position => {
    for(const [title,body,sample,walk,after] of m.guide||[]){
      if(position!==after)continue;
      root.append(E("h3",title,"lessonSection"),E("p",body));
      if(sample)root.append(E("pre",sample,sample.startsWith("$ ")?"transcript":""));
      if(walk)root.append(E("p",walk));
    }
  };
  explain(0);
  algorithmLab(root,m.id);
  if(m.algorithmReason) root.append(section(m.algorithmReason[0],E("p",m.algorithmReason[1])));
  if(m.id === "81") root.append(hostDiagram());
  if(["85","86"].includes(m.id)) root.append(loadExperiment(m.id));
  if(m.id==="102") root.append(queryDemo());
  if(m.id==="91") root.append(metricDemo());
  if(m.id==="93") root.append(frameDemo());
  if(m.id==="94") root.append(snapshotDemo());
  if(m.id==="96") root.append(sagaDemo());
  const parts = m.theory.split("\n\n");
  const example = [E("pre",x.code), E("p",x.why)];
  if (Number(m.id) <= 16 || ["115","117","119","120","98","99","100","101","104"].includes(m.id)) example[0].dataset.commands = "true";
  if (m.algorithmSections) {
    m.algorithmSections.forEach(([heading,body],index)=>{
      root.append(E("h2",heading),E("p",body));
      if(index===1) root.append(...example);
      explain(index+1);
    });
  } else if (m.readingSections) {
    m.readingSections.forEach(([heading,body,commands],index)=>{
      root.append(E("h2",heading),E("p",body));
      if(commands) root.append(E("pre",commands,"transcript"));
      if(index===0) root.append(lessonExperiment(m));
      if(index===1) root.append(...example);
      explain(index+1);
    });
  } else if (m.chapters) {
    root.append(...terms);
    for(const [i,chapter] of m.chapters.entries()){
      root.append(E("h2",chapter.title));
      for(const text of chapter.blocks) {
        const transcript=text.startsWith("$ ");
        root.append(transcript||text.startsWith("    ")?E("pre",text.replace(/^    /gm,""),transcript?"transcript":""):E("p",text));
      }
      if(m.id==="09" && i===2) root.append(indexExperiment());
    }
    root.append(E("h3",x.name),...example);
  } else {
    root.append(E("h2",m.id==="76"?"Как прочитать функцию":x.name),E("p",parts[0]));
    for(let i=0;i<parts.length;i++){
      if(i>0) {
        const heading=m.headings?.[i-2];
        if(heading)root.append(E("h3",heading,"lessonSection"));
        root.append(E("p",parts[i]));
      }
      if(terms[i])root.append(terms[i]);
      const exampleAt = {"77":2, "79":3, "36":2}[m.id] || 1;
      if(i+1===exampleAt) root.append(...example);
      explain(i+1);
      const experimentAt = {"04":1,"08":3,12:3,13:2,15:3,36:2,37:1,39:3,54:2,55:2,66:4,80:2,59:3,72:3}[m.id] || 1;
      if(serviceModels[m.id] && i+1===Math.min(experimentAt,parts.length)) root.append(lessonExperiment(m));
      const model=goExamples[m.id];
      if(model?.after===i+1)root.append(goExamplePanel(model));
    }
    root.append(...terms.slice(parts.length));
  }

  const topics=[...root.querySelectorAll("h2,h3.lessonSection")].filter(h=>!intro.contains(h));
  if(topics.length>=4){
    const outline=E("div","","readingOutline");
    outline.append(E("small","В этом уроке"));
    for(const heading of topics){
      const link=B(heading.textContent,()=>{
        heading.tabIndex=-1;
        heading.focus({preventScroll:true});
        heading.scrollIntoView({block:"start"});
      });
      outline.append(link);
    }
    intro.after(outline);
  }
  if(m.reasonCheck){
    const c=m.reasonCheck;
    root.append(section("Проверка рассуждения",E("p",c.question),
      E("small","Назови правило, пройди пример по шагам и укажи, когда правило перестаёт работать."),
      B("Сверить объяснение",ev=>ev.currentTarget.replaceWith(E("p",c.answer)),"thinkAction")));
  }
  if(m.caseStudy) {
    const c=m.caseStudy;
    const story=E("section","","caseStudy");
    story.append(E("small","СИТУАЦИЯ ИЗ ПРАКТИКИ"),E("h2",c.title),
      E("p",c.prompt),B("Сверить рассуждение",ev=>{
        ev.currentTarget.replaceWith(E("p",c.explanation,"explanation"));
      },"thinkAction"));
    root.append(story);
  }
  const coach = state.school.coaching[m.id];
  if(coach && x.question!==coach.question)root.append(section(x.question,
    B("Сверить ответ",ev=>ev.currentTarget.replaceWith(E("p",x.answer)),"thinkAction")));
  if(coach) root.append(section(coach.title, E("p",coach.intro), E("pre",coach.code), E("p",coach.why)));
  if(deps.length) root.append(section("Связанные темы",...deps.map(pre =>
    B(trackFor(pre).name+" / "+pre.title+" →",()=>learn(pre),"topicLink"))));
  if(m.links.length) root.append(section("Документация", ...m.links.map(url=>{
    const a=E("a", new URL(url).hostname + " / " + url.split("/").filter(Boolean).pop(),"reference");
    a.href=url;
    a.target="_blank";
    a.rel="noopener noreferrer";
    return a;
  })));

}

// Both panes stay mounted while resizing, so xterm retains its session.
const divider = $("#divider");
function resizeLesson(percent, remember = true) {
  const value = Math.max(32, Math.min(63, Math.round(percent)));
  $("main").style.setProperty("--lesson-share", value + "%");
  divider.setAttribute("aria-valuenow", String(value));
  if (remember) draftStore.setItem("forge:split", String(value));
}
divider.setAttribute("aria-valuemin","32");
divider.setAttribute("aria-valuemax","63");
resizeLesson(Number(draftStore.getItem("forge:split")) || 45, false);
divider.onpointerdown = e => {
  if (e.button !== 0) return;
  divider.setPointerCapture(e.pointerId);
  divider.classList.add("dragging");
};
divider.onpointermove = e => {
  if (!divider.hasPointerCapture(e.pointerId)) return;
  const box = $("main").getBoundingClientRect();
  resizeLesson(100 * (e.clientX - box.left - 19) / (box.width - 24), false);
};
divider.onlostpointercapture = () => {
  divider.classList.remove("dragging");
  resizeLesson(Number(divider.getAttribute("aria-valuenow")));
};
divider.ondblclick = () => resizeLesson(45);
divider.onkeydown = e => {
  if (!["ArrowLeft","ArrowRight","Home","End","Enter"].includes(e.key)) return;
  e.preventDefault();
  const old = Number(divider.getAttribute("aria-valuenow"));
  resizeLesson({ArrowLeft:old-3,ArrowRight:old+3,Home:32,End:63,Enter:45}[e.key]);
};

const introductions = {
  systems:["Куда ушла секунда?","Сервис отвечал целую секунду. Процессор работал всего 50 миллисекунд. Как узнать, куда ушло остальное время? Начни после функций, срезов и обработки ошибок в Go. Разбери, как программа читает данные и хранит их в памяти. Перед планировщиком пройди горутины и каналы. В конце сравни время ожидания и время вычислений на одном запросе."],
  go:["Что делает программа","Покупатель выбрал три билета. Серверу нужно посчитать сумму, проверить скидку и вернуть результат. Начнём с одной функции — именованного фрагмента программы, которому можно передать данные и получить ответ. Позже вызовем такую функцию из обработчика запроса."],
  linux:["Где работает сервис","Программа читает настройки из файлов и пишет сообщения в журнал. На сервере часто доступен только терминал. В нём ты вводишь текст, а оболочка Bash выполняет команды. Для начала выясни, в какой папке ты находишься и что в ней лежит."],
  data:["Как вернуть заказ после перезапуска","Память процесса исчезнет при остановке. PostgreSQL хранит данные в связанных таблицах на диске. SQL — язык запросов к этим таблицам. Сначала научимся выбирать нужные строки, затем разберёмся, как менять их, когда с одним заказом работают двое."],
  model:["Какие данные считать допустимыми","Два билета с разными номерами могут указывать на одно кресло. Чтобы заметить ошибку до продажи, сформулируй правило и придумай две строки, которые вместе его нарушают. Так станет понятно, какие поля база должна проверять вместе."],
  analytics:["Почему цифры расходятся","Один клиент трижды открыл корзину и оформил один заказ. Получилась одна покупка на три открытия или один покупатель из одного? Прежде чем писать SQL, реши, кого считаешь и за какой период."],
  containers:["Зачем упаковывать приложение","На ноутбуке программа работает, а на сервере ей не хватает библиотеки. В Docker можно собрать образ — шаблон с программой и её зависимостями. Контейнер — запущенный из образа экземпляр с собственным окружением. Начни с одного процесса, затем проверь, что останется от данных после его замены."],
  algo:["Как выбрать способ хранения","Чтобы найти один заказ, можно просмотреть список целиком или заранее составить указатель по номеру. Второй способ требует памяти, зато экономит время при повторном поиске. Будем считать, как растёт число действий при увеличении входных данных."],
  web:["Как запрос доходит до кода","Браузер должен найти адрес сервера, установить соединение и запросить страницу. HTTP задаёт правила обмена запросами и ответами. Если страница не открывается, сначала выясни, дошёл ли запрос до приложения."],
  reliability:["Сколько ждать ответ","Если банк замолчал, каждый ожидающий заказ всё ещё занимает ресурсы сервера. Научимся ограничивать время ожидания и отличать безопасный повтор от риска списать деньги дважды. Здесь пригодятся функции и горутины Go."],
  design:["Где должно жить правило","Заказы приходят с сайта и из очереди. Если проверку остатка написать только в обработчике сайта, второй путь её обойдёт. Выделим общее правило и проверим его отдельно от сети и базы."],
  events:["Когда работу можно отложить","Покупатель уже оплатил заказ, а почта временно недоступна. Сообщение о покупке можно оставить у посредника — брокера. Другой процесс заберёт его и отправит чек. Разберём, когда сообщение может прийти повторно и как не превратить это в повторную покупку."],
  ops:["Что проверять на дежурстве","После обновления сервер отвечает, но у покупателей пустая витрина. Выбери одно действие покупателя и проверь его до и после исправления. Затем разберись, какой сигнал помог бы заметить проблему раньше."],
  git:["Почему одного сохранения мало","В одном файле ты исправил расчёт цены и начал менять скидки. Выпустить нужно только исправление. Git хранит историю проекта. В индекс ты отбираешь правки, а коммит фиксирует подготовленное состояние. Научимся отделять готовое изменение от черновика."],
  python:["Когда пригодится FastAPI","Если команда пишет сервисы на Python, FastAPI помогает связать адрес и метод HTTP с функцией и проверить входные данные. Сначала освой вычисления и коллекции самого языка. Для маршрута Go этот раздел можно пропустить."]
};
function trackGuide(track,inline=false) {
  const [title,why]=introductions[track.key] || [track.title,track.description];
  const box=E("section","",inline?"topicIntro":"guide");
  box.append(E("h2",title),E("p",why));
  return box;
}
