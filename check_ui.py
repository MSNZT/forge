"""Check the real frontend with a read-only fixture and an isolated browser profile."""
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from course import modules
from school import school

# The navigation tests need the complete course, even for one lesson.
lesson_ids = set(sys.argv[1:]) or {m["id"] for m in modules}
unknown = lesson_ids - {m["id"] for m in modules}
if unknown:
    raise SystemExit("Нет таких уроков: " + ", ".join(sorted(unknown)))

root = Path(__file__).parent / "static"
browser = os.getenv("CHROME") or next((p for p in [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")
] if p and Path(p).is_file()), None)
if not browser:
    raise SystemExit("Для проверки интерфейса нужен Chrome или Chromium. Укажи путь в CHROME.")

script = """
<script>
const errors = [];
let checking="Общие сценарии";
const runtimeError=message=>errors.push(checking+" · "+location.pathname+" · "+message);
window.addEventListener("error", e => runtimeError(e.message));
window.addEventListener("unhandledrejection", e => runtimeError(String(e.reason)));
window.addEventListener("load", async () => {
  const expect = (ok, msg) => {if (!ok) throw Error(msg)};
  // These controls have opaque sRGB backgrounds in the lesson theme.
  const readable = el => {
    const css = getComputedStyle(el);
    const luminance = color => {
      const [r,g,b] = color.match(/[0-9]+/g).slice(0,3).map(n=>{
        const c = n/255;
        return c<=0.04045 ? c/12.92 : ((c+0.055)/1.055)**2.4;
      });
      return .2126*r + .7152*g + .0722*b;
    };
    const f=luminance(css.color), b=luminance(css.backgroundColor);
    expect((Math.max(f,b)+.05)/(Math.min(f,b)+.05)>=4.5 && css.opacity==="1",
      "Контраст кнопки «"+el.textContent+"» "+css.color+" / "+css.backgroundColor);
  };
  const failedLessons=new Set();
  const finish=()=>{
    if(!errors.length){
      document.body.replaceChildren(document.createTextNode("FORGE_UI_OK"));
      return;
    }
    const retry=failedLessons.size ? "\\nПовтор страниц с ошибками · bash dev.sh check ui "+[...failedLessons].join(" ") : "";
    document.body.replaceChildren(document.createTextNode("UI_ERROR Ошибок при проверке интерфейса — "+errors.length+"\\n"+errors.join("\\n\\n")+retry));
  };
  async function checkPart(id,label,fn){
    checking=id+" · "+label;
    const before=errors.length;
    try{await fn()}
    catch(e){runtimeError(e.stack||String(e))}
    if(errors.length===before)return true;
    failedLessons.add(id);
    return false;
  }
  async function press(panel,label){
    const button=[...panel.querySelectorAll("button")].find(b=>b.textContent.trim()===label);
    expect(button && !button.disabled,"Нет доступной кнопки «"+label+"»");
    button.click();
    await Promise.resolve();
  }
  function snapshot(panel,key,expected){
    const row=[...panel.querySelectorAll("tbody tr")].find(r=>r.querySelector("th[scope=row]")?.textContent===key);
    const actual=row?.querySelector("td")?.textContent;
    expect(actual===expected,key+" · ожидалось "+expected+", получено "+(actual??"строка отсутствует"));
  }
  async function selectValue(field,value){
    expect(field && !field.disabled,"Недоступно поле для выбора "+value);
    field.value=value;
    field.dispatchEvent(new Event("change",{bubbles:true}));
    await Promise.resolve();
    expect(field.value===value,"Выбор "+value+" · получено "+field.value);
  }
  try {
    expect(item?.id==="01-pwd" && $("#read").dataset.mode==="notes" && career?.key==="backend","Вход по прямой ссылке");
    // Exercise the session controller without changing a real container or user drafts.
    {
      const originalFetch=window.fetch, originalConfirm=window.confirm;
      const noOp=()=>{}, requests=[], responses=[], messages=[];
      let locked=false,instance=null,connected=0,activity=0,stale=false,hasDraft=true;
      const target=()=>({id:"test",key:"test-draft",run:instance,token:"fixture"});
      const controller=ForgeTask.laboratory({
        target,busy:()=>locked,lock:v=>{locked=v},release:()=>true,flush:noOp,
        file:()=>"solution.go",editing:()=>false,source:()=>"original",hasDraft:()=>hasDraft,
        load:()=>{throw Error("Загрузка поверх черновика")},saved:noOp,
        preparing:noOp,stage:noOp,message:text=>messages.push(text),
        switched:data=>{instance=data.run},connect:()=>connected++,expired:()=>{instance=null},
        restoreEditor:noOp,update:noOp,activity:()=>activity,
        checked:(data,file,outdated)=>{stale=outdated}
      },{getItem:()=>null,setItem:noOp});
      try{
        window.fetch=async (url,options)=>{
          requests.push([url,options.headers]);
          const [status,data]=responses.shift();
          return new Response(JSON.stringify(data),{status});
        };
        window.confirm=()=>false;
        responses.push([428,{message:"VM",approval:"first"}]);
        expect(!await controller.action("start") && !locked && !connected,"Отмена запуска стенда");
        window.confirm=()=>true;
        responses.push([428,{message:"VM",approval:"second"}],[200,{run:"A",revision:"one"}]);
        const start=controller.action("start");
        expect(!await controller.action("start"),"Двойное нажатие запуска");
        expect(await start && requests.length===3 && requests[2][1]["X-Approval"]==="second" &&
          connected===1 && controller.revision==="one","Повтор запроса с подтверждением");
        responses.push([200,{ok:true,output:"7"}]);
        const example=await controller.example("package main");
        expect(example.output==="7" && requests.at(-1)[0]==="/example/test" &&
          requests.at(-1)[1]["X-Run"]==="A" && controller.revision==="one" && !locked,"Отдельный запуск примера");
        responses.push([200,{ok:true}]);
        const check=controller.action("check");
        activity++;
        expect(await check && stale,"Ввод в терминале во время проверки");
        responses.push([200,{run:"A"}]);
        expect(await controller.action("start") && connected===2 && !responses.length,"Возврат с черновиком");
        hasDraft=false;
        responses.push([200,{run:"A"}],[409,{expired:true,error:"expired"}]);
        expect(!await controller.action("start") && connected===2 && !instance && !locked &&
          messages.at(-1)==="expired","Просроченная среда не открывает терминал");
      }finally{
        window.fetch=originalFetch;
        window.confirm=originalConfirm;
      }
    }
    expect($("#crumb [aria-current=page]")?.textContent==="Заметки" &&
      $("#crumb a")?.dataset.forge.startsWith("/careers/backend"),"Путь к уроку с профессией");
    const more=$("#more");
    more.focus();
    more.dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowDown",bubbles:true,cancelable:true}));
    expect(!$("#drawer").hidden && document.activeElement===$("#drawer button"),"Клавиатура открывает режимы");
    document.activeElement.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true,cancelable:true}));
    await Promise.resolve();
    expect($("#drawer").hidden && document.activeElement===more,"Возврат фокуса из меню");
    const outlineSearch=$("#outline #search");
    const outlineTitle=$("#outline .unitTitle.current");
    expect(outlineTitle?.getAttribute("aria-expanded")==="true","Открыт текущий урок");
    expect($("#outline .lessonReading")?.dataset.forge.includes("/theory"),"Ссылка на теорию");
    outlineSearch.value=moduleNow.title;
    outlineSearch.dispatchEvent(new Event("input",{bubbles:true}));
    expect($("#outline .unitTitle.current") && $("#outline .sub.active"),"Поиск по названию урока");
    outlineSearch.value="";
    outlineSearch.dispatchEvent(new Event("input",{bubbles:true}));
    {
      const divider=$("#divider"), terminal=$("#terminal"), editor=$("#source");
      const original=divider.getAttribute("aria-valuenow");
      const moveGrip=(key,expected)=>{
        divider.dispatchEvent(new KeyboardEvent("keydown",{key,bubbles:true,cancelable:true}));
        expect(divider.getAttribute("aria-valuenow")===String(expected),"Ширина урока "+key);
      };
      moveGrip("Home",32);
      moveGrip("ArrowLeft",32);
      moveGrip("End",63);
      moveGrip("ArrowRight",63);
      moveGrip("Enter",45);
      expect(terminal===$("#terminal") && editor===$("#source"),"Разделитель сохраняет рабочую область");
      expect(original==="45" && $("#notes").getAttribute("aria-pressed")==="true","Восстановление вкладки заметок");
    }
    const menuButton=$("#menu"), wasOpen=menuButton.getAttribute("aria-expanded");
    menuButton.click();
    expect(menuButton.getAttribute("aria-expanded")!==wasOpen,"Переключение содержания");
    if(wasOpen==="false") $("#collapseOutline").click();
    else menuButton.click();
    expect(menuButton.getAttribute("aria-expanded")===wasOpen,"Восстановление содержания");
    catalog();
    expect(document.querySelectorAll(".studyPlan li a[data-forge]").length===3,"Прямые ссылки плана");
    expect(!document.querySelector("#myCourse"), "Лишняя вкладка");
    expect(document.querySelectorAll(".trackCard").length === tracks.length, "Каталог");
    expect(!tracks.some(t=>t.key==="python") && !state.modules.some(m=>[19,20,23,24,25,26,27,28,29,30,33].includes(+m.id)), "Состав каталога");
    {
      const dash=$("#campus .studyDashboard");
      expect(dash?.querySelector(".focusLesson .cta") && dash.querySelector(".studyPlan"),"Продолжение и маршрут");
      const groups=[...document.querySelectorAll(".groupPicker button")];
      expect(groups.length>2 && groups[0].getAttribute("aria-pressed")==="true","Выбор группы");
      const seen=new Set();
      for(const tab of groups.slice(1)){
        tab.click();await Promise.resolve();
        const cards=[...document.querySelectorAll(".courseGroups .trackCard")];
        expect(tab.getAttribute("aria-pressed")==="true" && cards.length>0,"Направления · "+tab.textContent);
        for(const card of cards){
          expect(!seen.has(card.dataset.track),"Повтор направления в группах "+card.dataset.track);
          seen.add(card.dataset.track);
        }
      }
      groups[0].click();await Promise.resolve();
      expect(seen.size===tracks.length && document.querySelectorAll(".trackCard").length===tracks.length,"Все направления после сброса");
    }
    for(const expression of [
      "total = total + 150", "80 × 3 = 240", "price * count + fee", "total := 850",
      "total >= 1000", "n - 1", "x!=0 && x<=42", "make([]int, 0, len(src))",
      "items[i+1]", "git diff --cached -- version", "go test -count=1 -v ./...",
      "SELECT id, amount FROM orders WHERE amount >= 100", "echo hello > greeting.txt",
      "cat 'a b.log' | grep -c error", "echo $?", "docker compose up -d",
      "3.5 * (2 + 4)", "fee", "1000", "стоимость = 80 × 3"
    ]){
      const line=document.createElement("p");
      const original="Пример. "+expression+". Следующий шаг.";
      line.textContent=original;
      formatLessonText(line);
      formatLessonText(line);
      expect(line.textContent===original && line.querySelectorAll("code").length===1 &&
        line.querySelector("code").textContent===expression, "Подсветка выражения "+expression);
    }
    const idle = () => new Promise(resolve=>setTimeout(resolve,30));
    const jump = async delta => {
      const finish = new Promise(resolve=>window.addEventListener("popstate",resolve,{once:true}));
      history.go(delta);
      await finish; await idle();
    };
    const search=$(".courseLibrary input");
    search.value="compareandswap";
    search.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
    const jumpToTheory=$('.courseLibrary .searchLesson[href*="/learn/37-"]');
    expect(jumpToTheory?.querySelector("mark"),"Поиск по тексту Go");
    jumpToTheory.click();
    await idle();
    expect($("#read .foundPassage")?.textContent.includes("CompareAndSwap"),"Переход к совпадению");
    await jump(-1);
    expect($(".courseLibrary input")?.value==="compareandswap" && $(".courseLibrary .searchLesson mark"),
      "Назад восстанавливает запрос и результаты");
    await jump(1);
    expect($("#read .foundPassage")?.textContent.includes("CompareAndSwap"),"Вперёд возвращает совпадение");
    catalog();
    document.querySelector('a[href="/tracks/linux"]').click();
    await idle();
    expect(location.pathname==="/tracks/linux","Адрес направления");
    const linuxTasks=tracks.find(t=>t.key==="linux").ids.flatMap(moduleByItems);
    expect(document.querySelectorAll(".unitTask").length===linuxTasks.length,"Все задачи направления");
    const lessonSearch=$(".courseFilters input");
    function setSearch(value){
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(lessonSearch,value);
      lessonSearch.dispatchEvent(new Event("input",{bubbles:true}));
    }
    setSearch(byID("01-pwd").title);
    await idle();
    expect($(".unitTask[href='/learn/01-pwd/task']"),"Поиск задачи в программе");
    setSearch("");
    await idle();
    $(".courseFilters button").click();
    await idle();
    expect(document.querySelectorAll(".unitTask").length===linuxTasks.filter(t=>!done(t)).length,"Фильтр нерешённых задач");
    $(".courseFilters button").click();
    await idle();
    document.querySelector(".unitTheory").click();
    await idle();
    expect(location.pathname==="/learn/01-pwd/theory","Адрес урока");
    $("#notes").click();
    expect(location.pathname==="/learn/01-pwd/notes","Адрес заметок");
    const noteField=$("#read .writingPanel textarea");
    noteField.value="Путь к каталогу";
    noteField.dispatchEvent(new Event("input",{bubbles:true}));
    await jump(-1);
    expect($("#read").dataset.mode==="theory","Назад к теории");
    await jump(1);
    expect($("#read").dataset.mode==="notes","Вперёд к заметкам");
    expect($("#read .writingPanel textarea").value==="Путь к каталогу","Заметка при возврате");
    read("recap");
    const compareAnswer=$("#read .writingPanel .thinkAction");
    expect(compareAnswer.disabled,"Разбор после самостоятельного ответа");
    const ownAnswer=$("#read .writingPanel textarea");
    ownAnswer.value="Мой ответ";
    ownAnswer.dispatchEvent(new Event("input",{bubbles:true}));
    await idle();
    compareAnswer.click();
    await idle();
    expect($("#read .writingPanel h3")?.textContent==="Разбор","Открытие разбора");
    expect(!$("#read .nextPractice"),"До завершения урока тренировка не предлагается");
    {
      const previous=state.progress;
      try{
        state.progress=Object.fromEntries(moduleNow.items.map(t=>[t.id,[1,1]]));
        read("recap");
        const train=$("#read .nextPractice button");
        expect(train,"Тренировка после последнего задания");
        train.click();
        expect($("#hub .topicPicker select").value===moduleNow.id && !$("#hub .roundSetup .primary").disabled,
          "Из итога тренируем только текущий урок");
        modal.close();
      }finally{state.progress=previous;read("recap")}
    }
    roadmap();
    expect(document.querySelectorAll("#hub .road .node").length===state.modules.length,"Карта всех уроков");
    modal.close();
    $("#professions").click();
    expect(document.querySelectorAll(".roleCard").length === 2, "Профессии");
    for(const lesson of state.modules){
      expect(moduleBy(lesson.id)===lesson,"Индекс уроков "+lesson.id);
      for(const task of [...lesson.items,...(lesson.assessments||[])]){
        expect(byID(task.id)===task && locate(task)===lesson,"Индекс заданий "+task.id);
      }
    }
    for (const role of professions) {
      expect(new Set(role.blocks.map(b=>blockKey(role,b))).size===role.blocks.length,"Ключи зачётов "+role.key);
      showRole(role);
      expect(!$("#campus details") && document.querySelectorAll(".phase").length === role.blocks.length,role.key);
      const resumeLesson=role.blocks.flatMap(blockModules).find(m=>!m.items.every(done));
      if(resumeLesson) expect($("#campus .careerResume .cta")?.dataset.forge===routing.lessonPath(resumeLesson,role),"Продолжение маршрута "+role.key);
      expect($("#campus .programBar select").options.length===role.blocks.length+1,"Навигация по программе "+role.key);
      expect(document.querySelectorAll("#campus .blockActions button").length===2*role.blocks.length,"Проверки блоков "+role.key);
      for (const block of role.blocks) {
        const ids=[...assessmentIds(block,false),...assessmentIds(block,true)];
        expect(new Set(ids).size === ids.length, "Повтор задачи "+block[0]);
        for(const exam of [false,true]){
          const selected=assessmentIds(block,exam), lessons=blockModules(block);
          expect(selected.length===lessons.length,"Состав проверки "+block[0]);
          selected.forEach((id,i)=>{
            const task=byID(id);
            expect(task && locate(task)===lessons[i] && task.assessmentOnly===(exam?"exam":"entry") &&
              !lessons[i].items.includes(task) && !task.answer,"Самостоятельная проверка "+id);
          });
        }
      }
    }
    for(const [roleKey,firstId,count] of [["backend",1,10],["backend",9,6],["backend",34,4],["backend",102,4],["backend",106,9],["backend",36,2],["backend",10,8],["backend",134,2],["backend",94,4],["backend",99,3],["platform",1,3],["platform",4,3],["platform",7,5],["platform",10,6],["platform",9,6],["platform",102,5],["platform",153,2],["platform",152,1],["platform",154,1],["backend",155,1],["backend",156,1]]){
      const block=roleBy(roleKey).blocks.find(b=>b[2][0]===firstId);
      expect(block,"Блок программы "+roleKey+" / "+firstId);
      for(const exam of [false,true]){
        const ids=assessmentIds(block,exam);
        expect(ids.length===count && ids.every(id=>byID(id).assessmentOnly===(exam?"exam":"entry") && !byID(id).answer),"Отдельные проверки "+block[0]);
      }
    }
    {
      const progress={}, catalogData={...state,tracks,progress};
      const practice=ForgeTask.practice;
      const recommended=duty=>practice.candidates(catalogData,duty,{area:"ready",topic:"completed",pool:"all"});
      const pass=id=>{for(const t of moduleBy(id).items)progress[t.id]=[1,1]};
      const first=moduleBy("76").items;
      for(const task of first.slice(1))progress[task.id]=[1,1];
      progress[first[0].id]=[2,0];
      expect(!recommended(false).length,"Незавершённый урок не входит в рекомендации");
      pass("76");
      expect(recommended(false).join(",")===first.map(t=>t.id).join(","),"Практика по завершённому уроку Go");
      const shifts=practice.shifts(state.modules,progress,catalogData);
      expect(shifts.length===8 && !recommended(true).length,"Go не открывает инциденты");
      for(const shift of shifts){
        const required=moduleBy(shift.id).requires;
        expect(required.length && required.every(id=>moduleBy(id)),"Подготовка смены "+shift.title);
        const ids=moduleBy(shift.id).items.map(t=>t.id).filter(id=>id!=="145-load");
        for(const id of required.slice(1))pass(id);
        expect(!recommended(true).some(id=>ids.includes(id)),"Смена до завершения подготовки "+shift.title);
        pass(required[0]);
        if(shift.id==="154"){
          const disabled={...catalogData,kind:false};
          const status=practice.shifts(state.modules,progress,disabled).find(s=>s.id==="154");
          expect(!status.ready && status.blocked.includes("kind") &&
            !practice.candidates(disabled,true,{area:"ready",topic:"completed",pool:"all"}).some(id=>ids.includes(id)),"Смена без kind");
        }
        const ready=recommended(true);
        expect(ids.length && ids.every(id=>ready.includes(id)) && !ready.includes("145-load"),"Подготовленная смена "+shift.title);
        for(const id of Object.keys(progress))delete progress[id];
      }
      const previous=state.progress;
      try{
        state.progress=progress;
        pass("76");
        catalog();
        const card=$("#campus .nextPractice button");
        expect(card && document.querySelectorAll("#campus .nextPractice button").length===1,"Рекомендация после первого урока");
        card.click();
        expect($("#hub .topicPicker select").value==="completed"&&!$("#hub .roundSetup .primary").disabled,"Практика из каталога");
        modal.close();
        moduleBy("61").requires.forEach(pass);
        catalog();
        expect(document.querySelectorAll("#campus .nextPractice button").length===2,"Рекомендация первого дежурства");
        setup("Дежурство");
        expect($("#hub [data-shift='61'][data-ready=true]")&&!$("#hub .roundSetup .primary").disabled,"Доступна смена HTTP");
        modal.close();
      }finally{state.progress=previous;catalog()}
    }
    for(const mode of ["Практика","Собеседование","Дежурство"]){
      setup(mode);
      const fields=document.querySelectorAll("#hub .roundSetup select");
      expect(fields.length===(mode==="Дежурство"?2:4),"Настройки серии "+mode);
      const startSeries=$("#hub .roundSetup .primary");
      expect(startSeries.disabled===(mode!=="Собеседование"),"Начальная подборка без прогресса · "+mode);
      if(mode==="Практика"){
        expect(fields[0].value==="completed" && fields[2].value==="yes","По умолчанию тренируем пройденное самостоятельно");
        await selectValue(fields[0],"go");
        expect(!startSeries.disabled,"Ручной выбор Go до завершения урока");
      }
      if(mode==="Собеседование"){
        const picker=$("#hub .oral select");
        expect(picker.options.length===10,"Десять устных кейсов");
        const chooseCase=async i=>{
          picker.value=String(i);
          picker.dispatchEvent(new Event("change",{bubbles:true}));
          await Promise.resolve();
        };
        const reveal=async()=>{
          $("#hub .oralStep").click();
          await Promise.resolve();
        };
        const original=draftStore.getItem("oral-0");
        try{
          const field=$("#hub .oral textarea");
          field.value="Идемпотентность платежа";
          field.dispatchEvent(new Event("input",{bubbles:true}));
          await Promise.resolve();
          for(let i=0;i<10;i++){
            await chooseCase(i);
            expect(!$("#hub .oralFollow")&&!$("#hub .oralReview"),"Самостоятельный ответ "+i);
            await reveal();
            expect($("#hub .oralFollow")&&!$("#hub .oralReview"),"Уточнение до разбора "+i);
            await reveal();
            expect($("#hub .oralReview p").textContent.length>100,"Разбор кейса "+i);
          }
          await chooseCase(0);
          expect($("#hub .oral textarea").value==="Идемпотентность платежа","Черновик устного ответа");
        }finally{
          if(original===null)draftStore.removeItem("oral-0");
          else draftStore.setItem("oral-0",original);
        }
      }
      if(mode==="Дежурство"){
        // A controlled select is restored on each React commit. Change one field at a time.
        const changeField=async (index,value)=>{
          fields[index].value=value;
          fields[index].dispatchEvent(new Event("change",{bubbles:true}));
          await Promise.resolve();
          expect(fields[index].value===value,"Выбор поля "+index+" → "+value);
        };
        const checkout=moduleBy("145").items.filter(t=>t.id!=="145-load");
        const checkShift=size=>{
          const message=$("#hub .roundCount").textContent;
          const expected=checkout.length<size?checkout.length+" из "+size:"В серии — "+size+".";
          expect(fields[0].value==="145" && fields[1].value===String(size) && message.includes(expected),
            "Размер смены Checkout, ожидалось «"+expected+"», получено «"+message+"»");
        };
        expect(fields[0].value==="ready" && $("#hub .prepLinks button"),"Подготовка перед первой сменой");
        await changeField(0,"145");
        expect(!startSeries.disabled,"Ручной выбор смены до завершения подготовки");
        checkShift(1);
        await changeField(1,"12");
        checkShift(12);
        await changeField(0,"both");
        await changeField(1,"3");
        await changeField(0,"145");
        checkShift(3);
        const ids=ForgeTask.practice.candidates({...state,tracks},true,{area:"145",pool:"all",topic:"go"});
        expect(ids.length===checkout.length && checkout.every(t=>ids.includes(t.id)),"Только инциденты Checkout");
      }
    }
    modal.close();
    const entryRole=roleBy("backend");
    for(const exam of [false,true]){
      const ids=assessmentIds(entryRole.blocks[0],exam);
      expect(ids.length===4 && ids.every(id=>byID(id).assessmentOnly===(exam?"exam":"entry")),"Отдельные задачи Go");
      assessment(entryRole,entryRole.blocks[0],exam);
      expect(document.querySelectorAll("#hub .assessmentList li").length===ids.length,"Состав проверки Go");
      modal.close();
      const round={kind:"Проверка",ids,pos:0,start:Date.now(),attempts:0,passed:{},blind:true,
        assessment:{role:"backend",key:blockKey(entryRole,entryRole.blocks[0]),exam}};
      await transition(byID(ids[0]),round);
      expect($("#theory").hidden && !$("#read .clues") && !byID(ids[0]).answer,"Нет решения на экране");
      markCheck(false);
      const savedRound=ForgeTask.practice.restore(roundStore,ids[0],byID);
      expect(savedRound?.checks[ids[0]]===1 && savedRound.assessment.exam===exam,"Восстановление проверки после обновления");
      expect(!ForgeTask.practice.restore(roundStore,ids[1],byID),"Серия не открывается на чужой задаче");
      const valid=roundStore.getItem("forge-round-3");
      try{
        for(const changed of [
          {...savedRound,assessment:{...savedRound.assessment,exam:!exam}},
          {...savedRound,assessment:{...savedRound.assessment,key:"removed-block"}},
          {...savedRound,ids:ids.slice(0,-1)},
          {...savedRound,assessment:undefined}
        ]){
          roundStore.setItem("forge-round-3",JSON.stringify(changed));
          restoreSession(ids[0]);
          expect(session===null,"Нельзя восстановить изменённый состав проверки "+exam);
        }
      }finally{
        roundStore.setItem("forge-round-3",valid);
        restoreSession(ids[0]);
      }
      expect(session?.checks[ids[0]]===1 && session.assessment.exam===exam,"Возврат к действующей проверке");
      expect($("#read #clock")?.textContent.split(":").length===3,"Часы серии");
      summary();
      expect($("#hub .roundSummary [data-state=retry]") && document.querySelectorAll("#hub .roundSummary [data-state=pending]").length===ids.length-1,"Ошибки и задачи без попыток");
      $("#hub .roundSummary .primary").click();
      expect(!modal.open && item.id===ids[0],"Возврат к нерешённой задаче");
      await openRoundTask(byID(ids[1]));
      expect(session?.pos===1 && item.id===ids[1] && session.assessment.exam===exam,"Переход без выхода из серии");
      markCheck(true);
      summary();
      expect(session.checks[ids[0]]===1 && session.checks[ids[1]]===1 && $("#hub .roundSummary [data-state=done]"),"Счётчики проверок по задачам");
      modal.close();
      await transition(moduleBy("76").items[0],null);
    }
    catalog();
    const reserveKey = "forge-passed-60-reserve";
    draftStore.setItem(reserveKey,"ordinary-draft");
    const block60 = entryRole.blocks.find(b=>b[2].includes(60));
    for(const exam of [false,true]){
      const ids=assessmentIds(block60,exam);
      const id=exam?"60-exam":"60-entry";
      expect(ids.length===1 && ids[0]===id,"Отдельный проект бронирования "+id);
      await transition(byID(id), {
        kind:exam?"Экзамен":"Проверка уровня",ids,pos:0,start:Date.now(),attempts:0,passed:{},blind:true,
        assessment:{role:"backend",key:blockKey(entryRole,block60),exam}
      });
      markCheck(false);
      session=null;
      restoreSession(id);
      expect(session?.checks[id]===1 && session.assessment.exam===exam,"Восстановление проекта "+id);
      expect(!$("#read .previousWork") && !$("#read .clues"),"Подсказки скрыты "+id);
      await transition(moduleBy("76").items[0],null);
    }
    await transition(byID("60-final"),null);
    expect($("#read .previousWork pre")?.textContent==="ordinary-draft","Сохранённое решение доступно в практике");
    await transition(moduleBy("76").items[0],null);
    expect(draftStore.getItem(reserveKey)==="ordinary-draft", "Экзамен не изменил обычное решение");
    draftStore.removeItem(reserveKey);
    catalog();
    const consoleNode = $(".console");
    {
      const host=document.createElement("div");
      const chapters=["42","47"].map(moduleBy);
      const key="independent-"+chapters[0].items[0].id;
      const previous=localStorage.getItem(key);
      const release=ForgeTask.mountBook(host,{chapters,visuals:{},open:()=>{},format:formatLessonText,decorate:formatProse});
      try{
        const pick=async i=>{
          const nav=host.querySelector("select");
          nav.selectedIndex=i;
          nav.dispatchEvent(new Event("change",{bubbles:true}));
          await Promise.resolve();
          expect(host.querySelector(".algoExperiment")?.dataset.lab===chapters[i].id,"Схема главы "+i);
        };
        await pick(0);
        const box=()=>host.querySelector("article input");
        const checked=box().checked;
        box().click();
        await Promise.resolve();
        for(let i=0;i<3;i++){
          expect(!host.querySelector("[data-solution]"),"Ответ скрыт до запроса");
          host.querySelector(".bookHint").click();
          await Promise.resolve();
        }
        expect(host.querySelector("[data-solution]")?.textContent===chapters[0].items[0].answer,"Эталон в книге");
        await pick(1);
        await pick(0);
        expect(box().checked!==checked && !host.querySelector("[data-solution]"),"Возврат к главе");
      }finally{
        release();
        if(previous===null)localStorage.removeItem(key);
        else localStorage.setItem(key,previous);
      }
    }
    {
      const host=document.createElement("div");
      const keys=Object.keys(ForgeTask.visuals);
      expect(keys.length>=33,"Состав атласа");
      for(const key of keys){
        const release=ForgeTask.mountAtlas(host,key);
        try{
          const get=selector=>host.querySelector(selector);
          expect(get("#algo").value===key && get("#count").textContent && !get("[role=alert]"),"Пример атласа "+key);
          expect(!get(".atlasReview [role=status]"),"Ответ скрыт "+key);
          get(".atlasReview button").click();
          await Promise.resolve();
          expect(get(".atlasReview [role=status] p")?.textContent.length>60,"Разбор атласа "+key);
          if(key==="balance"){
            const slider=get("#slider");
            slider.value=slider.max;
            slider.dispatchEvent(new Event("input",{bubbles:true}));
            await Promise.resolve();
            expect(get("#figure .row:last-child .cell.bad") && get("#comment").textContent.includes("false") &&
              [...host.querySelectorAll(".cell.bad")].some(c=>c.textContent==="-1"),"Отрицательный баланс при лишней закрывающей скобке");
          }
          if(key==="binary"){
            const input=get("#data");
            Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(input,"4 1 3");
            input.dispatchEvent(new Event("input",{bubbles:true}));
            await Promise.resolve();
            get("form").dispatchEvent(new Event("submit",{bubbles:true,cancelable:true}));
            await Promise.resolve();
            expect(get("[role=alert]") && get("#slider").disabled && get("#next").disabled,"Неверный порядок чисел");
            get("#reset").click();
            await Promise.resolve();
            expect(!get("[role=alert]") && !get("#slider").disabled,"Сброс ошибки атласа");
          }
        }finally{release()}
      }
    }
    const requestedLessons = new Set(window.forgeCheckLessons);
    const lessons = state.modules.filter(m => requestedLessons.has(m.id));
    expect(lessons.length === requestedLessons.size && lessons.length, "Выбор уроков для Chrome");
    for (const m of lessons) {
      const title=m.title;
      if(!await checkPart(m.id,title+" · открытие",async()=>{
        await learn(m);
        expect(moduleNow===m && item,"Не удалось открыть урок");
      }))continue;
      await checkPart(m.id,title+" · теория",async()=>checkTheory(m));
      await checkPart(m.id,title+" · задание и вкладки",async()=>checkTabs(m));
    }
    async function checkTheory(m){
      expect($("#read").dataset.mode === "theory" && moduleNow === m, m.id);
      const indexLinks=$("#outline .unitTitle.current")?.nextElementSibling.querySelectorAll(".readingIndex button");
      expect(indexLinks?.length && indexLinks[0].textContent==="Начало урока","Оглавление "+m.id);
      if(indexLinks.length>1){
        const originalItem=item;
        indexLinks[1].click();
        expect($("#read").contains(document.activeElement) && document.activeElement.textContent===indexLinks[1].textContent,
          "Переход к разделу "+m.id);
        indexLinks[0].click();
        expect($("#read").scrollTop===0 && item===originalItem && $(".console")===consoleNode,"Возврат к началу "+m.id);
      }
      if (m.opening) {
        const opening=$("#read .lessonOpening");
        expect(opening && !$("#read .readingOutline") && (opening.compareDocumentPosition($("#read .primer")) & Node.DOCUMENT_POSITION_FOLLOWING),"Введение до первого вопроса "+m.id);
        // Model controls change the illustration. All authored text must already be visible.
        expect(opening.offsetHeight && !opening.querySelector("details"),"Открытое введение "+m.id);
        for (const button of opening.querySelectorAll("button")) {
          expect(button.matches(".runtimeLab .runtimeChoices > button, .runtimeLab .traceControls > button, .snippetBar > button.copyCode, .tryGo > div > button, .sqlExample > div > button"),
            "Неожиданная кнопка во введении "+m.id+" · "+button.textContent);
        }
        const blocks = [...opening.querySelectorAll(":scope > h3, :scope > p, :scope > pre, :scope > .codeWindow > pre")];
        const expected = m.opening.flat().filter(Boolean);
        expect(blocks.length===expected.length,"Число блоков введения "+m.id+" · "+blocks.length+" вместо "+expected.length);
        blocks.forEach((block,i)=>{
          const text=expected[i], css=getComputedStyle(block);
          expect(block.offsetHeight && css.visibility==="visible" && css.opacity!=="0" && !block.closest("[hidden]"),
            "Скрытый блок введения "+m.id+" · "+(i+1));
          expect(block.textContent===(text.startsWith(">") ? text.slice(text.indexOf(" ")+1) : text),
            "Текст введения "+m.id+" · "+(i+1));
        });
        expect(lessonText.find(m,m.opening[0][1].slice(0,32)),"Поиск по введению "+m.id);
      }
      expect(!$("#read .caseStudy .explanation"),"Сначала условие "+m.id);
      $("#read .caseStudy button").click();
      const quiz = $("#read .reasoning");
      expect(!quiz.querySelector('[role=status]').textContent,"Прогноз "+m.id);
      quiz.querySelectorAll("button")[m.intro.correct].click();
      await Promise.resolve();
      expect(quiz.textContent.includes(m.intro.why),"Обратная связь "+m.id);
      const study = $("#read .caseStudy .explanation");
      expect(study && !$("#read details") && study.textContent === m.caseStudy.explanation, "Разбор " + m.id);
      if (m.readingSections) {
        expect($("#read [data-lab]")?.dataset.lab === m.id, "Схема урока " + m.id);
        expect($("#read [data-lab] output").textContent.length > 10, "Вывод опыта " + m.id);
      }
      if(m.id==="81"){
        const model=$("#read .virtualHost");
        const host=model.querySelector('select[aria-label="Имя сайта"]');
        const path=model.querySelector('select[aria-label="Путь запроса"]');
        // Match the server in backend/foundation.py independently of the React component.
        const responses=new Map([
          ["api.test/health","200 · ready"],["admin.test/health","200 · admin-ready"],
          ["api.test/orders","503 · busy"],["api.test/empty","204 ·"]
        ]);
        for(const name of ["admin.test","api.test","127.0.0.1"]){
          await selectValue(host,name);
          for(const url of ["/health","/orders","/empty","/missing"]){
            await selectValue(path,url);
            const route=name+url;
            const expectedRequest="GET "+url+" HTTP/1.1\\nHost: "+name+":8080";
            const actualRequest=model.querySelector("[data-http-request]")?.textContent;
            const expectedReply=responses.get(route)??"404 · missing";
            const reply=model.querySelector("output")?.textContent;
            expect(actualRequest===expectedRequest,"Запрос "+route+" · ожидалось "+JSON.stringify(expectedRequest)+", получено "+JSON.stringify(actualRequest));
            expect(reply?.startsWith(expectedReply),"Ответ "+route+" · ожидалось "+expectedReply+", получено "+reply);
          }
        }
      }
      if(m.id==="75"){
        const model=$("#read .accessDemo");
        expect(model,"Модель доступа к заказам");
        const client=model.querySelector('[name="apiClient"]');
        const state=model.querySelector('[name="tokenState"]');
        for(const [id,active,codes] of [["reports","yes","204,403,403"],["billing","yes","204,204,403"],
            ["audit","yes","401,401,401"],["none","yes","401,401,401"],["billing","no","401,401,401"]]){
          await selectValue(client,id);
          if(id!=="none")await selectValue(state,active);
          expect(state.disabled===(id==="none") &&
            [...model.querySelectorAll("tbody tr")].map(r=>r.cells[1].textContent).join(",")===codes,
            "Права клиента "+id+" "+active);
        }
      }
      if(m.id==="42"){
        const cost=$("#read .searchCost"), input=cost.querySelector("input");
        for(const [power,expected] of [[0,"1,1"],[5,"32,5"],[12,"4096,12"]]){
          input.value=power;
          input.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          const indices=cost.querySelector("output code").textContent.split(" → ").map(Number);
          expect(indices[0]===Math.floor(2**power/2) && indices.at(-1)===2**power-1,"Границы поиска "+power);
          expect([...cost.querySelectorAll(".costRow b")].map(v=>v.textContent).join(",")===expected,
            "Сравнения поиска "+power);
        }
      }
      if (m.figure) {
        const diagrams=document.querySelectorAll("#read .lessonFigure");
        expect(diagrams.length===1 && diagrams[0].querySelector('svg[role="img"]')?.getAttribute("aria-label") &&
          diagrams[0].querySelector("figcaption")?.textContent.trim(),"Схема проекта "+m.id);
        const scenarios={
          "148":[[4,"Исключаем"],[3,"Все три дня"]],
          "147":[[250,"во время паузы"],[450,"одну границу"],[500,"50 мс"]],
          "155":[[13,"Оба варианта"],[18,"выгоднее пары"],[11,"больше, чем B"]],
          "156":[[4,"ErrShort"],[0,"Тело []"],[2,"[65, 66]"]]
        };
        if(m.id==="148"){
          const tables=document.querySelectorAll("#read .revenueExample table");
          expect(tables.length===2 && tables[0].tBodies[0].rows.length===6 &&
            Array.from(tables[1].tBodies[0].rows[0].cells,cell=>cell.textContent).join("|")==="29.12.2025|4|700|2",
            "Группировка оплат по неделе");
        }
        const choiceScenarios={
          "149":["Тесты v4","каталог недоступен","Активный каталог","Возвращаем v1"],
          "150":["/api/orders/17?full=1","/orders/17?full=1","/v2/orders/17?full=1"],
          "151":["connection refused","префикс /api/ исчез","исходный путь"],
          "152":["список ожиданий пуст","(812, 731)","ROLLBACK освободил"],
          "153":["цену 150","на c2","цену 100"],
          "154":["Нет совпадения","ready=false","закрытый порт","проба успешна"]
        };
        if(choiceScenarios[m.id]){
          const choices=diagrams[0].querySelectorAll(".projectChoices button");
          const expected=choiceScenarios[m.id];
          expect(choices.length===expected.length,"Выбор сценария "+m.id);
          for(const [index,phrase] of expected.entries()){
            choices[index].click();
            await Promise.resolve();
            expect(choices[index].getAttribute("aria-pressed")==="true" &&
              (m.id!=="150"?diagrams[0].querySelector("figcaption").textContent.includes(phrase):diagrams[0].querySelector(".projectCode:last-child").textContent===phrase),"Сценарий "+m.id+" / "+index);
          }
          choices[m.id==="149"?2:0].click();
          await Promise.resolve();
        }
        if(scenarios[m.id]){
          const slider=diagrams[0].querySelector('input[type="range"]');
          expect(slider?.labels.length,"Регулятор схемы "+m.id);
          for(const [value,expected] of scenarios[m.id]){
            Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(slider,String(value));
            slider.dispatchEvent(new Event("input",{bubbles:true}));
            await Promise.resolve();
            const actual=diagrams[0].querySelector("figcaption").textContent;
            expect(actual.includes(expected),"Схема "+m.id+" при "+value+" · "+actual);
          }
        }
      }
      if ((trackFor(m).key==="algo" && m.id!=="155") || m.pgLab) {
        const panel=$("#read "+(m.pgLab?".pgExperiment":".algoExperiment"));
        const select=panel.querySelector("select");
        expect(select.options.length===2,"Варианты "+m.id);
        for(let variant=0;variant<2;variant++){
          select.selectedIndex=variant;
          select.dispatchEvent(new Event("change",{bubbles:true})); await Promise.resolve();
          const slider=panel.querySelector("input");
          expect(+slider.value===0 && +slider.max>0,"Начало схемы "+m.id);
          for(let index=0;index<=+slider.max;index++){
            slider.value=index;
            slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
            if(m.pgLab){
              const value=k=>panel.querySelectorAll(".traceCells b")[k].textContent;
              if(m.id==="136" && index===3)expect(value(1)===(variant?"6":"5"),"Видимость версии");
              if(m.id==="137" && index===2)expect(value(1)===(variant?"55P03":"Ждёт"),"Ожидание");
              if(m.id==="135" && index===1)expect(value(1)===(variant?"5":"600"),"Кандидаты");
            }
            const svg=panel.querySelector("svg");
            expect(svg?.getAttribute("aria-label") && svg.querySelector("text") &&
              !svg.innerHTML.includes("NaN") && panel.querySelector("output").textContent.length>10,
              "Кадр "+m.id+" / "+index);
          }
          const routeLength={49:[3,0],50:[3,1],132:[0,3]}[m.id];
          if(routeLength){
            expect(panel.querySelectorAll("svg .pathEdge").length===routeLength[variant],
              "Число рёбер маршрута "+m.id+" / "+variant);
          }
          if(m.id==="47"){
            const boundary=variant?"7":"2";
            expect([...panel.querySelectorAll(".traceCells b")].slice(0,2).every(el=>el.textContent===boundary),
              "Границы бинарного поиска "+variant);
          }
          const results={42:["12","4"],43:["0 и 3","нет пары"],44:["2","5"],45:["4, 3, 3, 4, -1","3, 3, 3, -1"],
            46:["B","A"],48:["найден","нет"],49:["3","∞"],
            50:["4","2"],51:["2","2"],130:["2","3"],131:["18","21"],132:["0","3"],133:["15","19"],
            134:["1 строка","0 строк"],135:["5","5"],136:["6","6"],137:["—","—"],
            138:["Чек","—"],139:["80","40"],140:["1, 2","1, 3"]};
          if(results[m.id])expect(panel.querySelector(".traceCells div:last-child b").textContent===
            results[m.id][variant],"Результат схемы "+m.id);
        }
      }
      if (m.capstone) {
        const player=$("#read .tracePlayer");
        const slider=player.querySelector("input");
        expect($("#grafana").hidden && !$("#grafana").hasAttribute("href"),"Ссылка до запуска");
        for(let i=0;i<=+slider.max;i++){
          slider.value=i;
          slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          expect(player.querySelector("svg title")?.textContent.length>10,"Схема Checkout "+m.id);
        }
        const result={141:"booked",142:"+20",143:"100%",144:"74 мс",145:"resolved"};
        expect(player.querySelector(".traceCells div:last-child b").textContent===result[m.id],"Итог Checkout "+m.id);
      }
      if(m.id==="121"){
        const panel=$("#read [data-runtime=pages]");
        const [start,size]=panel.querySelectorAll("input");
        for(const [a,n,count] of [[6,2,1],[7,2,2],[8,0,0],[15,8,2]]){
          start.value=a;start.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          size.value=n;size.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          expect(panel.querySelectorAll("svg .known").length===n &&
            panel.querySelector("output").textContent.endsWith("— "+count+"."),"Страницы "+a+" + "+n);
        }
      }
      const models={36:{handoff:2},69:{schedule:3,gc:3},125:{slots:2},126:{ack:3},127:{prune:2}}[m.id];
      if(models){
        for(const [key,count] of Object.entries(models)){
          const lab=$("#read [data-runtime="+key+"]");
          const buttons=lab.querySelectorAll(".runtimeChoices button");
          expect(buttons.length===count,"Сценарии "+key);
          for(const [n,b] of buttons.entries()){
            b.click(); await Promise.resolve();
            const slider=lab.querySelector("input");
            expect(slider.value==="0" && b.getAttribute("aria-pressed")==="true","Выбор "+key);
            for(let step=0;step<=+slider.max;step++){
              slider.value=step;slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
              const svg=lab.querySelector("svg");
              expect(svg?.querySelector("title") && !svg.innerHTML.includes("NaN") &&
                lab.querySelector("output").textContent.length>10,"Шаг "+key+" "+n+" "+step);
            }
            if(key==="gc") expect(lab.querySelector(".traceCells div:last-child b").textContent===
              (n===1?"A, B":"—"),"Достижимость цикла "+n);
          }
        }
        if(m.id==="69"){
          const panel=$("#read [data-runtime=budget]");
          const slider=panel.querySelector("input");
          for(const [pct,target] of [[50,155],[100,210],[200,320]]){
            slider.value=pct;slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
            expect(panel.querySelector("output").textContent.includes(target+" МиБ"),"Цель GOGC "+pct);
          }
        }
      }
      if (m.trace) {
        const player = $("#read .tracePlayer");
        const before = Array.from(document.querySelectorAll("#read h2")).filter(
          h => h.compareDocumentPosition(player) & Node.DOCUMENT_POSITION_FOLLOWING);
        expect(before.at(-1)?.textContent===m.readingSections[m.trace.after-1][0],"Раздел схемы "+m.id);
        if(m.id==="125") expect(player.querySelector("svg title")?.textContent.includes("G1"),"Поток и первая горутина");
        if(m.id==="127") expect(player.querySelectorAll("svg rect").length===6,"Корень и пять объектов");
        const frames = m.trace.frames;
        const slider = player.querySelector("input");
        const output = player.querySelector("output");
        expect(output.textContent===frames[0][3],"Старт модели "+m.id);
        for(const [key,expected] of [["End",frames.length-1],["ArrowLeft",frames.length-2],["Home",0],["ArrowRight",1]]){
          player.dispatchEvent(new KeyboardEvent("keydown",{key,bubbles:true,cancelable:true}));
          await Promise.resolve();
          expect(output.textContent===frames[expected][3],"Клавиатура "+key+" в модели "+m.id);
        }
        slider.value=frames.length-1;
        slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
        expect(output.textContent===frames.at(-1)[3],"Перемотка "+m.id);
        player.querySelector('[aria-label="Шаг назад"]').click(); await Promise.resolve();
        expect(output.textContent===frames.at(-2)[3],"Шаг назад "+m.id);
        player.querySelector('[aria-label="Шаг вперёд"]').click(); await Promise.resolve();
        expect(output.textContent===frames.at(-1)[3],"Шаг вперёд "+m.id);
        const play=player.querySelector(".traceControls button");
        expect(play.textContent==="Повторить","Конец схемы "+m.id);
        play.click(); await Promise.resolve();
        expect(play.textContent==="Пауза" && slider.value==="0","Повтор схемы "+m.id);
        player.querySelector('[aria-label="Шаг вперёд"]').click(); await Promise.resolve();
        expect(play.textContent!=="Пауза" && slider.value==="1","Ручной шаг останавливает показ "+m.id);
      }
      const outcomes = {"01":"3","02":"dst/main","05":"a","06":"restore/data/db","07":"410",17:"124",10:"22",38:"200",73:"Обнаружена",98:"12",101:"1100","03":"Текст","04":"Терминал","08":"2",12:"Недоступен",13:"cat /etc/hostname",
        14:"№ 42",15:"fast",18:"Ожидание",36:"Отмена",37:"1",39:"1",54:"41 пропущено",55:"Готово",66:"4",59:"Можно",72:"HTTP 200",80:"2 из 2"};
      if (outcomes[m.id]) {
        const flows=document.querySelectorAll("#read .serviceFlow");
        expect(flows.length===1,"Одна модель "+m.id);
        const flow=flows[0], flags=flow.querySelectorAll("input");
        for (let mask=0;mask<(1<<flags.length);mask++) {
          flags.forEach((f,i)=>{ if(f.checked!==Boolean(mask & (1<<i))) f.click(); });
          await Promise.resolve();
          if(m.id==="59"){
            const diagram=flow.querySelector(".rolloutDiagram");
            const states=[...diagram.querySelectorAll("text")].map(el=>el.textContent);
            expect(diagram.getAttribute("aria-label") && diagram.querySelectorAll("rect").length===8 &&
              states.includes(mask===3?"Свободно":mask===1?"Не готов":"Pending") &&
              states.filter(x=>x==="Готов").length===(mask===3?7:6),"Бюджет выпуска "+mask);
          }
          if(m.id==="72"){
            const path=[...flow.querySelectorAll("li strong")].map(el=>el.textContent);
            expect(path[0]===(mask&1?"Выбран":"Мимо") && path[1]===((mask&3)===3?"Есть":"Нет")
              && path[2]===(mask===7?"HTTP 200":"Нет ответа"),"Маршрут Service "+mask);
          }
          expect(flow.querySelectorAll("li strong").length===3 &&
            flow.querySelector("output").textContent.length>10,"Состояние модели "+m.id+" / "+mask);
        }
        expect(flow.querySelector("li:last-child strong").textContent===outcomes[m.id],"Итог модели "+m.id);
        flow.querySelector(".resetModel").click(); await Promise.resolve();
        expect([...flags].every((f,i)=>f.checked===(i===0)),"Сброс модели "+m.id);
      }
      if (m.id==="13" || m.id==="82")
        expect($("#read pre[data-lang="+(m.id==="13"?"Dockerfile":"YAML")+"]"),"Формат примера "+m.id);
      if (m.id==="32") {
        const [path,uri]=document.querySelectorAll(".uriChoices select");
        const visible=()=>$("#read .uriLab samp:last-of-type").textContent;
        for(const [target,expected] of [["","/shop/tea?size=2"],["/","/tea?size=2"],
            ["/inventory/","/inventory/tea?size=2"],["/inventory","/inventorytea?size=2"]]){
          uri.value=target;
          uri.dispatchEvent(new Event("change",{bubbles:true})); await Promise.resolve();
          expect(visible()===expected,"proxy_pass "+target);
        }
        path.selectedIndex=2;
        path.dispatchEvent(new Event("change",{bubbles:true})); await Promise.resolve();
        expect(visible()==="Запрос не передан","Чужой префикс");
      }
      if (m.id === "117") {
        const flow=$("#read .serviceFlow");
        const result=flow.querySelector("output").textContent;
        flow.querySelector("input").click(); await Promise.resolve();
        expect(flow.querySelector("output").textContent!==result,"Модель TCP");
      }
      if (m.id==="98") {
        const panel=$("#read .cacheCost"), hits=panel.querySelector("input");
        for (const [value,word] of [[0,"медленнее"],[100,"быстрее"]]) {
          hits.value=value;
          hits.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          expect(panel.querySelector("output").textContent.includes(word),"Стоимость кеша "+value);
        }
        panel.querySelector(".resetModel").click(); await Promise.resolve();
        expect(hits.value==="80" && panel.querySelector(".meanFormula").textContent.includes("2,4 мс"),"Исходная стоимость кеша");
      }
      if (m.id==="21") {
        const mode=$("#read .rankOrder select");
        for (const [i,ranks] of [[0,"1/1,1/1,3/2"],[1,"1/1,2/2,3/3"]]) {
          mode.selectedIndex=i;
          mode.dispatchEvent(new Event("change",{bubbles:true})); await Promise.resolve();
          expect(mode.closest("figure").querySelector(".rankResult code").textContent==="rank() OVER (ORDER BY "+mode.value+")","Ключ ранжирования");
          const rows=mode.closest("figure").querySelectorAll("tbody tr");
          expect([...rows].map(r=>r.cells[3].textContent+"/"+r.cells[4].textContent).join(",")===ranks,"Равенства рейтинга "+i);
        }
      }
      const expectedTables = {"09":1,80:1,146:1,112:1,113:1,114:1,31:1,62:1,104:1,61:1,100:1,57:1,67:1,71:1,68:1,74:1,141:2,142:1,144:1,53:1,54:2,55:1,66:2,85:1,86:1,95:1,96:2,117:1,101:2,93:1,32:1,56:1,"03":1,"04":1,"08":1,115:1,116:1,122:1,123:1,124:1,128:1,129:1,38:1,73:1,39:1,40:1,41:1,70:1,60:1,83:1,84:1,35:1,36:1,37:1,69:1,78:2,79:1,34:1,21:5,22:2,52:2,94:2,98:3,99:2,134:2,135:2,136:2,137:2,138:2,139:2,140:3,11:4,89:5,90:3,91:4,92:3,102:4,103:5,105:4,106:2,107:5,108:3,109:4,110:6,111:3};
      if (expectedTables[m.id]) {
        const tables=document.querySelectorAll("#read .dataExample table");
        expect(tables.length===expectedTables[m.id],"Таблицы урока "+m.id);
        for (const table of tables) {
          const n=table.querySelectorAll("thead th[scope=col]").length;
          expect(table.caption?.textContent && n && table.tBodies[0].rows.length &&
            [...table.tBodies[0].rows].every(row=>row.cells.length===n),"Структура таблицы "+m.id);
        }
      }
      if (m.id === "110") {
        const demo = $('#read .rentalDemo[data-lab="110"]');
        const flags = demo.querySelectorAll(".demoControls input");
        expect(flags.length===3,"Поля назначения");
        for (let mask=0;mask<8;mask++){
          flags.forEach((f,i)=>{ if(f.checked!==Boolean(mask & (1<<i))) f.click(); });
          await Promise.resolve();
          const answer=demo.querySelector("output").textContent;
          const kind=[3,5].includes(mask)?"минимальный ключ":mask===7?"суперключ":"Не хватает";
          expect(answer.includes(kind),"Ключ назначения "+mask);
          const inferred=[...demo.querySelectorAll("tbody td")].map(c=>c.textContent==="Выведено");
          expect(!inferred[0] && inferred[1]===[4,5].includes(mask) && inferred[2]===(mask===3),"Вывод зависимостей "+mask);
        }
      }
      if (m.id === "146") {
        const graph=$("#read .integrationGraph");
        for(const [label,edges,head] of [["rebase",2,"B′"],["merge",4,"M"],["До объединения",2,"B"]]){
          await press(graph,label);
          const svg=graph.querySelector("svg");
          expect(svg.querySelectorAll("line").length===edges &&
            [...svg.querySelectorAll("g")].some(g=>g.textContent===head+"main"),"История main · "+label);
        }
        const panel=$("#read .gitDemo");
        const last=name=>[...panel.querySelectorAll(".gitLane")].find(lane=>
          lane.querySelector("strong").textContent===name)?.querySelector("span:last-child")?.textContent;
        for(const [operation,remote,local,file] of [
          ["Коллега сделал push","A · 120","A · 120","120"],
          ["git fetch origin","B · 150","A · 120","120"],
          ["git merge --ff-only origin/main","B · 150","B · 150","150"]
        ]){
          await press(panel,operation);
          expect(last("Общая main")==="B · 150" && last("origin/main")===remote &&
            last("Твоя main")===local && last("cat rate")===file,"Ссылки и рабочий файл · "+operation);
        }
      }
      if (m.id === "114") {
        const nextStep = $("#read .gitDemo button");
        const version=$("#read .gitDemo input");
        for(let v=1;v<=8;v++){
          version.value=String(v);
          version.dispatchEvent(new Event("input",{bubbles:true}));
          await Promise.resolve();
          expect(!nextStep.disabled && !$("#read .firstBad"),"Сброс границ bisect");
          for(let i=0;i<3;i++)nextStep.click();
          await Promise.resolve();
          expect($("#read .firstBad")?.textContent===String(v) && nextStep.disabled,"Граница регрессии "+v);
        }
      }
      if (m.id === "103") {
        const mode=$("#read .joinDemo select");
        for (const [value,names] of [["where","Анна"],["either","Анна,Олег"],["on","Анна,Илья,Олег"]]) {
          mode.value=value;
          mode.dispatchEvent(new Event("change",{bubbles:true})); await Promise.resolve();
          const rows=document.querySelectorAll("#read .joinDemo tbody tr");
          expect([...rows].map(row=>row.cells[0].textContent).join(",")===names,"Отбор LEFT JOIN "+value);
        }
      }
      if (m.id === "102") {
        const next = $("#read .queryDemo button");
        for (const n of [4,4,2,6]) {
          next.click(); await Promise.resolve();
          const rows = document.querySelectorAll("#read .queryDemo tbody tr");
          expect(rows.length === n, "Этап выборки SQL");
          if (n === 2) expect(rows[0].cells[0].textContent==="3" && rows[1].cells[0].textContent==="4", "Сортировка оплат");
        }
      }
      if (m.id === "91") {
        const people = document.querySelectorAll("#read .metricDemo button");
        people[0].click(); await Promise.resolve();
        expect($("#read .metricDemo output").textContent.includes("25%"),"Повтор");
        people[1].click(); await Promise.resolve();
        expect($("#read .metricDemo output").textContent.includes("50%"),"Покупатель");
      }
      if (m.id === "92") {
        const panel=$("#read .cohortDemo"), date=panel.querySelector("input");
        for(const [end,rows,pending,ratio] of [[1,3,3,"NULL"],[2,3,0,"1 из 3"],[5,4,1,"1 из 3"],[6,5,1,"2 из 4"],[7,5,0,"2 из 5"]]){
          date.value=String(end);
          date.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          expect(panel.querySelectorAll("tbody tr").length===rows &&
            panel.querySelectorAll("td.pending").length===pending &&
            panel.querySelector("output").textContent.includes(ratio),"Граница D1 "+end);
        }
      }
      if (m.id === "93") {
        const controls = document.querySelectorAll("#read .frameDemo button");
        controls[1].click(); await Promise.resolve();
        controls[1].click(); await Promise.resolve();
        expect($("#read .frameDemo output").textContent.includes("OK."), "Первый кадр");
        controls[0].click(); await Promise.resolve();
        expect($("#read .frameDemo output").textContent.includes("OK, A"), "Второй кадр");
      }
      if (m.id === "94") {
        const amount=$("#read .saleRace input"), outcome=$("#read .saleRace select");
        for (const [stock,op,remaining] of [[5,"commit",3],[5,"rollback",1],[6,"commit",0],[3,"rollback",3]]) {
          amount.value=stock;
          amount.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          outcome.value=op;
          outcome.dispatchEvent(new Event("change",{bubbles:true})); await Promise.resolve();
          expect($("#read .saleRace output").textContent.includes("— "+remaining+"."),"Две кассы "+stock+" "+op);
        }
        const panel=$("#read .snapshotDemo");
        const advance=panel.querySelector("button");
        for(const [rc,rr] of [["5 → ?","5 → ?"],["5 → 4","5 → 5"],["5 → 4 → 4","5 → 5 → 4"],["5","5"]]){
          advance.click(); await Promise.resolve();
          const actual=panel.querySelector("[data-isolation=rc]").textContent;
          const repeat=panel.querySelector("[data-isolation=rr]").textContent;
          expect(actual==="Read Committed · "+rc && repeat==="Repeatable Read · "+rr,
            "Видимость продажи · ожидалось "+rc+" / "+rr+", получено "+actual+" / "+repeat);
        }
      }
      if (m.id === "64" || m.id === "65") {
        const panel=$("#read .brokerDemo");
        const kafka=m.id==="64";
        const action=panel.querySelector('[name="brokerAction"]');
        const mode=panel.querySelector('[name="brokerMode"]');
        const scenarios=kafka ?
          [["failed","new","7","7 · pay"],["failed","same","7","8 · ship"],
           ["saved","same","7","8 · ship"],["saved","new","7","7 · pay"],
           ["committed","new","8","8 · ship"],["committed","same","8","8 · ship"]] :
          [["paid","yes","Нет","1 сообщение"],["paid","no","Нет","1 сообщение"],
           ["void","yes","Да","Пуста"],["void","no","Нет","Пуста"]];
        for(const [a,b,signal,next] of scenarios){
          await selectValue(action,a);
          await selectValue(mode,b);
          snapshot(panel,kafka?"Позиция группы":"Возврат basic.return",signal);
          snapshot(panel,kafka?"Следующая запись":"Очередь invoices",next);
          if(kafka){
            snapshot(panel,"Результат pay",a==="failed"?"Не сохранён":"Сохранён");
            snapshot(panel,"Позиция после чтения","8");
          }else snapshot(panel,"Publisher confirm","Ack");
          expect(panel.querySelector("output").textContent,"Доставка "+m.id+" "+a+" "+b);
        }
      }
      if (m.id === "58") {
        const panel=$("#read .percentileDemo"), slider=panel.querySelector("input");
        for(const [n,p] of [[1,80],[2,2000],[0,80]]){
          slider.value=n;
          slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          expect(panel.querySelectorAll(".slow").length===n && panel.querySelector("output").textContent.startsWith("p95 = "+p+" мс"),"Ранг p95 "+n);
        }
      }
      if (m.id === "145") {
        const panel=$("#read .alertRuleDemo"), [total,failures,age]=panel.querySelectorAll("input");
        for(const [n,b,s,phase] of [[10,2,4,"inactive"],[4,2,3,"inactive"],[10,3,2,"pending"],[10,3,3,"firing"],[0,0,4,"inactive"]]){
          for(const [slider,value] of [[total,n],[failures,b],[age,s]]){
            slider.value=value;
            slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          }
          expect(panel.querySelector("li[aria-current] strong").textContent===phase,"Порог CheckoutErrors "+phase);
        }
      }
      if (m.id === "87") {
        const panel=$("#read .shutdownDemo"),slider=panel.querySelector("input");
        for (const [ms,phrase] of [[50,"70 мс раньше"],[120,"Запаса нет"],[200,"остаётся 80 мс"]]){
          slider.value=ms;
          slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
          expect(panel.querySelector("output").textContent.includes(phrase),"Остановка HTTP "+ms);
        }
      }
      if (m.id === "97") {
        const panel=$("#read .outboxDemo"),scenario=panel.querySelector("select"),slider=panel.querySelector("input");
        for(const choice of ["commit","rollback"]){
          await selectValue(scenario,choice);
          for(let step=1;step<=5;step++){
            slider.value=step;
            slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
            const visible=step>=(choice==="commit"?4:5);
            snapshot(panel,"deliveries",visible?"confirmed":"pending");
            snapshot(panel,"dispatch_outbox",visible?"(42, ship)":"пусто");
          }
        }
      }
      if (m.id === "96") {
        const panel=$("#read .sagaDemo");
        async function signal(event,expected,ships){
          panel.querySelector('[data-event="'+event+'"]').click();
          await Promise.resolve();
          const result=panel.querySelector("output").textContent;
          expect(result.includes(" · "+expected+" · ") && result.endsWith("— "+ships),
            "Событие "+event+" · ожидалось "+expected+" / "+ships+", получено "+result);
        }
        await signal("timeout","unknown",0);
        await signal("paid","confirmed",1);
        await signal("paid","confirmed",1);
        expect(panel.querySelector("li:last-child").textContent.includes("без изменений"),"Дубликат платежа");
        await signal("reset","pending",0);
        await signal("declined","releasing",0);
        await signal("released","cancelled",0);
        await signal("paid","review",0);
      }
      const left = $("article").getBoundingClientRect();
      const right = consoleNode.getBoundingClientRect();
      expect(left.width && right.width && left.right <= right.left && right.height > 100, "Разметка " + m.id);
      if (["85","86"].includes(m.id)) {
        const slider = $("#read .loadDemo input");
        slider.value = slider.max;
        slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
        expect($("#read .loadDemo.tight output").textContent.includes(m.id === "85" ? "осталось 0 мс" : "100 мест"), "Перегрузка " + m.id);
        slider.value = slider.min;
        slider.dispatchEvent(new Event("input",{bubbles:true})); await Promise.resolve();
        expect(!$("#read .loadDemo.tight"), "Запас " + m.id);
      }
      if (m.id === "88") expect($("#start").closest("#welcome"), "Терминал проекта");
      if (ForgeTask.goExamples[m.id]) {
        const sample = $("#read .goExample");
        const choices = sample.querySelectorAll("button");
        const messages = new Set();
        for(const choice of choices){
          choice.click(); await Promise.resolve();
          expect(choice.getAttribute("aria-pressed")==="true","Выбор примера Go "+m.id);
          expect(sample.querySelector("tbody tr") && !sample.textContent.includes("undefined"),"Строки примера "+m.id);
          messages.add(sample.querySelector("output").textContent);
        }
        expect(choices.length>1 && messages.size===choices.length,"Варианты примера "+m.id);
      }
      if (m.intro.language) {
        const sample=$("#read .primer pre");
        expect(sample?.dataset.lang === m.intro.language && sample.textContent === m.intro.example,
          "Код для самопроверки "+m.id);
      }
      if (m.id === "102") {
        const sample=$("#read .lessonOpening .sqlExample");
        const toggle=sample?.querySelector("[aria-expanded]");
        expect(toggle,"Редактор примера SELECT");
        const draft=$("#source").value;
        toggle.click();
        await idle();
        const field=sample.querySelector("textarea");
        expect(field?.value.includes("SELECT id, amount") && field.value.includes("LIMIT 3"),"Запрос из введения");
        Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,"value").set.call(field,"SELECT 1");
        field.dispatchEvent(new Event("input",{bubbles:true}));
        await idle();
        expect(sample.querySelector(".queryActions button").textContent==="Выполнить изменения" &&
          $("#source").value===draft,"SQL примера отдельно от answer.sql");
        sample.querySelector(".queryActions button:last-child").click();
        await idle();
        expect(field.value.includes("LIMIT 3"),"Сброс SQL примера");
        toggle.click();
        await idle();
      }
      if (m.id === "77") {
        const expressions=[...document.querySelectorAll("#read .lessonOpening p code")].map(n=>n.textContent);
        for(const value of ["total := 850","total = total + 150","total >= 1000"])
          expect(expressions.includes(value),"Целое выражение во введении "+value);
        for (const selector of ["p code","pre .tok-operator"]) {
          const tokens=document.querySelectorAll("#read .lessonOpening "+selector);
          expect([...tokens].some(n=>n.textContent.includes(">=")),"Составной оператор "+selector);
        }
      }
      if (m.id === "76") {
        expect($("#source").getBoundingClientRect().height > 0, "Редактор до запуска Docker");
        const source = $("#source");
        const originalDraft=source.value, toggle=$("#read .lessonOpening .tryGo [aria-expanded]");
        expect(toggle,"Полная программа для Sum");
        toggle.click();
        await idle();
        const sampleSource=$("#read .lessonOpening .tryGo textarea");
        expect(sampleSource?.value.includes("package main") && sampleSource.value.includes("fmt.Println(Sum(2, 5))") &&
          source.value===originalDraft,"Пример Sum отдельно от решения");
        toggle.click();
        await idle();
        const sizeControl=$("#workFont"), initialFont=sizeControl.value;
        const terminalNode=$("#terminal"), textBeforeResize=source.value;
        expect($("#check").disabled && $("#checkSource").textContent.includes(item.file),"Черновик до запуска");
        for(const targetSize of ["18",initialFont]){
          sizeControl.value=targetSize;
          sizeControl.dispatchEvent(new Event("change",{bubbles:true}));
          await idle();
          expect(getComputedStyle(source).fontSize===targetSize+"px" &&
            getComputedStyle($("#editor .codeSurface pre")).fontSize===targetSize+"px" &&
            term.options.fontSize===Number(targetSize),"Общий размер шрифта");
        }
        expect($("#terminal")===terminalNode && $("#source")===source && source.value===textBeforeResize,"Смена размера без замены редактора и терминала");
        expect($("#editor samp").textContent.trim().split(/\\s+/).length === source.value.split("\\n").length, "Номера строк");
        expect($("#editor .syntax-key"), "Подсветка Go");
        source.setSelectionRange(0,0);
        source.dispatchEvent(new KeyboardEvent("keydown",{code:"Space",key:" ",ctrlKey:true,cancelable:true}));
        expect(!$("#codeOptions").hidden && $("#codeOptions li"), "Подсказки Go");
        const fullBefore=document.body.classList.contains("full");
        document.body.classList.add("full");
        source.dispatchEvent(new KeyboardEvent("keydown",{key:"ArrowDown",cancelable:true}));
        expect(source.getAttribute("aria-activedescendant")==="suggest-1" &&
          $("#suggest-1").getAttribute("aria-selected")==="true","Выбор подсказки с клавиатуры");
        source.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true,cancelable:true}));
        expect($("#codeOptions").hidden && !source.hasAttribute("aria-activedescendant") &&
          document.body.classList.contains("full") && source.selectionStart===0 && source.value===textBeforeResize,
          "Escape закрывает список без выхода из рабочего режима");
        document.body.classList.toggle("full",fullBefore);
        expect($("#start").closest("#draftDock"), "Запуск из черновика");
        const original=source.value, feedback=$("#result");
        const oldRun=run, oldRevision=lab.revision, oldFetch=window.fetch;
        const oldBase=roundStore.getItem("forge-file-base");
        try {
          run="test-lab";
          lab.rememberRevision("before");
          lab.revision="";
          expect(lab.restoredRevision()==="before","Возврат к черновику после перезагрузки");
          run="different-lab";
          expect(lab.restoredRevision()==="","После сброса версия старого файла не подходит");
          run="test-lab";
          window.fetch=async (url,options)=>{
            expect(url==="/submit/"+item.id && options.body===original,"Проверка из редактора");
            expect(options.headers["X-Revision"]==="before","Версия проверяемого файла");
            return new Response(JSON.stringify({ok:true,revision:"after",progress:[1,1]}));
          };
          const checked=await lab.fileRequest("submit",lab.restoredRevision());
          expect(checked.ok && lab.restoredRevision()==="after","Обновление версии после проверки");
          window.fetch=async ()=>{
            run="new-lab";
            return new Response(JSON.stringify({text:"stale",revision:"wrong"}));
          };
          let ignored=false;
          try{await lab.fileRequest("load")}catch{ignored=true}
          expect(ignored && source.value===original && lab.revision==="after","Ответ старого контейнера не заменяет файл");
          run="test-lab";
          window.fetch=async ()=>{
            source.value=original+" ";
            return new Response(JSON.stringify({text:"remote",revision:"other"}));
          };
          ignored=false;
          try{await lab.fileRequest("load")}catch{ignored=true}
          expect(ignored && source.value===original+" " && lab.revision==="after","Правка во время загрузки сохранена");
          source.value=original;
        } finally {
          window.fetch=oldFetch;
          run=oldRun;
          lab.revision=oldRevision;
          if(oldBase===null)roundStore.removeItem("forge-file-base");
          else roundStore.setItem("forge-file-base",oldBase);
          setFileStatus("Черновик");
        }
        source.value="package lab\\nя🙂bad\\n";
        refreshSource();
        source.dispatchEvent(new KeyboardEvent("keydown",{key:"g",code:"KeyG",metaKey:true,cancelable:true}));
        expect(!$("#jumpLine").hidden && document.activeElement===$("#lineNumber"),"Выбор строки");
        $("#lineNumber").value="2";
        $("#jumpLine").requestSubmit();
        expect($("#jumpLine").hidden && source.selectionStart===source.value.indexOf("я"),"Переход к строке редактора");
        for(const [file,detail,title] of [
          ["solution.go","./solution.go:3:7: undefined: total","Неизвестное имя · строка 3"],
          ["solution.go","solution.go:5: missing return","Отсутствует return · строка 5"],
          ["solution.go","/lab/solution.go:8:4: no new variables on left side of :=","Повторное объявление · строка 8"],
          ["solution.go","panic: runtime error: index out of range [2] with length 2","Индекс за границами"],
          ["solution.go","contract_test.go:3:7: undefined: total",null],
          ["query.sql","panic: assignment to entry in nil map",null],
          ["solution.go","неожиданное сообщение",null]
        ]){
          ForgeTask.displayCheck(feedback,{passed:false,file,origin:"Редактор",outdated:false,detail});
          const advice=feedback.querySelector(".goAdvice b")?.textContent??null;
          expect(advice===title && feedback.querySelector("pre").textContent===detail,"Пояснение Go · "+detail+" · "+advice);
          ForgeTask.markEdited(feedback);
          expect(!feedback.querySelector(".goAdvice") && feedback.querySelector("pre").textContent===detail,"Устаревшая диагностика Go");
        }
        ForgeTask.displayCheck(feedback,{passed:true,origin:"Редактор",detail:"",outdated:false,
          next:{label:"Далее",go:()=>{}}});
        expect(feedback.classList.contains("ok") && feedback.querySelector(".advance"),"Успешная проверка");
        ForgeTask.markEdited(feedback);
        expect(feedback.classList.contains("outdated") && !feedback.querySelector(".advance"),"Изменённый черновик");
        result("");
        const message="./solution.go:2:7: ошибка\\nother.go:1:2: чужой файл\\nsolution.go:8: нет строки\\n    solution.go:1: тест";
        feedback.textContent=message;
        feedback.hidden=false;
        linkGoDiagnostics(feedback,"solution.go");
        const links=feedback.querySelectorAll(".goLocation");
        expect(links.length===2 && feedback.textContent===message, "Только позиции открытого файла");
        readable(links[0]);
        links[0].click();
        expect(document.activeElement===source && source.selectionStart===source.value.indexOf("bad"), "Колонка Go в байтах");
        links[1].click();
        expect(source.value.slice(source.selectionStart,source.selectionEnd)==="package lab","Диагностика без столбца");
        source.value=original;
        refreshSource();
        expect(!feedback.querySelector("button") && feedback.textContent===message, "Сброс переходов после правки");
        feedback.textContent="";
        feedback.hidden=true;
      }
      if (m.id === "01") {
        const checkShell = (pre, name, expected) => {
          expect(pre?.dataset.lang === "Bash", name + " · нет блока Bash");
          const actual = [...pre.querySelectorAll(".tok-prompt, .tok-command, .tok-output")]
            .map(el => [el.className, el.textContent]);
          expect(JSON.stringify(actual) === JSON.stringify(expected),
            name + " · ожидалось " + JSON.stringify(expected) + ", получено " + JSON.stringify(actual));
          const frame = pre.closest(".codeWindow");
          const copy = frame?.querySelector(".snippetBar .copyCode");
          expect(copy && !pre.querySelector("button"), name + " · кнопка копирования");
          return copy;
        };
        const primerCopy = checkShell($("#read .primer pre"), "01 · самопроверка pwd", [
          ["tok-prompt","$"], ["tok-command","pwd"], ["tok-output","/lab"], ["tok-prompt","$"]
        ]);
        const example = [...document.querySelectorAll("#read pre.transcript")]
          .find(pre => pre.textContent.startsWith("$ whoami\\n"));
        const exampleCopy = checkShell(example, "01 · пример whoami и pwd", [
          ["tok-prompt","$"], ["tok-command","whoami"], ["tok-output","student"],
          ["tok-prompt","$"], ["tok-command","pwd"], ["tok-output","/lab"]
        ]);
        // A settled clipboard promise can precede React's commit. Wait for the
        // actual control state before attempting another click on the same button.
        function waitCopy(button,ready,label){
          const frame=button.closest(".codeWindow");
          return new Promise((resolve,reject)=>{
            const observer=new MutationObserver(check);
            const timer=setTimeout(()=>{
              observer.disconnect();
              reject(new Error(label+" · "+button.textContent+" · disabled="+button.disabled));
            },1000);
            function check(){
              if(!ready(frame))return;
              clearTimeout(timer);
              observer.disconnect();
              resolve();
            }
            observer.observe(frame,{attributes:true,childList:true,subtree:true,characterData:true});
            check();
          });
        }
        let copied;
        const previousClipboard=Object.getOwnPropertyDescriptor(navigator,"clipboard");
        const mockClipboard=value=>Object.defineProperty(navigator,"clipboard",{configurable:true,value});
        mockClipboard({writeText:async text=>{copied=text;}});
        try {
          for(const [copy, expected] of [[primerCopy,"pwd"], [exampleCopy,"whoami\\npwd"]]){
            copied = undefined;
            copy.click();
            await waitCopy(copy,()=>!copy.disabled && copy.classList.contains("copied"),"Подтверждение копирования");
            expect(copied===expected, "01 · буфер обмена · ожидалось "+JSON.stringify(expected)+", получено "+JSON.stringify(copied));
            readable(copy);
          }
          for(const reason of ["отказ в доступе","нет Clipboard API"]){
            let calls=0;
            mockClipboard(reason==="нет Clipboard API"?undefined:{writeText:async()=>{calls++;throw new Error("Clipboard unavailable")}});
            exampleCopy.click();
            await waitCopy(exampleCopy,frame=>frame.querySelector(".manualCopy"),"Ручное копирование · "+reason);
            if(reason==="отказ в доступе")expect(calls===1,"Повторное обращение к буферу обмена");
            const manual=example.closest(".codeWindow").querySelector(".manualCopy");
            expect(manual.value==="whoami\\npwd","В выделении только команды · "+JSON.stringify(manual.value));
            expect(document.activeElement===manual && manual.selectionStart===0 && manual.selectionEnd===manual.value.length,
              "Выделение всех команд · "+manual.selectionStart+"–"+manual.selectionEnd);
            if(calls){
              manual.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true}));
              expect(document.activeElement===exampleCopy,"Escape возвращает фокус на копирование");
            }else manual.blur();
            await waitCopy(exampleCopy,frame=>!frame.querySelector(".manualCopy")&&!exampleCopy.disabled,"Выход из ручного копирования");
          }
        } finally {
          if(previousClipboard)Object.defineProperty(navigator,"clipboard",previousClipboard);
          else delete navigator.clipboard;
        }
        expect($("#start").closest("#welcome"), "Запуск Bash");
      }
      if (m.id === "09") {
        const panel=$("#read .indexLab");
        for(const [command,versions,status] of [
          ["git add version","v1,v2,v2","M "],
          ["Изменить файл","v1,v2,v3","MM"],
          ["git commit -m update","v2,v2,v3"," M"],
          ["git add version","v2,v3,v3","M "],
          ["git restore --staged version","v2,v2,v3"," M"],
          ["Сначала","v1,v1,v2"," M"]
        ]){
          await press(panel,command);
          const actual=[...panel.querySelectorAll(".snapshots strong")].map(x=>x.textContent).join(",");
          expect(actual===versions,"Git · "+command+" · ожидалось "+versions+", получено "+actual);
          expect(panel.querySelector("output").textContent.includes("→ "+status+" version"),"git status после "+command);
        }
      }
      for(const control of document.querySelectorAll("#read .traceControls button, #read .thinkAction, #read .copyCode")) readable(control);
    }
    async function checkTabs(m){
      const selectedTask = item;
      for (const tab of ["task","notes","theory"]) {
        $("#" + tab).click();
        if (tab==="task") {
          const help=$("#read .clues [data-help=hint]");
          const reveal=$("#read .clues [data-help=solution]");
          expect(help && reveal && !$("#read .workedAnswer") && !$("#read .taskHint"),"Самостоятельная попытка "+m.id);
          reveal.click(); await Promise.resolve();
          expect(!$("#read .taskHint"),"Эталон доступен отдельно "+m.id);
          help.click(); await Promise.resolve();
          expect($("#read .taskReason") && !$("#read .taskHint"),"Первый намёк "+m.id);
          help.click(); await Promise.resolve();
          expect($("#read .taskHint"),"Подход "+m.id);
          expect($("#read .labSteps [aria-current=step]")?.title===item.title,"Шаг урока "+m.id);
          const answer=$("#read .workedAnswer");
          const code=answer.querySelector(".codeWindow > pre");
          expect(code && code.textContent===item.answer,"Исходный текст решения "+m.id);
          expect(answer.querySelectorAll("button").length===1 && answer.querySelector(".snippetBar .copyCode"),
            "Копирование в шапке решения "+m.id);
          readable(answer.querySelector(".copyCode"));
          if(item.visual) readable($("#read .demo"));
        }
        expect($("#read").dataset.mode === tab && selectedTask === item && $(".console") === consoleNode, m.id + tab);
      }
    }
    checking="111 · ER-проект";
    await transition(byID("111-press"),null);
    const draft=$("#read .designProject textarea");
    expect(draft && $("#read .designProject").textContent.includes("invoice_totals"),"Условие проекта");
    const sketch="books: *id, name\\nloan: *book > books.id, *day";
    draft.value=sketch;
    draft.dispatchEvent(new Event("input",{bubbles:true}));
    await Promise.resolve();
    expect($("#read .erCanvas svg path") && $("#read .designProject output").textContent.includes("Ссылок — 1"),"Связь в ER-модели");
    read("notes");
    read("task");
    const restored=$("#read .designProject textarea");
    expect(restored.value===sketch,"Сохранение эскиза");
    restored.value="books: *id, *edition\\nloan: *book > books.id";
    restored.dispatchEvent(new Event("input",{bubbles:true}));
    await Promise.resolve();
    expect($("#read .designAdvice")?.textContent.includes("составной ключ"),"Ссылка на часть ключа");
    restored.value=sketch.replace("books.id","books.absent");
    restored.dispatchEvent(new Event("input",{bubbles:true}));
    await Promise.resolve();
    expect($("#read .designProject output").textContent.includes("books.absent"),"Несуществующее поле ER-модели");
    expect($("#source").value===item.starter,"Эскиз не изменяет SQL");
    await new Promise(resolve => setTimeout(resolve, 50));
  } catch(e) {runtimeError(e.stack || String(e))}
  finish();
});
</script>
"""
fixture = dict(modules=modules, school=school(modules), progress={}, current=None,
               engine=True, kind=True, reading=False)
