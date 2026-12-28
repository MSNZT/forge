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
  $("#topics").classList.add("current");
  closeDrawer();
}
function workspace(mode) {
  document.body.classList.remove("portal");
  closeDrawer();
  $("#topics").classList.remove("current");
  if (!session) {
    draftStore.setItem("campusLab", scope);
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
  const resume = byID(data.current || session?.ids[session.pos]);
  if (resume) {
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
  openPage("tracks");
  const g = tracks.find((t) => t.key === key);
  if (!g) {
    campus.append(
      heading(
        "FORGE",
        "Направления",
        "С нуля начни с Go или Linux. В каждом направлении свой порядок уроков и прогресс.",
      ),
    );
    const input = E("input");
    input.placeholder = "Найти урок или задачу";
    input.type = "search";
    input.setAttribute("aria-label", input.placeholder);
    const grid = E("div", "", "trackGrid"),
      results = E("div", "", "results");
    for (const [i, t] of tracks.entries()) {
      const card = B("", () => catalog(t.key), "trackCard");
      card.append(
        E("small", String(i + 1).padStart(2, "0") + "  /  " + t.title),
        E("h2", t.name + "  ↗"),
        E("p", t.description),
        E("span", state.reading ? "Уроков · " + t.ids.length :
          "Задания · " + t.ids.flatMap(moduleByItems).filter(done).length + " / " + t.ids.flatMap(moduleByItems).length),
      );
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
    if (start) campus.append(B((selected ? "Продолжить" : "Начать") + " · " + lastTrack.name + " / " + start.title + " →", () => selected === start && lastMode === 2 && start.items.includes(byID(lastTask)) && !done(byID(lastTask)) ? launch(byID(lastTask)) : learn(start), "cta"));
    campus.append(input, results, grid);
    return;
  }
  campus.append(
    B("← Все направления", () => catalog(), "back"),
    heading(g.name, g.title, g.description),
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
  const next = g.ids[g.ids.indexOf(m.id) + 1];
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
      next ? "Дальше · " + destination.title + " →" : "К направлению",
      () => (next ? learn(destination, 0) : catalog(g.key)),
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
  root.append(intro);
  if(m.id === "76") root.append(traceTicket());
  const parts = m.theory.split("\n\n");
  const example = [E("pre",x.code), E("p",x.why)];
  if (m.id === "01") {
    root.append(E("h2","Как записать ответ в файл"), E("pre","$ echo hello > greeting.txt\n$ cat greeting.txt\nhello","transcript"), E("p",parts[0]),
      fold("Папки и пути",E("p",parts[1]),E("p",parts[2])),
      fold("Если команда ничего не вывела",E("p",parts[3])),
      fold(x.name,...example));
  } else {
    root.append(E("h2",m.id === "76" ? "Как прочитать функцию" : x.name),
      E("p",parts[0]),...example);
    if(parts.length > 1) root.append(E("p",parts[1]));
    if(parts.length > 2) root.append(fold("Подробнее · " + m.title,
      ...parts.slice(2).map(p=>E("p",p))));
  }
  root.append(quiz,fold(x.question,E("p",x.answer)));
  const coach = state.school.coaching[m.id];
  if(coach) root.append(fold("Ещё пример · " + coach.title, E("p",coach.intro), E("pre",coach.code), E("p",coach.why)));
  if(terms.length) root.append(fold("Словарь урока",...terms));
  if(m.links.length) root.append(fold("Документация", ...m.links.map(url=>{
    const a=E("a", new URL(url).hostname + " / " + url.split("/").filter(Boolean).pop(),"reference");
    a.href=url;
    a.target="_blank";
    a.rel="noopener noreferrer";
    return a;
  })));
  root.append(B("К заданию · " + item.title + " →",()=>read(),"lessonAction"));
}
