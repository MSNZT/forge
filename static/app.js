"use strict";
const $ = (q) => document.querySelector(q);
const element = (tag, text, cls = "") => {
  const e = document.createElement(tag);
  e.className = cls;
  e.textContent = text;
  return e;
};
const button = (text, fn, cls) => {
  let b = element("button", text, cls);
  b.onclick = fn;
  return b;
};
// Blocked storage and quota failures should not make a lesson inaccessible.
function safeStorage(name) {
  const changes = new Map();
  function warn() {
    if (!$("#storageWarning")) {
      const e = element(
        "div",
        "Браузер ограничил хранение данных. Часть изменений останется только до закрытия страницы. Скачай важный код перед выходом.",
      );
      e.id = "storageWarning";
      e.setAttribute("role", "status");
      document.body.prepend(e);
    }
  }
  function write(key, value) {
    try {
      if (value === null) window[name].removeItem(key);
      else window[name].setItem(key, value);
      changes.delete(key);
    } catch {
      changes.set(key, value);
      warn();
    }
  }
  return {
    getItem(key) {
      if (changes.has(key)) return changes.get(key);
      try {
        return window[name].getItem(key);
      } catch {
        warn();
        return null;
      }
    },
    setItem: (k, v) => write(k, String(v)),
    removeItem: (k) => write(k, null),
  };
}
const draftStore = safeStorage("localStorage"),
  roundStore = safeStorage("sessionStorage");
let state,
  all,
  moduleNow,
  item,
  expanded,
  ws,
  run,
  dashboard = null,
  fileRevision = "",
  passedRun = null,
  busy = false;
