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
const preferredFont=Number(draftStore.getItem("forge:workFont"));
let workFont=Number.isInteger(preferredFont)&&preferredFont>=12&&preferredFont<=20?preferredFont:14;
$(".console").style.setProperty("--work-font",workFont+"px");
let term = new Terminal({
  cursorBlink: true,
  fontSize: workFont,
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
const collapsedMatches=new Set();
function nav() {
  const n = $("nav"),
    q = lessonText.fold($("#search").value);
  const block = careerBlock(moduleNow);
  const groupModules = session ? [...new Set(session.ids.map(id => locate(byID(id))))] :
    block ? blockModules(block) : trackFor(moduleNow).ids.map(moduleBy);
  $("#progress").setAttribute("aria-label",session ? "Задачи серии" : block ? "Задачи блока" : "Задачи направления");
  const subset = session ? session.ids.map(byID) : groupModules.flatMap(m => m.items);
  const total = subset.filter(t=>session ? session.passed[t.id] : done(t)).length;
  $("#total").textContent = total + " из " + subset.length;
  $("#progress").max = subset.length;
  $("#progress").value = total;
  const lessons=[];
  const pane=$("#read");
  const reading=!session && !q && pane.dataset.mode==="theory" && pane.dataset.lesson===moduleNow.id ? {
    pane,
    headings:Array.from(pane.querySelectorAll(
      ":scope > h1, .lessonText > .lessonOpening > h3, .lessonText > h2, .lessonText > .caseStudy > h2, .lessonText > .lessonSectionBlock > h3"
    )),
    closeDrawer:()=>document.body.classList.remove("show")
  } : undefined;
  const completed=t=>session ? !!session.passed[t.id] : done(t);
  for(const m of groupModules){
    const available=session ? subset.filter(t=>locate(t)===m) : m.items;
    const titleMatch=[m.id,m.title,m.section].some(v=>lessonText.fold(v||"").includes(q));
    const hits=titleMatch ? available : available.filter(t=>
      [t.title,t.goal,t.note,t.stack,t.file].some(v=>v && lessonText.fold(v).includes(q)));
    const match=!!(q && !session && lessonText.find(m,q));
    if(!hits.length && !match) continue;
    const open=q ? !collapsedMatches.has(m.id) : expanded===m.id;
    lessons.push({
      id:m.id,title:m.title,section:m.section,open,current:m===moduleNow,match,
      reading:m===moduleNow && open ? reading : undefined,
      count:available.length,passed:available.filter(completed).length,
      path:session ? undefined : match ? lessonText.path(m,career,q) :
        m===moduleNow ? routing.taskPath(item,"theory",career) : routing.lessonPath(m,career),
      entries:open ? hits.map(t=>({
        id:t.id,title:t.title,current:item===t,done:completed(t),
        path:session ? undefined : routing.taskPath(t,"task",career),
        select:session ? ()=>openRoundTask(t) : undefined
      })) : []
    });
  }
  ForgeTask.renderOutline(n,{lessons,toggle(id){
    if(q){
      if(collapsedMatches.has(id)) collapsedMatches.delete(id);
      else collapsedMatches.add(id);
    }else expanded=expanded===id?"":id;
    nav();
  }});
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
  ForgeTask.unmount();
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
  if(mode !== 'task') r.append(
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
    const lesson=moduleNow, task=item;
    const solved=!!(session ? session.passed[task.id] : done(task));
    const blind=!!(task.assessmentOnly || session?.blind && (session.assessment || !solved));
    ForgeTask.mount(r,{
      task, lesson:lesson.id, label:session ? session.kind : lesson.title,
      steps:session ? [] : lesson.items.map(t=>({
        title:t.title,current:t===task,done:done(t),
        href:routing.taskPath(t,"task",careerBlock(lesson)?career:null)
      })),
      session:!!session, reading:!!state.reading, solved, blind,
      progress:session?.assessment ? undefined : state.progress[task.id],
      schema:task.inputSchema ?? lesson.schema, capstone:!!lesson.capstone,
      incident:blind && (session?.kind==="Дежурство" || !!session?.assessment),
      watch:task.visual && !blind ? ()=>watch(task.visual) : undefined,
      project:task.brief && task.contract ? ()=>designProject(task) : undefined,
      previous:task.id!=="60-final" ? undefined : session ? session.reserve :
        draftStore.getItem("forge-passed-60-reserve") || draftStore.getItem("forge-code-60-reserve"),
      decorate:node=>colorExamples(node,lesson)
    });
  } else if (mode === "theory") {
    lessonBody(r, moduleNow);
  } else {
    const writing=element("section","","writingPanel");
    r.append(writing);
    ForgeTask.mountWriting(writing,writingProps(mode,moduleNow));
  }
  addSessionBar(r);
  colorExamples(r, moduleNow);
  nav();
  if (!session) setNextLabel();
  r.scrollTop = mode === "theory" ? lessonOffsets.get(moduleNow.id)?.top || 0 : 0;
}
function result(msg) {
  ForgeTask.clearCheck();
  const r = $("#result");
  r.hidden = !msg;
  r.className = "";
  r.textContent = msg;
}
let fileStatus="Черновик";
function setFileStatus(value){
  if(fileStatus===value)return;
  fileStatus=value;
  renderTools();
}
function resizeWorkspace(value){
  if(!Number.isInteger(value)||value<12||value>20)return;
  workFont=value;
  draftStore.setItem("forge:workFont",String(value));
  $(".console").style.setProperty("--work-font",value+"px");
  term.options.fontSize=value;
  refreshSource();
  renderTools();
  requestAnimationFrame(size);
}
function renderTools(stage=""){
  if(!item)return;
  const live=ws?.readyState===1;
  ForgeTask.renderTools({
    bar:$(".console .bar"),tabs:$("#codebar"),files:$("#fileActions"),actions:$(".console .tools"),
    file:item.file,editor:!$("#editor").hidden,live,running:!!run,busy,
    draft:$(".console").classList.contains("draftReady"),full:document.body.classList.contains("full"),
    dashboard:run && dashboard?.run===run && item.services?.includes("grafana") ? dashboard.url : undefined,
    fontSize:workFont,resize:resizeWorkspace,
    saved:fileStatus,stage,select:showCode,execute:executeTool,restore:restoreTemplate,
    download:downloadCode,inspect:inspectLab,zoom:toggleWorkspace,clear:clearTerminal
  });
}
function update() {
  const live = ws?.readyState === 1;
  const attaching = !!run && !live && (busy || ws?.readyState===0);
  $(".console").classList.toggle("attaching",attaching);
  $("#bar").inert = busy;
  $("#theory").hidden = !!(session?.blind && (session.assessment || !session.passed[item.id]));
  $(".console").classList.toggle("live", live);
  const draftReady = !state.reading && !busy && !run && !live && !!item.file && !!item.starter;
  $(".console").classList.toggle("draftReady",draftReady);
  $("#draftDock").hidden = !draftReady;
  const launchArea = draftReady ? $("#draftDock") : $("#welcome");
  if ($("#start").parentElement !== launchArea) launchArea.append($("#start"));
  if (draftReady) $("#editor").hidden = false;
  $("#promptDemo").hidden = moduleNow.id !== "01" || busy || !!run;
  $("#welcome").hidden = !!live || draftReady || attaching;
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
      pg: "PostgreSQL",
      redis: "Redis",
      both: "PostgreSQL + Redis",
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
      }[moduleNow.id] || (moduleNow.pgLab && "PostgreSQL 15 · /lab/"+item.file) || (item.file==="migration.sql" && "PostgreSQL · /lab/migration.sql") || stack[moduleNow.env] || "Debian · Bash · /lab") +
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
  $("#source").readOnly = busy;
  $("#start").textContent = run ? "Подключиться" : draftReady ? "Запустить среду" : "Запустить лабораторию";
  if (!run && !busy && moduleNow.id === "01")
    $("#desc").textContent = "Пример сеанса Bash. Запусти лабораторию, чтобы ввести свою команду.";
  if (busy && item.backend && !item.go && !run)
    $("#desc").textContent =
      "Готовим контейнер. При первой сборке загружаются PostgreSQL, Redis и Nginx. Это может занять несколько минут.";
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
  renderTools();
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
    $("#source").value = draftStore.getItem(codeKey()) ?? item.starter ?? "";
    refreshSource(item.file || "");
    setFileStatus("Черновик");
    $("#editor").hidden = true;
  }
  moduleNow = locate(t);
  expanded = moduleNow.id;
  draftStore.setItem("forge-last", item.id);

  $("#position").textContent = taskPosition();
  read(mode);
  window.scrollTo(0, 0);
  result("");
  const reconnect=routing.resume(t) || restore;
  if(restore) run=state.run;
  if(!reconnect) update();
  if (!$("#search").value)
    $("nav [aria-current=location], nav .active")?.scrollIntoView({ block: "nearest" });
  if (reconnect) {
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
      $("#editor").hidden = true;
      update();
      result("Терминал отключён. Подключись повторно или сбрось окружение.");
    }
  };
}
function showCode(show) {
  if (busy) return;
  $("#editor").hidden = !show;
  update();
  if (show) $("#source").focus();
  else if (run) {term.focus();requestAnimationFrame(size);}
}
function draft() {
  ForgeTask.markEdited($("#result"));
  passedRun = null;
  draftStore.setItem(codeKey(), $("#source").value);
  setFileStatus("Черновик");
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
  setFileStatus("В контейнере");
  return data;
}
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
function restoreTemplate(){
  if (!busy && confirm("Заменить черновик исходным шаблоном?")) {
    $("#source").value = item.starter;
    refreshSource();
    draft();
  }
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
    setFileStatus("Черновик");
  }
  let polling = preparing && !run,
    pending = false;
  const report = async () => {
    if (!polling || pending) return;
    pending = true;
    try {
      const data = await (await fetch("/preparation")).json();
      if (polling && data.stage) {
        $("#desc").textContent = data.stage;
        renderTools(data.stage);
      }
    } catch {
    } finally {
      pending = false;
    }
  };
  const timer = polling ? setInterval(report, 800) : null;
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
      const another=session ? session.pos+1 < session.ids.length : moduleNow.items.at(-1)!==item;
      ForgeTask.displayCheck($("#result"),{
        passed:!!data.ok,
        origin:checkedFile ? "Редактор · "+checkedFile : "Состояние контейнера · /lab",
        outdated:!!checkedFile && checkedText!==$("#source").value,
        detail:data.ok ? (another ? "При переходе дальше временные файлы будут удалены." : "") :
          data.detail || "Сверь результат в /lab с условием задания.",
        diagnostics:!data.ok && checkedFile ? node=>linkGoDiagnostics(node,checkedFile) : undefined,
        next:data.ok ? {label:session ? "Далее →" : nextCaption(),go:()=>move(1)} : undefined
      });
      if(data.ok){
        if (!session && item.id === "60-reserve" && data.solution)
          draftStore.setItem("forge-passed-" + item.id, data.solution);
        if ($("#task").classList.contains("selected")) read();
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
const wideOutline=matchMedia("(min-width: 1360px)");
const docked=()=>wideOutline.matches && !document.body.matches(".preview,.full");
function syncOutline(){
  const visible=docked() ? !document.body.classList.contains("hideOutline") : document.body.classList.contains("show");
  $("#menu").setAttribute("aria-expanded",String(visible));
  $("#menu").title=visible?"Скрыть содержание":"Показать содержание";
}
if(draftStore.getItem("forge:outline")!=="visible") document.body.classList.add("hideOutline");
$("#menu").onclick=()=>{
  if(docked()){
    const hidden=document.body.classList.toggle("hideOutline");
    draftStore.setItem("forge:outline",hidden?"hidden":"visible");
  }else document.body.classList.toggle("show");
  syncOutline();
  if($("#menu").getAttribute("aria-expanded")==="true") $("nav [aria-current=location], nav .active")?.scrollIntoView({block:"nearest"});
};
$("#collapseOutline").onclick=()=>{
  $("#menu").click();
  $("#menu").focus({preventScroll:true});
};
wideOutline.addEventListener("change",()=>{
  document.body.classList.remove("show");
  syncOutline();
});
new MutationObserver(syncOutline).observe(document.body,{attributes:true,attributeFilter:["class"]});
syncOutline();
$("#help").onclick = () => $("dialog").showModal();
$("#close").onclick = () => $("dialog").close();
$("#search").oninput = ()=>{collapsedMatches.clear();nav()};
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
function toggleWorkspace(){
  document.body.classList.toggle("full");
  renderTools();
  if (!$("#editor").hidden) $("#source").focus();
  else term.focus();
};
function clearTerminal(){
  term.clear();
  term.focus();
};
$("#start").onclick=()=>action("start");
function executeTool(op){
  if(busy)return;
  if(op==="load" && !confirm("Заменить черновик версией из контейнера?"))return;
  if(["stop","reset"].includes(op) &&
      !confirm("Удалить текущее окружение вместе с файлами? Прогресс сохранится."))return;
  action(op);
}
document.addEventListener("keydown", (e) => {
  if ($("dialog[open]") || document.body.classList.contains("portal")) return;
  if (e.target.closest?.("#jumpLine")) return;
  if(e.altKey && e.code==="Backquote" && !e.repeat && !e.isComposing && item?.file && ws?.readyState===1 && !busy){
    e.preventDefault();
    e.stopPropagation();
    showCode($("#editor").hidden);
    return;
  }
  if(e.key==="Escape"){
    document.body.classList.remove("show","full");
    renderTools();
  }
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !e.isComposing && !e.repeat) {
    e.preventDefault();
    e.stopPropagation();
    $("#check")?.click();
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

function downloadCode(){
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([$("#source").value], { type: "text/plain;charset=utf-8" }),
  );
  link.download = item.file;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
