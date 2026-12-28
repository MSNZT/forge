"use strict";
const campus = $("#campus"),
  E = element,
  B = button;
let tracks, scope;
const tasksFor = m => m.items;
const locate = (t) => state.modules.find((m) => m.items.includes(t));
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
    JSON.stringify([m.id, step, step === 2 ? item?.id : null]),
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
  const resume = byID(data.current || session?.ids[session.pos]);
  if (resume) {
    career=roleBy(session?.assessment?.role || draftStore.getItem("career:"+resume.id)) || null;
    useBank(resume);
    select(resume, !!data.current);
  } else catalog();
}
function lessonLink(m, key, ok, active = false) {
  const b = B(
    "",
    () => {
      scope = key;
      learn(m, 0);
    },
    "lessonLink",
  );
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
  if (!g) {
    const input = E("input");
    input.placeholder = "Найти урок или задачу";
    input.type = "search";
    input.setAttribute("aria-label", input.placeholder);
    const grid = E("div", "", "trackGrid"),
      results = E("div", "", "results");
    for (const t of tracks) {
      const tasks = t.ids.flatMap(moduleByItems);
      const n = tasks.filter(done).length;
      const card = B("", () => catalog(t.key), "trackCard");
      const badge = E("b", {
        go:"Go",linux:">_",data:"SQL",containers:"◫",algo:"[ ]",web:"//",
        design:"↳",model:"ER",analytics:"%",reliability:"↻",events:"⇄",ops:"↗",git:"±",python:"Py"
      }[t.key], "badge " + t.key);
      const title = E("div","","cardTitle");
      title.append(badge,E("h2", t.name),E("i","→"));
      const counts = E("div","","counts");
      counts.append(E("span", "Уроки · " + t.ids.length));
      if (!state.reading) counts.append(E("span", n + " / " + tasks.length + " заданий"));
      else counts.append(E("span", "Задания · " + tasks.length));
      card.append(title,E("p",t.description),counts);
      if (!state.reading) {
        const meter = E("progress");
        meter.max = tasks.length;
        meter.value = n;
        meter.setAttribute("aria-label",t.name);
        card.append(meter);
      }
      grid.append(card);
    }
    input.oninput = () => {
      const q = input.value.trim().toLowerCase();
      grid.hidden = !!q;
      results.replaceChildren();
      if (!q) return;
      for (const m of state.modules) {
        const hits = m.items.filter((t) => t.title.toLowerCase().includes(q));
        if (!hits.length && !m.title.toLowerCase().includes(q) && q !== m.id)
          continue;
        results.append(lessonLink(m, trackFor(m).key, m.items.every(done)));
        for (const t of hits)
          results.append(
            B(
              t.title,
              () => {
                useBank(t);
                launch(t);
              },
              "hit",
            ),
          );
      }
      if (!results.children.length)
        results.append(E("p", "Совпадений нет. Попробуй другое название."));
    };
    const lastTrack = tracks.find(t => t.key === draftStore.getItem("campusLab")) || tracks[0];
    const [lastLesson,lastMode,lastTask] = saved(lastTrack.key);
    const selected = lastTrack.ids.includes(lastLesson) && moduleBy(lastLesson);
    const start = selected && !selected.items.every(done) ? selected :
        lastTrack.ids.map(moduleBy).find(m => !m.items.every(done));
    const focusTask = selected === start && start && lastMode === 2 &&
      start.items.includes(byID(lastTask)) && !done(byID(lastTask)) ? byID(lastTask) : null;
    const active = run ? item : null;
    const current = active || focusTask;
    const lesson = current ? locate(current) : start;
    if (lesson) {
      const banner = E("section","","resumeCard");
      const info = E("div");
      const t = trackFor(lesson);
      info.append(E("small", t.name + "   /   Урок " + (t.ids.indexOf(lesson.id)+1)),
        E("h1",current ? current.title : lesson.title),
        E("p",current ? lesson.title : lesson.summary),
        B(active ? "Вернуться в лабораторию →" : selected ? "Продолжить →" : "Начать урок →",
          () => {
            const target=current || lesson.items.find(t=>!done(t));
            career=roleBy(session?.assessment?.role || draftStore.getItem("career:"+target?.id)) || null;
            if(active) return read($("#read").dataset.mode || "task");
            return focusTask ? launch(focusTask) : enterLesson(lesson);
          }, "cta"));
      const art = E("img");
      art.src = "/static/workshop.svg";
      art.alt = "";
      banner.append(info,art);
      campus.append(banner);
    }
    const row = E("div","","sectionTitle");
    row.append(E("h2","Направления"),input);
    campus.append(row, results, grid);
    return;
  }
  campus.append(
    B("← Все направления", () => catalog(), "back"),
    heading(g.title, g.name, g.description),
  );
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
      d = E("details", "", "phase"),
      s = E("summary");
    const txt = E("div");
    txt.append(E("b", m.title), E("span", m.summary));
    s.append(
      E("i", String(g.ids.indexOf(id) + 1)),
      txt,
      E("em", m.items.filter(done).length + " / " + m.items.length),
    );
    d.append(s);
    if (m === next) d.classList.add("focus");
    d.append(
      B(
        "Открыть урок →",
        () => {
          scope = g.key;
          learn(m, 0);
        },
        "openLesson",
      ),
    );
    m.items.forEach((t) =>
      d.append(
        B(
          (done(t) ? "✓  " : "") + t.title,
          () => {
            scope = g.key;
            launch(t);
          },
          "bankTask",
        ),
      ),
    );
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
  await launch(target);
  if (!session && item === target) read(step === 3 ? "recap" : "theory");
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
  const d = E("details");
  d.append(E("summary", "Сверить своё объяснение"), E("p", x.answer));
  page.append(d);
  if (todo.length && !state.reading)
    page.append(B("Продолжить практику →", () => launch(todo[0]), "cta"));
  const destination = next ? moduleBy(next) : null;
  if (destination)
    page.append(E("p", "Дальше · " + destination.summary, "upNext"));
  page.append(
    B(
      next ? "Дальше · " + destination.title + " →" : block ? "К экзамену блока" : "К направлению",
      () => next ? enterLesson(destination) : returnToOutline(),
      todo.length && !state.reading ? "back" : "cta",
    ),
  );
}