let term = new Terminal({
  cursorBlink: true,
  fontSize: 14,
  fontFamily: "Menlo,Consolas,monospace",
  lineHeight: 1.26,
  scrollback: 4000,
  theme: { background: "#121926", foreground: "#e7edf7", cursor: "#91acf9" },
});
const fit = new FitAddon.FitAddon();
term.loadAddon(fit);
term.open($("#terminal"));
function send(data) {
  if (ws?.readyState === 1) ws.send(JSON.stringify(data));
}
function size() {
  if (!$("#terminal").clientWidth || !$("#terminal").clientHeight) return;
  fit.fit();
  send({ cols: term.cols, rows: term.rows });
}
new ResizeObserver(size).observe($("#terminal"));
term.onData((input) => {
  passedRun = null;
  for (let i = 0; i < input.length;) {
    let end = Math.min(i + 4096, input.length);
    if (
      end < input.length &&
      input.charCodeAt(end - 1) >= 0xd800 &&
      input.charCodeAt(end - 1) <= 0xdbff
    )
      end--;
    send({ input: input.slice(i, end) });
    i = end;
  }
});
const done = (t) => !!state.progress[t.id]?.[1];
function nav() {
  const n = $("nav"),
    q = $("#search").value.toLowerCase().trim();
  const block = careerBlock(moduleNow);
  const groupModules = session ? [...new Set(session.ids.map(id => locate(byID(id))))] :
    block ? blockModules(block) : trackFor(moduleNow).ids.map(moduleBy);
  $("#progress").setAttribute("aria-label",session ? "Задачи серии" : block ? "Задачи блока" : "Задачи направления");
  const subset = session ? session.ids.map(byID) : groupModules.flatMap(m => m.items);
  const total = subset.filter(t=>session ? session.passed[t.id] : done(t)).length;
  $("#total").textContent = total + " из " + subset.length;
  $("#progress").max = subset.length;
  $("#progress").value = total;
  n.replaceChildren();
  let group;
  for (const m of groupModules) {
    const available = session ? subset.filter(t=>locate(t)===m) : m.items;
    const hits = available.filter((t) =>
      [
        m.id,
        m.title,
        m.section,
        t.title,
        t.goal,
        t.note,
        t.stack || "",
        t.file || "",
      ]
        .join(" ")
        .toLowerCase()
        .includes(q),
    );
    const reading = q && !session && lessonText.find(m,q);
    if (!hits.length && !reading) continue;
    if (group !== m.section) n.append(element("small", (group = m.section)));
    const show = q || expanded === m.id;
    const b = button(
      m.title,
      () => {
        expanded = expanded === m.id ? "" : m.id;
        nav();
      },
      show ? "open" : "",
    );

    const completed = t => session ? session.passed[t.id] : done(t);
    b.append(element("em", available.filter(completed).length + "/" + available.length));
    n.append(b);
    if (reading) n.append(routing.link("К совпадению в теории →",lessonText.path(m,career,q),"sub"));
    if (show)
      for (const t of hits) {
        const cell = session ? button(t.title,()=>openRoundTask(t),"sub"+(item===t?" active":"")) : routing.link(
          t.title,
          routing.taskPath(t,"task",career),
          "sub" + (item === t ? " active" : ""),
        );
        cell.prepend(element("i", "", completed(t) ? "done" : ""));
        n.append(cell);
      }
  }
  if (!n.children.length) n.append(element("p", "Ничего не найдено"));
}
const lessonOffsets = new Map();
function read(mode = "task") {
  if (session?.blind && (session.assessment || !session.passed[item.id]) && mode === "theory")
    mode = "task";
  if (!session) useBank(item);
  workspace(mode);
  const r = $("#read");
  if (r.dataset.mode === "theory" && r.clientHeight) lessonOffsets.set(r.dataset.lesson, {
    top:r.scrollTop
  });
  r.dataset.lesson = moduleNow.id;
  if (mode !== "theory") document.body.classList.remove("reading");
  r.replaceChildren();
  r.dataset.mode = mode;
  $("#position").textContent = mode === "recap" ? "Итог урока" : taskPosition();
  for (let b of document.querySelectorAll(".tabs button"))
    b.classList.toggle("selected", b.id === mode);
  const title =
    mode === "task"
      ? item.title
      : mode === "theory"
        ? moduleNow.title
        : mode === "recap" ? "Итог урока" : "Мои заметки";
  routing.lesson(mode,title);
  r.append(
    element(
      "span",
      session
        ? session.kind
        : mode === "theory" ? trackFor(moduleNow).name : moduleNow.title,
      "eyebrow",
    ),
    element("h1", title),
  );
  if (mode === "task") {
    const [instructions, usage] = item.goal.split("\nПример\n", 2);
    r.append(element("p", instructions, "goal"));
    if (usage) {
      const sample = element("figure", "", "taskUsage");
      sample.append(element("figcaption", "Пример входных данных и результата"));
      for (const line of usage.split("\n")) sample.append(element("samp", line));
      r.append(sample);
    }
    if (item.brief && item.contract) r.append(designProject(item));
    if (state.reading) {
      r.append(
        element(
          "p",
          "Режим чтения. Для запуска кода и проверки решений открой сайт через bash start.sh.",
          "firstTip",
        ),
      );
      if (item.file && item.starter && item.file !== "solution.go")
        r.append(box("Шаблон " + item.file, item.starter));
    }
    if (item.id === "60-final") {
      const prev = session ? session.reserve :
        draftStore.getItem("forge-passed-60-reserve") ||
        draftStore.getItem("forge-code-60-reserve");
      if (prev) {
        const d = element("section", "", "previousWork");
        const code = element("pre", prev);
        code.dataset.solution = "solution.go";
        d.append(element("h3", "Моё решение предыдущего шага"), code);
        r.append(d);
      }
    }
    if (!session && !state.reading && item.id === "76-add")
      r.append(
        element(
          "p",
          "Замени строку panic(...) на return и выражение с goods и fee. Запусти среду и нажми «Проверить».",
          "firstTip",
        ),
      );
    if (item.file && !state.reading && item.id !== "76-add")
      r.append(
        element(
          "p",
          "Файл " +
            item.file +
            " · В редакторе проверка автоматически записывает код. В терминале проверяется версия на диске.",
          "filetip",
        ),
      );
    const blind=item.assessmentOnly || session?.blind && (session.assessment || !session.passed[item.id]);
    if (!blind) {
      const clue = element("section","","clues");
      const note = element("p",item.note,"taskReason");
      const hint = element("p",item.hint,"taskHint");
      const body=item.answer;
      const d=element("section","","workedAnswer");
      const source=element("pre",body);
      source.dataset.solution = item.file || "";
      d.append(element("h3","Эталонное решение"),source);
      const solved = session ? session.passed[item.id] : done(item);
      if (solved) {
        clue.append(d);
      } else {
        const help = button("Подсказка", () => {
          help.replaceWith(note,hint);
          colorExamples(clue,moduleNow);
        }, "thinkAction");
        const answer = button("Показать эталон", () => {
          answer.replaceWith(d);
          colorExamples(d,moduleNow);
        }, "thinkAction");
        clue.append(help,answer);
      }
      r.append(clue);
    }
    const p = !session?.assessment && state.progress[item.id];
    if (p)
      r.append(
        element("small", (p[1] ? "✓ Выполнено · " : "") + "Проверок — " + p[0]),
      );
  } else if (mode === "theory") {
    lessonBody(r, moduleNow);
  } else if (mode === "recap") {
    recap(r, moduleNow, moduleNow.items, trackFor(moduleNow));
  } else {
    const area = element("textarea", ""),
      key = "forge-note-" + item.id;
    area.placeholder =
      "Что сработало? Как проверить результат в следующий раз?";
    area.value = draftStore.getItem(key) || "";
    area.oninput = () => draftStore.setItem(key, area.value);
    r.append(
      element("p", item.title),
      area,
      element("small", "Сохраняются в этом браузере для текущего задания."),
    );
  }
  enrich(r, mode);
  colorExamples(r, moduleNow);
  if (!session) setNextLabel();
  r.scrollTop = mode === "theory" ? lessonOffsets.get(moduleNow.id)?.top || 0 : 0;
}
function result(msg, ok = false) {
  const r = $("#result");
  r.hidden = !msg;
  r.className = ok ? "ok" : "";
  r.textContent = msg;
}
function update() {
  const live = ws?.readyState === 1;
  $("#bar").inert = busy;
  $("#theory").hidden = !!(session?.blind && (session.assessment || !session.passed[item.id]));
  $(".console").classList.toggle("live", live);
  $("#status").textContent = busy
    ? "Выполняется…"
    : live
      ? "В работе"
      : run
        ? "Нет связи"
        : "Остановлен";
  const draftReady = !state.reading && !busy && !run && !live && !!item.file && !!item.starter;
  $(".console").classList.toggle("draftReady",draftReady);
  $("#draftDock").hidden = !draftReady;
  const launchArea = draftReady ? $("#draftDock") : $("#welcome");
  if ($("#start").parentElement !== launchArea) launchArea.append($("#start"));
  if (draftReady) $("#editor").hidden = false;
  $("#environment").textContent = draftReady ? item.file : "Bash";
  if (draftReady) $("#status").textContent = "Среда не запущена";
  $("#promptDemo").hidden = moduleNow.id !== "01" || busy || !!run;
  $("#welcome").hidden = !!live || draftReady;
  $("#welcome h2").textContent = busy
    ? "Подготовка…"
    : run
      ? "Соединение закрыто"
      : item.title;
  $("#desc").textContent = moduleNow.engine
    ? state.engine
      ? "Вложенный Docker · busybox:1.36 · /lab"
      : "Для этой задачи нужна учебная виртуальная машина."
    : "Debian 12 · Bash · /lab. Команды будут выполняться в отдельном контейнере.";
  if (item.backend) {
    const stack = {
      pg: "Python + PostgreSQL",
      redis: "Python + Redis",
      both: "Python + PostgreSQL + Redis",
    };
    $("#desc").textContent =
      ({
        32:"Nginx · /lab/routes.conf",
        73:"Go · /lab/candidate_test.go",
        118:"Nginx · /lab/routes.conf",
        89:"PostgreSQL · /lab/migration.sql",
        90:"PostgreSQL · /lab/migration.sql",
        105:"PostgreSQL · /lab/migration.sql",
        98:"Redis · redis-cli в терминале",
        99:"PostgreSQL · pg_dump и pg_restore",
        100:"Витрина · HTTP, PostgreSQL и Redis",
        101:"HTTP · curl, PostgreSQL и Redis",
        102:"PostgreSQL · /lab/answer.sql",
        103:"PostgreSQL · /lab/answer.sql"
      }[moduleNow.id] || (moduleNow.pgLab && "PostgreSQL 15 · /lab/"+item.file) || (item.file==="migration.sql" && "PostgreSQL · /lab/migration.sql") || stack[moduleNow.env] || "Python · FastAPI · pytest") +
      " · Первый запуск собирает образ и может занять несколько минут.";
  }
  if (item.go)
    $("#desc").textContent =
      "Go · " +
      ({ pg: "PostgreSQL", redis: "Redis", race: "go test -race" }[
        moduleNow.env
      ] || "go test") +
      " · /lab/solution.go";
  $("#codebar").hidden = !item.file;
  $("#save").disabled = busy || !live || $("#editor").hidden;
  $("#load").disabled = busy || !live;
  $("#check").disabled = busy || !live;
  $("#source").readOnly = busy;
  $("#start").textContent = run ? "Подключиться" : draftReady ? "Запустить среду" : "Запустить лабораторию";
  if (!run && !busy && moduleNow.id === "01")
    $("#desc").textContent = "Пример сеанса Bash. Запусти лабораторию, чтобы ввести свою команду.";
  if (busy && item.backend && !item.go && !run)
    $("#desc").textContent =
      "Готовим контейнер. При первой сборке загружаются Python, PostgreSQL, Redis и Nginx. Это может занять несколько минут.";
  if (item.go && busy && !run)
    $("#desc").textContent =
      "Собираем среду Go. При первом запуске загрузка SDK и модулей может занять несколько минут.";
  if (item.stack)
    $("#desc").textContent =
      (busy && !run ? "Подготовка · " : "") +
      item.stack +
      (item.kind && !state.kind
        ? " · Требуется kind на учебной VM."
        : item.services
          ? " · При первом запуске образы загружаются автоматически."
          : "");
  $("#overview").disabled = busy || !run;
  const link=$("#grafana");
  link.hidden=!(run && dashboard?.run===run && item.services?.includes("grafana"));
  if(link.hidden)link.removeAttribute("href");
  else link.href=dashboard.url;
  document.body.classList.toggle("preview", state.reading);
  $(".console").classList.toggle("idle", !live && !run);
  if (state.reading) {
    $("#welcome h2").textContent = "Режим чтения";
    $("#desc").textContent = "Для запуска лабораторий используй bash start.sh.";
  }
  $("#start").disabled =
    state.reading ||
    busy ||
    ws?.readyState === 0 ||
    (moduleNow.engine && !state.engine) ||
    (item.kind && !state.kind);
  $("#check").disabled = busy || !live;
  $("#reset").disabled = $("#stop").disabled = busy || !run;
  $("#clear").disabled = !live;
  $("#prev").disabled = busy;
  if (session) {
    $("#next").classList.remove("optional");
    $("#prev").disabled = busy || session.pos === 0;
    $("#next").disabled = busy;
    $("#next").textContent =
      session.pos === session.ids.length - 1 ? "Итоги →" : "Далее →";
  } else setNextLabel();
}
async function select(t, restore = false, mode = "task") {
  if (!t || busy) return;
  if (t.assessmentOnly && !session?.assessment) {
    t = locate(t).items[0];
    mode = "theory";
  }
  document.body.classList.remove("show");
  if (item !== t && run) {
    // Navigation must not delete files. Only starting another lab displaces it.
    routing.park({current:item.id,run});
    const old=ws;
    ws=null;
    run=null;
    old?.close();
    term.reset();
  }
  if (!session) useBank(t);
  const changed = item !== t;
  item = t;
  if (changed) {
    $("#search").value = "";
    fileRevision = "";
    $("#edit").textContent = item.file || "Код";
    $("#source").value = draftStore.getItem(codeKey()) ?? item.starter ?? "";
    refreshSource(item.file || "");
    $("#saved").textContent = "Черновик";
    $("#editor").hidden = true;
  }
  moduleNow = locate(t);
  expanded = moduleNow.id;
  draftStore.setItem("forge-last", item.id);

  $("#position").textContent = taskPosition();
  nav();
  read(mode);
  window.scrollTo(0, 0);
  result("");
  update();
  if (!$("#search").value)
    $("nav .active")?.scrollIntoView({ block: "nearest" });
  if (routing.resume(t) || restore) {
    if(restore) run=state.run;
    await action("start");
  }
  return true;
}
function connect() {
  term.reset();
  const sock = (ws = new WebSocket(
    "ws://" + location.host + "/term?key=" + state.token + "&run=" + run,
  ));
  sock.binaryType = "arraybuffer";
  sock.onopen = () => {
    if (sock === ws) {
      update();
      size();
      if (item.file) showCode(true);
      else term.focus();
    }
  };
  sock.onmessage = (e) => {
    if (sock === ws) term.write(new Uint8Array(e.data));
  };
  sock.onclose = () => {
    if (sock === ws) {
      update();
      $("#editor").hidden = true;
      result("Терминал отключён. Подключись повторно или сбрось окружение.");
    }
  };
}
function showCode(show) {
  if (busy) return;
  $("#editor").hidden = !show;
  update();
  if (show) $("#source").focus();
  else if (run) term.focus();
}
function draft() {
  passedRun = null;
  draftStore.setItem(codeKey(), $("#source").value);
  $("#saved").textContent = "Черновик";
}
async function reply(res) {
  if (res.status === 413)
    throw Error("Файл слишком большой. Лимит редактора — 48 000 байт.");
  if (res.status === 403) throw Error("Сервер перезапущен. Обнови страницу.");
  if (res.status === 404) throw Error("Обнови страницу после перезапуска сервера Forge.");
  const data = await res.json();
  if (data.expired) {
    const old = ws;
    ws = null;
    run = null;
    old?.close();
  }
  if (!res.ok && !data.conflict)
    throw Error(data.error || "Ошибка сервера " + res.status);
  return data;
}
// Keep only the baseline for this tab's current lab. A new container or
// a different practice round must never inherit overwrite permission.
function rememberRevision(value) {
  fileRevision = value || "";
  roundStore.setItem("forge-file-base", JSON.stringify([run, codeKey(), fileRevision]));
}
function restoredRevision() {
  try {
    const [instance, key, value] = JSON.parse(roundStore.getItem("forge-file-base") || "[]");
    if (run && instance === run && key === codeKey() && typeof value === "string") return value;
  } catch {}
  return "";
}
async function fileRequest(op, expected = fileRevision, text = $("#source").value) {
  const res = await fetch("/" + op + "/" + item.id, {
    method: "POST",
    headers: {
      "X-Forge": state.token,
      "X-Run": run || "",
      "X-Revision": expected,
    },
    body: op === "load" ? null : text,
  });
  const data = await reply(res);
  if (data.conflict) {
    if (
      !confirm(
        "Файл в контейнере отличается от последней версии редактора. Заменить его текстом из редактора? Отмена сохранит обе версии.",
      )
    )
      throw Error(
        "Запись отменена. Скачай черновик, затем выбери «Из контейнера» для просмотра другой версии.",
      );
    return fileRequest(op, data.revision, text);
  }
  rememberRevision(data.revision);
  if (op === "load") {
    $("#source").value = data.text;
    refreshSource();
    draft();
  }
  $("#saved").textContent = "В контейнере";
  return data;
}
$("#edit").onclick = () => showCode(true);
$("#shell").onclick = () => showCode(false);
$("#source").oninput = draft;
$("#source").onkeydown = (e) => {
  if(e.defaultPrevented || e.target.readOnly)return;
  if (e.key === "Tab" && !e.shiftKey) {
    e.preventDefault();
    const p = e.target;
    p.setRangeText("    ", p.selectionStart, p.selectionEnd, "end");
    refreshSource();
    draft();
  }
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
    e.preventDefault();
    $("#save").click();
  }
};
$("#undo").onclick = () => {
  if (!busy && confirm("Заменить черновик исходным шаблоном?")) {
    $("#source").value = item.starter;
    refreshSource();
    draft();
  }
};
$("#save").onclick = () => action("save");
$("#load").onclick = () => {
  if (confirm("Заменить черновик версией из контейнера?")) action("load");
};
async function action(op) {
  if (busy) return false;
  const preparing = op === "start" || op === "reset";
  if(preparing && routing.hasParked()){
    busy=true;
    try {
      if(!await routing.releaseParked())return false;
    } catch(err) {
      result(err.message);return false;
    } finally {busy=false;routing.flush()}
  }
  const editorOpen = !$("#editor").hidden;
  if (preparing || op === "stop") {
    $("#editor").hidden = true;
    refreshSource(item.file || "");
    $("#saved").textContent = "Черновик";
  }
  let polling = preparing,
    pending = false;
  const report = async () => {
    if (!polling || pending) return;
    pending = true;
    try {
      const data = await (await fetch("/preparation")).json();
      if (polling && data.stage) {
        $("#desc").textContent = data.stage;
        $("#status").textContent = data.stage;
      }
    } catch {
    } finally {
      pending = false;
    }
  };
  const timer = preparing ? setInterval(report, 800) : null;
  let switched = false;
  busy = true;
  result("");
  update();
  try {
    if (["load", "save"].includes(op)) {
      await fileRequest(op);
      return true;
    }
    const checkedFile = op === "check" && editorOpen && item.file;
    const checkedText = checkedFile ? $("#source").value : null;
    let data;
    if (checkedFile) {
      data = await fileRequest("submit", fileRevision, checkedText);
    } else {
      const headers = { "X-Forge": state.token, "X-Run": run || "" };
      const request = () =>
        fetch("/" + op + "/" + item.id, { method: "POST", headers });
      let res = await request();
      if (res.status === 428) {
        const permission = await res.json();
        if (!confirm(permission.message)) {
          result("Запуск отменён. Текущее окружение не изменилось.");
          return false;
        }
        headers["X-Approval"] = permission.approval;
        res = await request();
        if (res.status === 428)
          throw Error("Окружение изменилось. Повтори запуск.");
      }
      data = await reply(res);
    }
    if (op === "check") {
      passedRun = data.ok && (!checkedFile || checkedText === $("#source").value) ? run : null;
      markCheck(data.ok, data.solution);
      const prev = state.progress[item.id] || [0, 0];
      state.progress[item.id] = data.progress ?? [prev[0] + 1, prev[1] || Number(data.ok)];
      nav();
      if (data.ok) {
        const another = session ? session.pos+1 < session.ids.length : moduleNow.items.at(-1)!==item;
        result("✓ Задание выполнено." + (another ? " При переходе дальше временные файлы будут удалены." : ""), true);
        $("#result").append(
          button(session ? "Далее →" : nextCaption(), () => move(1)),
        );
        if (!session && item.id === "60-reserve" && data.solution)
          draftStore.setItem("forge-passed-" + item.id, data.solution);
        if ($("#task").classList.contains("selected")) read();
      } else {
        result(
          "Пока не получилось. " +
            (data.detail
              ? "\n" + data.detail
              : "Проверь результат в /lab. " +
                (session?.blind ? "" : item.hint)),
        );
        if (data.detail && checkedFile && checkedText === $("#source").value)
          linkGoDiagnostics($("#result"), checkedFile);
      }
    } else {
      switched = true;
      const old = ws;
      ws = null;
      old?.close();
      const fresh = data.run !== run;
      run = data.run;
      if (fresh) passedRun = null;
      dashboard = data.dashboard ? {run,url:data.dashboard} : null;
      if (run) {
        if (item.file) {
          if (fresh) rememberRevision(data.revision);
          else fileRevision = restoredRevision();
        }
        if (item.file && !fresh && draftStore.getItem(codeKey()) === null) {
          try {
            await fileRequest("load");
          } catch (err) {
            result(err.message);
          }
        }
        connect();
      } else term.reset();
    }
    return true;
  } catch (err) {
    result(err.message);
    return false;
  } finally {
    polling = false;
    clearInterval(timer);
    if (!switched && editorOpen && ws?.readyState === 1)
      $("#editor").hidden = false;
    busy = false;
    update();
    routing.flush();
  }
}
$("#menu").onclick = () => document.body.classList.toggle("show");
new MutationObserver(() => $("#menu").setAttribute("aria-expanded", String(document.body.classList.contains("show"))))
  .observe(document.body,{attributes:true,attributeFilter:["class"]});
