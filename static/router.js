"use strict";

// Same route table on the local server and inside the standalone reader.
// Only public course IDs go into the URL. Session keys and drafts stay local.
const routing = (() => {
  const offline = location.protocol === "file:";
  const address = () => offline ? location.hash.slice(1) || "/" : location.pathname + location.search;
  const href = path => offline ? "#" + path : path;
  const parse = path => new URL(path, "https://forge.invalid/");
  const taskPath = (t, mode="task", role=null) =>
    "/learn/" + encodeURIComponent(t.id) + "/" + mode +
    (role?.blocks.some(b=>b[2].includes(Number(locate(t).id))) ? "?career="+role.key : "");
  const lessonPath = (m,role=null) => taskPath(m.items.find(t=>!done(t))||m.items[0],"theory",role);
  const rolePath = (role,index) => "/careers/"+role.key+
    (role.blocks[index] ? "?block="+role.blocks[index][2][0] : "");
  let current="", restoring=false, pending=false, parked=null;
  const title = name => {document.title=name+" · Forge"};
  function record(path, name, replace=false) {
    title(name);
    if(restoring) {current=path;return}
    if(path===current && path===address()) return;
    const method=replace||!current?"replaceState":"pushState";
    history[method]({forge:path},"",href(path));
    current=path;
  }
  function link(label,path,cls="") {
    const a=element("a",label,"routeLink "+cls);
    a.href=href(path);
    a.dataset.forge=path;
    return a;
  }
  function lesson(mode,name) {
    const role=careerBlock(moduleNow)?career:null;
    record(taskPath(item,mode,role),name);
    $("forge-trail").render(moduleNow,role,mode);
  }
  function catalogue(group) {
    record(group?"/tracks/"+group.key:"/",group?.name || "Направления");
  }
  function rememberSearch(value) {
    record(value?"/?q="+encodeURIComponent(value):"/","Направления",true);
  }
  function notFound(path) {
    openPage("missing");
    career=null;
    campus.append(heading("404","Урок не найден","Проверь адрес или выбери тему из каталога."),link("К направлениям","/","cta"));
    record(path,"Страница не найдена",true);
  }
  function park(data) {
    if(data.current && data.run) parked={id:data.current,run:data.run};
  }
  function resume(t) {
    if(parked?.id!==t.id)return false;
    run=parked.run;parked=null;
    return true;
  }
  async function releaseParked() {
    if(!parked)return true;
    const old=parked;
    if(!confirm("В другом задании работает лаборатория «"+(byID(old.id)?.title||old.id)+"». Остановить её и удалить временные файлы перед запуском новой?"))return false;
    const res=await fetch("/stop/"+encodeURIComponent(old.id),{
      method:"POST",headers:{"X-Forge":state.token,"X-Run":old.run}
    });
    await reply(res);
    parked=null;
    return true;
  }
  function panel(name) {
    if(!current)return;
    const u=parse(current);
    if(name)u.searchParams.set("panel",name);
    else u.searchParams.delete("panel");
    record(u.pathname+u.search,document.title.replace(/ · Forge$/,""),true);
  }
  const overlays={practice:"practice",shift:"shift",interview:"interview",path:"path",help:"help"};
  function showPanel(key){
    if(Object.hasOwn(overlays,key)) $("#"+overlays[key]).click();
    else if(key?.startsWith("atlas-") && /^[a-zA-Z0-9_-]+$/.test(key)) watch(key.slice(6));
  }
  async function display(path,initial,direct) {
    const url=parse(path), params=url.searchParams;
    const page=url.pathname.replace(/\/+$/,"")||"/";
    const nodes=page.split("/").slice(1);
    const [kind,slug,mode]=nodes;
    if(page==="/") {
      catalog();
      if(params.has("q")){
        const field=campus.querySelector('input[type="search"]');
        field.value=params.get("q");field.dispatchEvent(new Event("input",{bubbles:true}));
      }
    } else if(page==="/careers") showProfessions();
    else if(kind==="tracks" && nodes.length===2 && tracks.some(g=>g.key===slug))catalog(slug);
    else if(kind==="careers" && nodes.length===2 && roleBy(slug)){
      const role=roleBy(slug);
      const n=role.blocks.findIndex(b=>String(b[2][0])===params.get("block"));
      showRole(role,n<0?undefined:n);
    } else if(kind==="learn" && nodes.length===3 && byID(slug) && ["theory","task","notes","recap"].includes(mode)){
      let t=byID(slug);
      if(session && session.ids[session.pos]!==slug){
        if(initial)t=byID(session.ids[session.pos]);
        else if(!confirm("Выйти из серии? Её черновики будут удалены."))return false;
        else {
          await transition(t,null);
          if(session)return false;
        }
      }
      if (t.assessmentOnly && !session?.assessment) {
        const module=locate(t);
        const role=roleBy(params.get("career")) || roleBy("backend");
        const block=role.blocks.findIndex(b=>b[2].includes(Number(module.id)));
        if(block>=0)showRole(role,block);
        else catalog(trackFor(module).key);
        return true;
      }
      const previous=career;
      const role=roleBy(session?.assessment?.role||params.get("career"));
      career=role?.blocks.some(b=>b[2].includes(Number(locate(t).id)))?role:null;
      const tab=session?.blind && (session.assessment||!session.passed[t.id]) ? "task" : mode;
      if(t===item && !document.body.classList.contains("portal")){
        document.body.classList.remove("show");nav();read(tab);
      } else {
        // Browser history and links from the catalogue must never discard files.
        const advance = direct && !session && tab==="task" && run && passedRun===run &&
          !document.body.classList.contains("portal") && moduleNow.items[moduleNow.items.indexOf(item)+1]===t;
        if(advance) await transition(t,null,true);
        const ok=advance ? item===t : await select(t,false,tab);
        if(!ok){career=previous;return false}
      }
      if (tab==="theory" && params.get("find") && item===t) {
        const query=params.get("find");
        const destination=parse(current);
        destination.searchParams.set("find",query);
        current=destination.pathname+destination.search;
        lessonText.focus(query);
      }
    } else notFound(path);
    showPanel(params.get("panel"));
    return true;
  }
  async function go(path,fromBrowser=false,initial=false) {
    if(restoring||busy){
      if(fromBrowser)pending=true;
      return;
    }
    if(!initial&&path===current&&path===address()){document.body.classList.remove("show");return}
    const previous=current;
    const savedTop=Number(roundStore.getItem("position:"+path))||0;
    restoring=true;
    try{
      for(const dialog of document.querySelectorAll("dialog[open]"))dialog.close();
      if(!await display(path,initial,!initial && !fromBrowser))current=previous;
      if(!pending){
        const method=initial||fromBrowser||current===previous?"replaceState":"pushState";
        history[method]({forge:current},"",href(current));
        if(fromBrowser && savedTop && current===path) {
          requestAnimationFrame(()=>{
            if(current!==path)return;
            if(document.body.classList.contains("portal"))window.scrollTo(0,savedTop);
            else $("#read").scrollTop=savedTop;
          });
        }
      }
    }finally{
      restoring=false;
      flush();
    }
  }
  function flush() {
    if(!busy&&!restoring&&pending){
      pending=false;
      queueMicrotask(()=>go(address(),true));
    }
  }
  function init(data) {
    park(data);
    history.scrollRestoration="manual";
    function savePosition(event){
      if(!current||restoring)return;
      const portal=document.body.classList.contains("portal");
      if((event.currentTarget===window)!==portal)return;
      roundStore.setItem("position:"+current,portal?scrollY:$("#read").scrollTop);
    }
    window.addEventListener("scroll",savePosition,{passive:true});
    $("#read").addEventListener("scroll",savePosition,{passive:true});
    addEventListener("message",event=>{
      const key=event.data?.forgeAlgorithm;
      if($("#viewer").open && event.source===$("#screen iframe")?.contentWindow &&
          typeof key==="string" && /^[a-zA-Z0-9_-]+$/.test(key)) panel("atlas-"+key);
    });
    addEventListener("popstate",()=>go(address(),true));
    if(offline)addEventListener("hashchange",()=>{if(address()!==current)go(address(),true)});
    document.addEventListener("click",event=>{
      const a=event.target.closest("a[data-forge]");
      if(!a||event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.altKey||event.shiftKey)return;
      event.preventDefault();
      go(a.dataset.forge);
    });
    for(const [key,id] of Object.entries(overlays)) {
      $("#"+id).addEventListener("click",()=>{if($("dialog[open]"))panel(key)});
    }
    for(const dialog of document.querySelectorAll("dialog")){
      dialog.addEventListener("close",()=>{
        if(!$("dialog[open]") && current && parse(current).searchParams.has("panel"))panel(null);
      });
    }
    return go(address(),true,true);
  }
  return {link,taskPath,lessonPath,rolePath,record,catalogue,lesson,rememberSearch,init,flush,panel,
    park,resume,releaseParked,hasParked:()=>!!parked,parkedTask:()=>parked&&!byID(parked.id)?.assessmentOnly&&byID(parked.id)};
})();

customElements.define("forge-trail",class extends HTMLElement {
  render(m,role,mode) {
    const group=trackFor(m), label=role?role.name:group.name;
    const path=role?routing.rolePath(role,role.blocks.indexOf(careerBlock(m))):"/tracks/"+group.key;
    const locationLabel={task:"Задание",theory:"Теория",notes:"Заметки",recap:"Итог"};
    this.replaceChildren(routing.link(label,path),element("span","/"),
      routing.link(m.title,routing.taskPath(item,"theory",role)),element("span","/"),
      element("b",locationLabel[mode]));
    this.setAttribute("aria-label","Путь к уроку");
  }
});