page = (root / "index.html").read_text().replace("</body>", "<script>window.forgeCheckLessons=" +
    json.dumps(sorted(lesson_ids)) + ";window.forgeBook=" +
    json.dumps(fixture,ensure_ascii=False).replace("<",r"\u003c") + "</script>" + script + "</body>")
entry="/learn/01-pwd/notes?career=backend"
files = {"/": ("text/html", page.encode()),entry:("text/html",page.encode())}
for file in root.rglob("*"):
    if file.suffix in (".js", ".css", ".svg"):
        files["/static/" + file.relative_to(root).as_posix()] = (
            {".js":"text/javascript",".css":"text/css",".svg":"image/svg+xml"}[file.suffix], file.read_bytes())

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path not in files:
            self.send_error(404)
            return
        kind, data = files[self.path]
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(data)

with tempfile.TemporaryDirectory() as profile, ThreadingHTTPServer(("127.0.0.1",0), Handler) as http:
    threading.Thread(target=http.serve_forever, daemon=True).start()
    try:
        proc = subprocess.run([browser, "--headless", "--no-first-run", "--disable-gpu",
            "--disable-background-networking", "--user-data-dir="+profile,
            "--window-size=1366,860", "--virtual-time-budget=8000", "--dump-dom",
            f"http://127.0.0.1:{http.server_port}{entry}"], timeout=90, text=True, capture_output=True, errors="replace")
    except subprocess.TimeoutExpired as exc:
        detail = (exc.stderr or b"")[-2000:].decode(errors="replace")
        raise SystemExit("Chrome не завершил проверку за 90 с.\n" + detail) from None
    finally:
        http.shutdown()
    if proc.returncode or ">FORGE_UI_OK</body>" not in proc.stdout:
        _, marker, failure = proc.stdout.rpartition(">UI_ERROR ")
        if marker and not proc.returncode:
            raise SystemExit("Ошибка интерфейса · " + html.unescape(failure.partition("</body>")[0]))
        raise SystemExit(f"Ошибка интерфейса (Chrome {proc.returncode}).\n"
                         + proc.stdout[-900:] + "\n" + proc.stderr[-2500:])
    print("Интерфейс проверен. Уроков:",len(lesson_ids))