$("#help").onclick = () => $("dialog").showModal();
$("#close").onclick = () => $("dialog").close();
$("#search").oninput = nav;
for (let id of ["task", "theory", "notes"])
  $("#" + id).onclick = () => read(id);
$("#prev").onclick = () => {
  if (readingTheory()) return returnToOutline();
  if (!session && $("#read").dataset.mode === "recap") return read();
  move(-1);
};
function readingTheory() {
  return !session && $("#theory").classList.contains("selected");
}
function setNextLabel() {
  $("#next").classList.toggle("optional", !state.reading && !done(item));
  const recapOpen = $("#read").dataset.mode === "recap";
  $("#prev").title = readingTheory() ? "К направлению" : "Назад";
  $("#next").textContent = readingTheory() ? "К заданию →" : recapOpen ? (careerBlock(moduleNow) ? "К блоку →" : "К направлению →") : nextCaption();
  $("#next").disabled = busy;
}
$("#next").onclick = () => {
  if (readingTheory()) return read();
  if (!session && $("#read").dataset.mode === "recap") return returnToOutline();
  move(1);
};
$("#zoom").onclick = () => {
  document.body.classList.toggle("full");
  if (!$("#editor").hidden) $("#source").focus();
  else term.focus();
};
$("#clear").onclick = () => {
  term.clear();
  term.focus();
};
for (let op of ["start", "reset", "stop", "check"])
  $("#" + op).onclick = () => {
    if (
      ["stop", "reset"].includes(op) &&
      !confirm(
        "Удалить текущее окружение вместе с файлами? Прогресс сохранится.",
      )
    )
      return;
    action(op);
  };
document.addEventListener("keydown", (e) => {
  if ($("dialog[open]") || document.body.classList.contains("portal")) return;
  if (e.key === "Escape") document.body.classList.remove("show", "full");
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !e.isComposing && !e.repeat) {
    e.preventDefault();
    e.stopPropagation();
    $("#check").click();
  }
}, true);
window.addEventListener("DOMContentLoaded", async () => {
  try {
    const data = window.forgeBook || (await (await fetch("/data")).json());
    state = data;
    all = data.modules.flatMap(m => m.items.concat(m.assessments || []));
    restoreSession(data.current);
    await bootCampus(data);
  } catch (err) {
    $("#campus").textContent = "Не удалось загрузить курс. " + err.message;
  }
});

$("#export").onclick = () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([$("#source").value], { type: "text/plain;charset=utf-8" }),
  );
  link.download = item.file;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
