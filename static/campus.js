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
      } else info.append(E("small", t.name),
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
  const syllabus = E("div","","syllabus");
  for (const id of g.ids) {
    const m=moduleBy(id), count=m.items.filter(done).length;
    const card=E("article","",m===next?"syllabusLesson currentUnit":"syllabusLesson");
    const header=routing.link("",routing.lessonPath(m),"unitHead");
    const label=E("div");
    label.append(E("h2",m.title),E("p",m.summary));
    const stat=E("span",count+" / "+m.items.length,"unitStat");
    stat.setAttribute("aria-label","Решено "+count+" из "+m.items.length);
    header.append(label,stat);
    const list=E("ul","","unitTasks");
    for (const task of m.items) {
      const row=E("li"), link=routing.link("",routing.taskPath(task),"unitTask");
      const status=E("span",done(task)?"✓":"","unitMark");
      status.setAttribute("aria-label",done(task)?"Решено":"Не решено");
      link.append(status,E("span",task.title));
      row.append(link);
      list.append(row);
    }
    const bar=E("div","","unitActions");
    bar.append(routing.link("Теория →",routing.lessonPath(m),"unitTheory"),E("span","Практика"));
    card.append(header,bar,list);
    syllabus.append(card);
  }
  campus.append(syllabus);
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
  if (m.opening) {
    const experiments=m.id==="69" ? {
      3:goRuntimeLab.scheduler, 6:goRuntimeLab.garbage, 7:goRuntimeLab.budget
    } : undefined;
    root.append(lessonOpening(m.opening,experiments));
  }

  const explain = position => {
    if(m.traceAfter===position){
      algorithmLab(root,m.id);
      if(m.algorithmReason) root.append(section(m.algorithmReason[0],E("p",m.algorithmReason[1])));
    }
    dataExample(root,m.id,position);
    if(m.id==="146" && position===8) root.append(gitIntegrationDemo());
    if(m.id==="58" && position===2) root.append(percentileDemo());
    if(m.id==="145" && position===3) root.append(checkoutAlertDemo());
    if(["85","86"].includes(m.id) && position===1) root.append(loadExperiment(m.id));
    if(m.id==="96" && position===3) root.append(sagaDemo());
    if((m.id==="64" && position===5) || (m.id==="65" && position===3)) root.append(brokerDemo(m.id));
    if(m.id==="87" && position===4) root.append(shutdownDemo());
    if(m.id==="97" && position===3) root.append(outboxDemo());
    if(m.id==="75" && position===5) root.append(accessDemo());
    if(m.id==="42" && position===2) root.append(searchCostDemo());
    if(m.id==="91" && position===2) root.append(metricDemo());
    if(m.id==="92" && position===4) root.append(cohortDemo());
    if(m.id==="21" && position===7) rankingDemo(root);
    for(const [title,body,sample,walk,after] of m.guide||[]){
      if(position!==after)continue;
      root.append(E("h3",title,"exampleCaption"),E("p",body));
      if(sample)root.append(E("pre",sample,sample.startsWith("$ ")?"transcript":""));
      if(walk)root.append(E("p",walk));
    }
  };
  explain(0);
  if(m.id === "81") root.append(hostDiagram());
  if(m.id==="93") root.append(frameDemo());
  if(m.id==="94") root.append(snapshotDemo());
  const parts = m.theory.split("\n\n");
  const example = [E("pre",x.code), E("p",x.why)];
  if (Number(m.id) <= 16 || ["18","33","61","63","67","72","74","115","117","118","119","120","98","99","100","101","104"].includes(m.id)) example[0].dataset.commands = "true";
  if (m.algorithmSections) {
    m.algorithmSections.forEach(([heading,body],index)=>{
      root.append(E("h2",heading),E("p",body));
      if(index+1===m.exampleAfter) root.append(...example);
      explain(index+1);
    });
  } else if (m.readingSections) {
    const visual={
      121:[12,goRuntimeLab.pages], 125:[12,goRuntimeLab.slots],
      126:[8,goRuntimeLab.ack], 127:[11,goRuntimeLab.prune]
    }[m.id];
    m.readingSections.forEach(([heading,body,commands],index)=>{
      root.append(E("h2",heading),E("p",body));
      if(commands) root.append(E("pre",commands,"transcript"));
      if(index+1===(m.trace?.after ?? 1)) root.append(lessonExperiment(m));
      if(index+1===(m.trace?.exampleAfter ?? 2)) root.append(...example);
      explain(index+1);
      if(visual && index+1===visual[0]) root.append(visual[1]());
    });
  } else if (m.chapters) {
    root.append(...terms);
    for(const [i,chapter] of m.chapters.entries()){
      root.append(E("h2",chapter.title));
      for(const text of chapter.blocks) {
        const transcript=text.startsWith("$ ");
        root.append(transcript||text.startsWith("    ")?E("pre",text.replace(/^    /gm,""),transcript?"transcript":""):E("p",text));
      }
      if(m.id==="01" && chapter.title==="Перезапись и добавление строк") root.append(lessonExperiment(m));
      if(m.id==="09" && i===2) root.append(indexExperiment());
      if(m.id==="09" && i===4) dataExample(root,m.id,5);
    }
    root.append(E("h3",x.name),...example);
  } else {
    for(let i=0;i<parts.length;i++){
      const heading=m.headings?.[i];
      if(heading) root.append(E("h2",heading,"lessonSection"));
      root.append(E("p",parts[i]));
      if(terms[i])root.append(terms[i]);
      const exampleAt = m.exampleAfter || {
        91:2, 92:3, 21:5, 22:5, 52:4, 102:4, 103:3, 10:2, 12:2, 13:2, 14:2, 15:2, 16:2, 18:3, 19:3, 23:2, 24:2, 25:3, 26:2, 27:2, 28:4,
        29:2, 33:7, 35:8, 36:8, 37:3, 83:8, 84:3, 69:7, 38:12, 73:5, 39:4, 40:5, 41:6, 70:5, 60:5, 55:2, 56:2,
        57:2, 58:3, 59:2, 63:3, 65:4, 66:2, 67:2, 68:2, 71:3, 72:2, 74:2, 77:3, 78:7, 79:5, 88:6, 34:4, 81:2, 82:2,
        85:4, 86:2, 87:2, 93:3, 95:3, 96:3, 97:2, 98:8, 99:2, 104:5
      }[m.id] || 1;
      if(i+1===exampleAt) root.append(...example);
      if(m.id==="76" && i===1) root.append(traceTicket());
      if(m.id==="36" && i===3) root.append(goRuntimeLab.channel());
      explain(i+1);
      if(m.id==="94" && i===3) root.append(saleRace());
      if(m.id==="98" && i===3) root.append(cacheCostDemo());
      if(m.id==="102" && i===2) root.append(queryDemo());
      if(m.id==="103" && i===4) root.append(joinDemo());
      if(m.id==="32" && i===1) root.append(routeExperiment());
      const experimentAt = {"02":3,"03":1,"04":2,"05":5,"06":4,"07":2,17:6,10:3,38:6,73:3,98:12,101:3,"08":7,12:3,13:2,15:3,36:8,37:8,39:10,54:2,55:2,66:4,80:2,59:4,72:3}[m.id] || 1;
      if(serviceModels[m.id] && i+1===Math.min(experimentAt,parts.length)) root.append(lessonExperiment(m));
      const model=goExamples[m.id];
      if(model?.after===i+1)root.append(goExamplePanel(model));
    }
    root.append(...terms.slice(parts.length));
  }

  if(m.application) root.append(section(m.application[0],E("p",m.application[1])));
  root.append(intro,reasoning);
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
    const label = url === "https://go.dev/tour/basics/4" ? "Функции в интерактивном учебнике Go" :
      new URL(url).hostname + " / " + url.split("/").filter(Boolean).pop();
    const a=E("a",label,"reference");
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
  python:["Python и FastAPI","FastAPI связывает HTTP-маршруты с функциями Python и использует описания типов для проверки входных данных. До первого обработчика изучи функции, коллекции и исключения. Для основного маршрута Go этот раздел необязателен."]
};
function trackGuide(track,inline=false) {
  const [title,why]=introductions[track.key] || [track.title,track.description];
  const box=E("section","",inline?"topicIntro":"guide");
  box.append(E("h2",title),E("p",why));
  return box;
}
