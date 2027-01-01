import * as practiceSession from "./Practice"
import type {Round,Catalog} from "./Practice"
import {indexCourse,professions,roleBy,blockKey,assessmentTasks,type Role,type Task,type Block,type Lesson} from "./Programs"
import {renderRound,clearRound} from "./Rounds"
import {renderOverview,clearOverview} from "./Overview"
import {renderCareers,type Career} from "./Careers"

type Store=Pick<Storage,"getItem"|"setItem"|"removeItem">
type Context={
  state:Omit<Catalog,"tracks"|"modules">&{modules:Lesson[];reading?:boolean}
  tracks:Catalog["tracks"];scope:string;career:Role|null;session:Round|null
  resetItem:()=>void;busy:boolean;item:Task;moduleNow:Lesson;run:string|null;passedRun:string|null
  draftStore:Store;roundStore:Store;localAtlas?:string
  overview:Parameters<typeof renderOverview>[1]["load"]
  routing:{
    panel:(key:string)=>void;hasParked:()=>boolean;releaseParked:()=>Promise<boolean>;flush:()=>void
    rolePath:(role:Role,index?:number)=>string;lessonPath:(m:Lesson,role:Role)=>string
    record:(path:string,name:string)=>void
  }
  openPage:(name:string)=>void;catalog:(scope:string)=>void;courseMove:(delta:number)=>void
  done:(task:Task)=>boolean;
  trackFor:(m:Lesson)=>{key:string};learn:(m:Lesson)=>Promise<void>
  action:(op:"start"|"stop")=>Promise<boolean>;select:(t:Task)=>Promise<void>
}