// Both the reading edition and the live classroom use the same lesson.
function lessonBody(root, m) {
  const x = m.example;
  const intro = prediction(m.intro);
  const quiz = intro.querySelector(".quiz");
  const key = "prediction:" + m.id;
  const options = quiz.querySelectorAll("button");
  const old = draftStore.getItem(key);
  if (old !== null) options[Number(old)]?.click();
  options.forEach((b,i) => b.addEventListener("click", () => draftStore.setItem(key,String(i))));
  const fold = (label,...children) => {
    const d = E("details");
    d.append(E("summary",label),...children);
    return d;
  };
  const terms = [...intro.querySelectorAll("details")];
  intro.querySelector("h3")?.remove();
  quiz.remove();
  for (const d of terms) d.remove();
  const deps = session ? [] : missing(m);
  if (deps.length) {
    root.append(fold("Пригодятся темы · " + deps.length, ...deps.map(pre =>
      B(trackFor(pre).name + " / " + pre.title + " →", () => learn(pre), "topicLink"))));
  }
  intro.querySelector("p").classList.add("goal");
  const b=careerBlock(m);
  const brief=b && draftStore.getItem("format:"+blockKey(career,b))==="brief";
  if(brief) {
    root.append(E("p",m.summary,"goal"),fold("Вводный пример",intro));
  } else root.append(intro);
  if(terms.length) root.append(fold("Словарь урока",...terms));
  if(m.id === "76" && !brief) root.append(traceTicket());
  if(m.id === "81") root.append(hostDiagram());
  if(["85","86"].includes(m.id)) root.append(loadExperiment(m.id));
  if(m.id==="102") root.append(queryDemo());
  if(m.id==="91") root.append(metricDemo());
  if(m.id==="93") root.append(frameDemo());
  if(m.id==="94") root.append(snapshotDemo());
  if(m.id==="96") root.append(sagaDemo());
  const parts = m.theory.split("\n\n");
  const example = [E("pre",x.code), E("p",x.why)];
  if (Number(m.id) <= 16 || ["98","99","100","101"].includes(m.id)) example[0].dataset.commands = "true";
  if (m.id === "01") {
    root.append(E("h2","Как записать ответ в файл"), E("pre","$ echo hello > greeting.txt\n$ cat greeting.txt\nhello","transcript"), E("p",parts[0]),
      fold("Папки и пути",E("p",parts[1]),E("p",parts[2])),
      fold("Если команда ничего не вывела",E("p",parts[3])),
      fold(x.name,...example));
  } else {
    root.append(E("h2",m.id === "76" ? "Как прочитать функцию" : x.name),
      E("p",parts[0]),...example);
    if(parts.length > 1) root.append(E("p",parts[1]));
    const further=[];
    for (const [i,paragraph] of parts.slice(2).entries()) {
      const heading=m.headings?.[i];
      if(heading) further.push(E("h3",heading,"lessonSection"));
      further.push(E("p",paragraph));
    }
    if (further.length) {
      if(brief) root.append(fold("Подробный разбор", ...further));
      else root.append(...further);
    }
  }
  root.append(brief ? fold("Самопроверка",quiz) : quiz,fold(x.question,E("p",x.answer)));
  if(m.caseStudy) {
    const c=m.caseStudy;
    const story=E("section","","caseStudy");
    story.append(E("small","СИТУАЦИЯ ИЗ ПРАКТИКИ"),E("h2",c.title),
      E("p",c.prompt),fold("Показать ход решения", E("p",c.explanation)));
    root.append(brief ? fold("Разобрать ситуацию",story) : story);
  }
  const coach = state.school.coaching[m.id];
  if(coach) root.append(fold("Ещё пример · " + coach.title, E("p",coach.intro), E("pre",coach.code), E("p",coach.why)));
  if(m.links.length) root.append(fold("Документация", ...m.links.map(url=>{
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
