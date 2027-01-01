"use strict";
let session = null;
const panel = $("#hub"),
  modal = $("#map"),
  moduleBy = (id) => state.modules.find((m) => m.id === id),
  byID = (id) => all.find((t) => t.id === id);
const practiceSession=ForgeTask.practice;
function restoreSession(current){
  session=practiceSession.restore(roundStore,current,byID);
}
function codeKey(){
  return practiceSession.codeKey(session,item.id);
}
function watch(k = "brackets") {
  const frame = element("iframe", "");
  frame.title = "Интерактивный алгоритм";
  if (window.localAtlas)
    frame.srcdoc = window.localAtlas.replace('data-initial=""',
      'data-initial="'+(/^[a-z0-9_-]+$/i.test(k)?k:"brackets")+'"');
  else frame.src = "/static/atlas.html#" + (k || "brackets");
  $("#screen").replaceChildren(frame);
  $("#viewer").showModal();
  routing.panel("atlas-"+(k||"brackets"));
}
$("#viewer").onclose = () => $("#screen").replaceChildren();
$("#back").onclick = () => $("#viewer").close();
$("#atlas").onclick = () => watch(item?.visual);
$("#closeMap").onclick = () => modal.close();
function show(title, description) {
  ForgeTask.clearOverview();
  ForgeTask.clearRound();
  panel.replaceChildren(
    element("h1", title),
    element("p", description, "intro"),
  );
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
}
function markCheck(ok,solution){
  if(session)practiceSession.record(roundStore,draftStore,session,item.id,ok,solution);
}
async function transition(t, next, advance=false) {
  if (busy || !t) return;
  const autoStart = advance && run && run === passedRun;
  if (run) {
    if (!autoStart && !confirm("Сменить лабораторию и удалить её временные файлы?")) return;
    if (!(await action("stop"))) return;
  }
  // A reload on the catalogue leaves the old lab detached from the editor.
  // Never reuse its files when entering or leaving a practice round.
  if (routing.hasParked() && session?.start !== next?.start) {
    busy = true;
    try {
      if (!await routing.releaseParked()) return;
    } catch (error) {
      alert(error.message);
      return;
    } finally {
      busy = false;
      routing.flush();
    }
  }
  session=practiceSession.change(roundStore,draftStore,session,next);
  modal.close();
  $("#search").value = "";
  item = null;
  await select(t);
  if ((autoStart || session?.kind === "Дежурство") && !state.reading && !run && item === t) await action("start");
}
function openRoundTask(t) {
  if (!session) return;
  const pos = session.ids.indexOf(t.id);
  if (pos < 0 || pos === session.pos) return;
  return transition(t, { ...session, pos }, pos === session.pos + 1);
}
function choose(t) {
  if (session) {
    if (
      confirm(
        "Завершить текущую серию и открыть обычное задание? Черновики серии будут удалены.",
      )
    )
      return transition(t, null);
  } else {
    modal.close();
    select(t);
  }
}
function move(delta) {
  if (!session) return courseMove(delta);
  let pos = session.pos + delta;
  if (pos >= session.ids.length) return summary();
  if (pos >= 0) return transition(byID(session.ids[pos]), { ...session, pos }, delta === 1);
}
function summary() {
  if (!session || busy) return;
  const round=session;
  const tasks=round.ids.map((id,pos)=>({
    id,title:byID(id).title,passed:!!round.passed[id],current:pos===round.pos,
    checks:round.checks?.[id] ?? (round.legacyCounts ? undefined : 0),
    open:()=>pos===round.pos ? modal.close() : openRoundTask(byID(id))
  }));
  const complete=tasks.every(t=>t.passed);
  const assessment=round.assessment;
  const role=assessment && roleBy(assessment.role);
  const index=role?.blocks.findIndex(b=>blockKey(role,b)===assessment.key);
  const advance=complete && assessment?.exam && index>=0 && index+1<role.blocks.length;
  const gaps=assessment ? [...new Set(tasks.filter(t=>!t.passed && t.checks).map(t=>locate(byID(t.id))))] : [];
  show(round.kind+" · итоги","Нажми на задачу, чтобы вернуться к ней. Черновики редактора сохраняются до завершения серии.");
  ForgeTask.renderRound(panel,{
    type:"summary",tasks,start:round.start,attempts:round.attempts,
    title:complete ? (assessment ? assessment.exam ? "Блок сдан" : "Можно переходить к экзамену" : "Все задачи решены") : "Остались нерешённые задачи",
    review:gaps.map(m=>({title:m.title,open:async()=>{
      if(!confirm("Завершить серию и перейти к уроку? Черновики серии удалятся."))return;
      await transition(item,null);
      if(!session){career=role;await learn(m)}
    }})),
    finishLabel:advance?"Завершить и открыть следующий блок":role?"Завершить и вернуться к блоку":"Завершить серию",
    finish:async()=>{
      if(!confirm("Завершить серию? Черновики серии удалятся. Прогресс и зачёты сохранятся."))return;
      await transition(item,null);
      if(!session && role)showRole(role,advance?index+1:index);
    }
  });
}
function roadmap() {
  if (!state || busy) return;
  show(
    "Карта обучения",
    "Выбери урок, чтобы открыть его. Связи подсказывают, какие темы пригодятся.",
  );
  ForgeTask.renderRound(panel,{
    type:"map",
    lessons:state.modules.map(m=>({
      id:m.id,title:m.title,route:m.route,goal:m.routeGoal,requires:m.requires,
      solved:m.items.filter(done).length,total:m.items.length,
      environment:m.engine?"вложенный Docker":m.kind?"kind":""
    })),
    open:id=>{
      modal.close();
      scope=trackFor(moduleBy(id)).key;
      learn(moduleBy(id));
    }
  });
}
$("#path").onclick = roadmap;
function setup(kind) {
  if (!state || busy) return;
  const duty = kind === "Дежурство",
    interview = kind === "Собеседование";
  show(
    kind,
    duty
      ? "Сбои HTTP-сервиса, витрины, очередей сообщений и Checkout. Смена начинается с первого оповещения. Найди причину, восстанови сервис и запиши разбор. Следующее оповещение приходит по кнопке «Далее»."
      : "Серия без повторов с секундомером и отдельными черновиками. Успешные проверки идут в общий прогресс. Переходи дальше или вернись к пропущенным через итоги.",
  );
  if (session) {
    ForgeTask.renderRound(panel,{type:"resume",open:summary});
    return;
  }
  ForgeTask.renderRound(panel,{
    type:"practice",duty,interview,reading:!!state.reading,drafts:draftStore,
    catalog:{
      modules:state.modules,tracks,progress:state.progress,engine:state.engine,kind:state.kind,
      current:document.body.classList.contains("portal")?undefined:moduleNow?.id
    },
    start(ids,blind){
      transition(byID(ids[0]),practiceSession.create(kind,ids,blind));
    }
  });
}
$("#practice").onclick = () => setup("Практика");
$("#shift").onclick = () => setup("Дежурство");
$("#interview").onclick = () => setup("Собеседование");
modal.addEventListener("close",()=>{
  if(!modal.open){
    ForgeTask.clearRound();
    ForgeTask.clearOverview();
  }
});
function inspectLab(){
  if(!run||busy)return;
  show("Стенд · "+item.title,"Статус running означает, что процесс запущен. Готовность сервиса проверь отдельно из терминала.");
  ForgeTask.renderOverview(panel,{
    load:lab.overview,services:item.services||[],kind:item.kind,
    capstone:moduleNow.capstone,env:moduleNow.env
  });
}