export function mountStudy(c:Context){
  const {draftStore,roundStore,openPage,done}=c
  const $=(selector:string)=>document.querySelector<HTMLElement>(selector)!
  const viewer=document.querySelector<HTMLDialogElement>("#viewer")!
  const modal=document.querySelector<HTMLDialogElement>("#map")!
  const search=document.querySelector<HTMLInputElement>("#search")!
  const panel=$("#hub"),campus=$("#campus")
  let course:ReturnType<typeof indexCourse>
  function loadCourse(modules:Lesson[]){course=indexCourse(modules)}
  const moduleBy=(id:string)=>course.lesson(id)!
  const byID=(id:string)=>course.task(id)!
  const locate=(task:Task)=>course.parent(task)!
  const blockModules=(block:Block)=>block[2].map(n=>moduleBy(String(n).padStart(2,"0")))
  const assessmentIds=(block:Block,exam:boolean)=>assessmentTasks(blockModules(block),exam)
  function validRound(round:Round){
    const a=round.assessment
    if(!a)return round.ids.every(id=>{const task=course.task(id);return task && !task.assessmentOnly})
    const role=roleBy(a.role)
    if(!role||!round.blind)return false
    const block=role.blocks.find(b=>blockKey(role,b)===a.key)
    if(!block)return false
    const ids=assessmentIds(block,a.exam)
    return ids.length===round.ids.length && ids.every((id,i)=>round.ids[i]===id)
  }
  function careerBlock(m:Lesson) {
    return c.career?.blocks.find(b=>b[2].includes(Number(m.id)));
  }

  function returnToOutline() {
    const block=careerBlock(c.moduleNow);
    if(block && c.career) showRole(c.career,c.career.blocks.indexOf(block));
    else c.catalog(c.scope);
  }
  function roleNavigation() {
    $("#topics").classList.remove("current");
    $("#professions").classList.add("current");
  }
  function careerView(role:Role):Career{
    return {
      key:role.key,name:role.name,result:role.result,path:c.routing.rolePath(role),
      blocks:role.blocks.map((block,index)=>{
        const modules=blockModules(block);
        return {
          name:block[0],goal:block[1],path:c.routing.rolePath(role,index),
          passed:draftStore.getItem("exam:"+blockKey(role,block))==="passed",vm:modules.some(m=>m.engine||m.kind),
          lessons:modules.map(m=>({
            title:m.title,path:c.routing.lessonPath(m,role),
            solved:m.items.filter(done).length,total:m.items.length
          }))
        };
      })
    };
  }

  function showProfessions() {
    c.career=null;
    openPage("professions");
    c.routing.record("/careers","Профессии");
    roleNavigation();
    renderCareers(campus,{careers:professions.map(careerView)});
  }

  function showRole(role:Role,index?:number) {
    openPage("program");
    c.routing.record(c.routing.rolePath(role,index),role.name);
    roleNavigation();
    c.career=role;
    renderCareers(campus,{
      role:careerView(role),index,remember:path=>c.routing.record(path,role.name),
      assess:c.state.reading ? undefined : (i,exam)=>assessment(role,role.blocks[i],exam)
    });
  }

  function enterLesson(m:Lesson) {
    return c.learn(m);
  }

  function assessment(role:Role,block:Block,exam:boolean) {
    if(c.session) {
      summary();
      return;
    }
    const ids=assessmentIds(block,exam);
    const labs=ids.map(id=>locate(byID(id)))
    const missing=[
      !c.state.kind&&labs.some(m=>m.kind)&&"kind",
      !c.state.engine&&labs.some(m=>m.engine)&&"вложенный Docker"
    ].filter(Boolean).join(" и ")
    const kind=exam?"Экзамен":"Проверка уровня";
    show(kind+" · "+block[0], "Заданий без подсказок — "+ids.length+". "+(exam ?
      "Для зачёта реши все за одну серию. Можно повторять проверки." :
      "В конце увидишь, какие уроки стоит повторить. Зачёт экзамена не выставляется."));
    renderRound(panel,{
      type:"assessment",exam,missing,reading:!!c.state.reading,
      tasks:ids.map(id=>({id,title:byID(id).title,independent:!!byID(id).assessmentOnly})),
      start:()=>transition(byID(ids[0]),practiceSession.create(kind,ids,true,{
        role:role.key,key:blockKey(role,block),exam
      }))
    });
  }

  function restoreSession(current?:string){
    const round=practiceSession.restore(roundStore,current,id=>!!course.task(id))
    c.session=round && validRound(round)?round:null
  }
  function codeKey(){
    return practiceSession.codeKey(c.session,c.item.id);
  }
  function watch(k = "brackets") {
    const frame = document.createElement("iframe");
    frame.title = "Интерактивный алгоритм";
    if (c.localAtlas)
      frame.srcdoc = c.localAtlas.replace('data-initial=""',
        'data-initial="'+(/^[a-z0-9_-]+$/i.test(k)?k:"brackets")+'"');
    else frame.src = "/static/atlas.html#" + (k || "brackets");
    $("#screen").replaceChildren(frame);
    viewer.showModal();
    c.routing.panel("atlas-"+(k||"brackets"));
  }
  viewer.onclose = () => $("#screen").replaceChildren();
  $("#back").onclick = () => viewer.close();
  $("#atlas").onclick = () => watch(c.item?.visual);
  $("#closeMap").onclick = () => modal.close();
  function show(title:string, description:string) {
    clearOverview();
    clearRound();
    const heading=document.createElement("h1"),intro=document.createElement("p")
    heading.textContent=title
    intro.textContent=description
    intro.className="intro"
    panel.replaceChildren(heading,intro)
    if (!modal.open) modal.showModal();
    modal.scrollTop = 0;
  }
  function markCheck(ok:boolean,solution?:string){
    if(c.session)practiceSession.record(roundStore,draftStore,c.session,c.item.id,ok,solution);
  }
  async function transition(t:Task, next:Round|null, advance=false) {
    if (c.busy || !t || (next && (next.ids[next.pos]!==t.id || !validRound(next)))) return;
    const autoStart = advance && c.run && c.run === c.passedRun;
    if (c.run) {
      if (!autoStart && !confirm("Сменить лабораторию и удалить её временные файлы?")) return;
      if (!(await c.action("stop"))) return;
    }
    // A reload on the catalogue leaves the old lab detached from the editor.
    // Never reuse its files when entering or leaving a practice round.
    if (c.routing.hasParked() && c.session?.start !== next?.start) {
      c.busy = true;
      try {
        if (!await c.routing.releaseParked()) return;
      } catch (error) {
        alert(error instanceof Error?error.message:String(error));
        return;
      } finally {
        c.busy = false;
        c.routing.flush();
      }
    }
    c.session=practiceSession.change(roundStore,draftStore,c.session,next);
    modal.close();
    search.value = "";
    c.resetItem();
    await c.select(t);
    if ((autoStart || c.session?.kind === "Дежурство") && !c.state.reading && !c.run && c.item === t) await c.action("start");
  }
  function openRoundTask(t:Task) {
    if (!c.session) return;
    const pos = c.session.ids.indexOf(t.id);
    if (pos < 0 || pos === c.session.pos) return;
    return transition(t, { ...c.session, pos }, pos === c.session.pos + 1);
  }
  function move(delta:number) {
    if (!c.session) return c.courseMove(delta);
    let pos = c.session.pos + delta;
    if (pos >= c.session.ids.length) return summary();
    if (pos >= 0) return transition(byID(c.session.ids[pos]), { ...c.session, pos }, delta === 1);
  }
  function summary() {
    if (!c.session || c.busy) return;
    const round=c.session;
    const tasks=round.ids.map((id,pos)=>({
      id,title:byID(id).title,passed:!!round.passed[id],current:pos===round.pos,
      checks:round.checks?.[id] ?? (round.legacyCounts ? undefined : 0),
      open:()=>pos===round.pos ? modal.close() : openRoundTask(byID(id))
    }));
    const complete=tasks.every(t=>t.passed);
    const assessment=round.assessment;
    const role=assessment && roleBy(assessment.role);
    const index=role && assessment ? role.blocks.findIndex(b=>blockKey(role,b)===assessment.key) : -1;
    const advance=role && complete && assessment?.exam && index>=0 && index+1<role.blocks.length;
    const gaps=assessment ? [...new Set(tasks.filter(t=>!t.passed && t.checks).map(t=>locate(byID(t.id))))] : [];
    show(round.kind+" · итоги","Нажми на задачу, чтобы вернуться к ней. Черновики редактора сохраняются до завершения серии.");
    renderRound(panel,{
      type:"summary",tasks,start:round.start,attempts:round.attempts,
      title:complete ? (assessment ? assessment.exam ? "Блок сдан" : "Можно переходить к экзамену" : "Все задачи решены") : "Остались нерешённые задачи",
      review:gaps.map(m=>({title:m.title,open:async()=>{
        if(!confirm("Завершить серию и перейти к уроку? Черновики серии удалятся."))return;
        await transition(c.item,null);
        if(!c.session){c.career=role??null;await c.learn(m)}
      }})),
      finishLabel:advance?"Завершить и открыть следующий блок":role?"Завершить и вернуться к блоку":"Завершить серию",
      finish:async()=>{
        if(!confirm("Завершить серию? Черновики серии удалятся. Прогресс и зачёты сохранятся."))return;
        await transition(c.item,null);
        if(!c.session && role)showRole(role,advance?index+1:index);
      }
    });
  }
  function roadmap() {
    if (!c.state || c.busy) return;
    show(
      "Карта обучения",
      "Выбери урок, чтобы открыть его. Связи подсказывают, какие темы пригодятся.",
    );
    renderRound(panel,{
      type:"map",
      lessons:c.state.modules.map(m=>({
        id:m.id,title:m.title,route:m.route,goal:m.routeGoal,requires:m.requires,
        solved:m.items.filter(done).length,total:m.items.length,
        environment:m.engine?"вложенный Docker":m.kind?"kind":""
      })),
      open:id=>{
        modal.close();
        c.scope=c.trackFor(moduleBy(id)).key;
        c.learn(moduleBy(id));
      }
    });
  }
  $("#path").onclick = roadmap;
  function setup(kind:string,preset?:string) {
    if (!c.state || c.busy) return;
    const duty = kind === "Дежурство",
      interview = kind === "Собеседование";
    show(
      kind,
      duty
        ? "Смена проходит без подсказок. Временная среда запускается при открытии инцидента."
        : "Серия без повторов с секундомером и отдельными черновиками. Успешные проверки идут в общий прогресс. Переходи дальше или вернись к пропущенным через итоги.",
    );
    if (c.session) {
      renderRound(panel,{type:"resume",open:summary});
      return;
    }
    renderRound(panel,{
      type:"practice",duty,interview,preset,
      lesson:id=>{
        const m=moduleBy(id)
        if(!m||c.busy)return
        modal.close()
        if(!c.career?.blocks.some(block=>block[2].includes(Number(id))))c.career=null
        c.scope=c.trackFor(m).key
        c.learn(m)
      },reading:!!c.state.reading,drafts:draftStore,
      catalog:{
        modules:c.state.modules,tracks:c.tracks,progress:c.state.progress,engine:c.state.engine,kind:c.state.kind,
        current:document.body.classList.contains("portal")?undefined:c.moduleNow?.id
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
      clearRound();
      clearOverview();
    }
  });
  function inspectLab(){
    if(!c.run||c.busy)return;
    show("Стенд · "+c.item.title,"Статус running означает, что процесс запущен. Готовность сервиса проверь отдельно из терминала.");
    renderOverview(panel,{
      load:c.overview,services:c.item.services||[],kind:!!c.item.kind,
      capstone:!!c.moduleNow.capstone,env:c.moduleNow.env
    });
  }

  return {modal,loadCourse,locate,byID,moduleBy,roleBy,blockModules,blockKey,professions,careerView,careerBlock,
    assessmentIds,assessment,showRole,showProfessions,enterLesson,returnToOutline,restoreSession,
    watch,codeKey,transition,markCheck,openRoundTask,move,summary,setup,inspectLab,roadmap}
}
