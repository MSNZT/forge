"use strict";

// Educational schedules, not samples taken from the user's Go process.
const goRuntimeLab = (() => {
  const {picture,node,label,line} = forgeDiagrams;
  function box(svg,x,y,w,text,style="idle"){
    const g=node(svg,"g",{class:style});
    node(g,"rect",{x,y,width:w,height:32,rx:7});
    label(g,x+w/2,y+21,text,"value");
  }
  function player(title, columns, steps, draw) {
    const view=E("forge-trace");
    view.model={
      title, columns, frames:steps.map(s=>[...s.values,s.note]),
      render(host,i){
        const s=steps[i];
        picture(host,{height:s.height,draw:svg=>draw(svg,s)},title+". "+s.values.join(", ")+". "+s.note);
      }
    };
    return view;
  }
  function choices(id,title,options,make){
    const area=E("section","","runtimeLab"),group=E("div","","runtimeChoices"),stage=E("div");
    area.dataset.runtime=id;
    group.setAttribute("role","group");
    group.setAttribute("aria-label",title);
    const buttons=options.map((name,i)=>B(name,()=>choose(i)));
    function choose(i){
      buttons.forEach((b,k)=>b.setAttribute("aria-pressed",String(k===i)));
      stage.replaceChildren(make(i));
    }
    group.append(...buttons);
    area.append(E("h4",title),group,stage);
    choose(0);
    return area;
  }
  function scheduler(){
    return choices("schedule","Кто получит процессор во время ожидания G1?",[
      "Сеть · 1 P","Системный вызов · 1 P","Вычисления · 2 P"
    ],mode=>{
      const steps=[];
      const add=(m1,m2,queue,wait,note)=>{
        const lanes=[m1,m2];
        const running=lanes.filter(m=>m.p).map(m=>m.g);
        steps.push({height:209,lanes,queue,wait,values:[running.join(", ")||"—",queue,wait],note});
      };
      const run=(g,p="P1")=>({p,g}), idle={}, blocked={blocked:true};
      if(mode===2){
        add(run("G1"),run("G2","P2"),"G3","—","В этом сценарии все задачи вычислительные. ОС дала время двум потокам. Каждый поток держит собственный P. G3 готова, но третьего P нет.");
        add(run("G1"),run("G3","P2"),"G2","—","Допустимый вариант вытеснения. G2 приостановлена и остаётся готовой. Её место заняла G3. Внешнего события G2 не ждёт.");
        add(run("G2"),run("G3","P2"),"—","—","G1 закончилась. M1 получил готовую G2. До вытеснения G2 исполнялась на M2. Её стек и состояние следуют за горутиной.");
        add(idle,run("G3","P2"),"—","—","G2 завершилась. Второй свободный ресурс не ускорит оставшуюся G3 автоматически. Для этого сам расчёт должен допускать разделение.");
      }else{
        add(run("G1"),idle,"G2, G3","—","G1 выполняется на M1 с ресурсом P1. Горутины G2 и G3 готовы. Вторая строка показывает возможный дополнительный поток.");
        if(mode===0){
          add(run("G2"),idle,"G3","G1 · сеть","В сокете пока нет данных. Runtime приостанавливает G1. Тот же поток M1 с тем же P1 может продолжать работу с G2.");
          add(run("G2"),idle,"G3, G1","—","Поступило уведомление о готовности сокета. G1 теперь может повторить чтение. В этом варианте G2 всё ещё исполняется.");
          add(run("G1"),idle,"G3","—","G2 закончилась. Планировщик выбрал G1. Её выполнение продолжается с сохранённого места. G3 могла быть выбрана раньше.");
        }else{
          add(blocked,run("G2"),"G3","G1 · вызов","В системном вызове заблокирован сам M1 вместе с G1. Показан момент после передачи P1 другому потоку M2. G2 продолжает работу на M2.");
          add(idle,run("G2"),"G3, G1","—","Системный вызов завершился. P1 занят. В этом варианте G1 возвращена в очередь, а M1 не выполняет пользовательский Go-код.");
          add(idle,run("G1"),"G3","—","После завершения G2 ресурс P1 остался на M2. Теперь G1 продолжает работу на M2, хотя начинала на M1.");
        }
      }
      return player("Потоки и горутины",["Выполняются","Готовы","Ожидание"],steps,(s,f)=>{
        ["Поток ОС","Ресурс","Go-код"].forEach((t,i)=>label(s,[49,163,294][i],18,t,"minor"));
        f.lanes.forEach((m,k)=>{
          const y=30+47*k;
          if(m.p)line(s,76,y+16,260,y+16,"lit");
          box(s,4,y,90,"M"+(k+1));
          if(m.blocked)box(s,116,y,239,"G1 · в системном вызове","stalled");
          else {
            box(s,116,y,94,m.p||"—",m.p?"known":"idle");
            box(s,232,y,123,m.g||"—",m.p?"current":"idle");
          }
        });
        label(s,88,148,"Готовы","minor");label(s,270,148,"Ожидание","minor");
        box(s,4,158,168,f.queue);box(s,186,158,169,f.wait,f.wait==="—"?"idle":"stalled");
      });
    });
  }
  function garbage(){
    return choices("gc","Что останется в куче после обхода?",[
      "Кеш хранит A","Ссылка удалена","A нужен горутине"
    ],mode=>{
      // Mark from actual edges. A and B form a cycle, C is always reachable.
      const edges=[mode===0?[2]:[],mode===2?[4,2]:[4],[3],[2],[]];
      const names=["Кеш","Стек","A","B","C"];
      const pending=[],marked=new Set(),done=new Set(),steps=[];
      function discover(v){
        if(!marked.has(v)){marked.add(v);pending.push(v)}
      }
      function record(note,swept=false){
        const states=names.map((_,i)=>done.has(i)?"готов":marked.has(i)?"в очереди":swept?"свободно":"не найден");
        const list=a=>Array.from(a,x=>names[x]).join(", ")||"—";
        steps.push({height:219,states,swept,values:[list(pending),list(done),swept?list([2,3,4].filter(i=>!marked.has(i))):"ещё рано"],note});
      }
      record("Два источника ссылок показаны сверху. A и B ссылаются друг на друга. Стек всегда удерживает C. Пока обход не начался, освобождать память нельзя.");
      for(const root of [0,1])edges[root].forEach(discover);
      record("Обнаружены объекты, на которые указывают корни. Их собственные ссылки ещё предстоит просмотреть.");
      while(pending.length){
        const i=pending.shift();
        edges[i].forEach(discover);done.add(i);
        record(["","","При просмотре A найдена ссылка на B. Добавляем B в очередь.","B указывает на уже отмеченный A. Повторно обходить A не нужно. Цикл не зацикливает разметку.","У C нет исходящих ссылок. Новых объектов этот шаг не добавляет."][i]);
      }
      record(marked.has(2)?"До A существует путь от корня. Через A достижим B. Все три объекта остаются живыми.":"До A и B нет пути от корней. Цикл сам себя не удерживает. Их память можно использовать повторно. C остаётся живым.",true);
      return player("Разметка и очистка",["На обход","Просмотрены","Освобождено"],steps,(s,f)=>{
        function arrow(x,y,x2,y2){
          const a=Math.atan2(y2-y,x2-x);
          line(s,x,y,x2,y2,"lit");
          node(s,"path",{d:"M0 0 L-8 -4 L-8 4 Z",fill:"#c2b9ff",transform:"translate("+x2+" "+y2+") rotate("+a*180/Math.PI+")"});
        }
        box(s,12,10,109,"Кеш");box(s,199,10,149,"Стек горутины");
        if(edges[0].length)arrow(66,43,60,101);
        if(edges[1].length>1)arrow(228,43,82,101);
        arrow(287,43,301,101);
        if(f.states[2]!=="свободно"){arrow(99,111,138,111);arrow(138,128,99,128)}
        for(let i=2;i<=4;i++){
          const x=17+(i-2)*121,t=f.states[i];
          box(s,x,103,82,names[i],t==="готов"?"known":t==="в очереди"?"current":t==="свободно"?"released":"idle");
          label(s,x+41,155,t,"minor");
        }
        label(s,180,199,f.swept?"Очистка завершена":"Разметка · память пока занята","accent");
      });
    });
  }
  function budget(){
    const area=E("section","","runtimeLab"),slider=E("input"),title=E("h4","Как GOGC меняет цель размера кучи"),plot=E("div","","traceDiagram"),out=E("output");
    area.dataset.runtime="budget";
    slider.type="range";slider.min=25;slider.max=200;slider.step=25;slider.value=100;
    slider.setAttribute("aria-label","GOGC в процентах");
    out.setAttribute("aria-live","polite");
    function paint(){
      const pct=Number(slider.value),extra=110*pct/100,goal=100+extra;
      const fmt=n=>n.toLocaleString("ru-RU");
      const text="GOGC = "+pct+"%. Цель ≈ 100 + (100 + 10) × "+fmt(pct/100)+" = "+fmt(goal)+" МиБ.";
      plot.replaceChildren();
      picture(plot,{height:129,draw(s){
        label(s,180,21,"Цель ≈ "+fmt(goal)+" МиБ","value");
        node(s,"rect",{x:20,y:39,width:320,height:26,rx:4,class:"idle"});
        node(s,"rect",{x:20,y:39,width:100,height:26,class:"known"});
        node(s,"rect",{x:120,y:39,width:extra,height:26,class:"current"});
        line(s,20+goal,30,20+goal,73,"cursor");
        label(s,180,94,"Живые данные · 100 МиБ","minor");
        label(s,180,115,"Запас роста · "+fmt(extra)+" МиБ","accent");
      }},text);
      out.textContent=text;
    }
    slider.oninput=paint;
    area.append(title,plot,slider,out,E("p","Шкала фиксирована от 0 до 320 МиБ. Сравни 50% и 100%. При той же скорости выделений меньший запас обычно означает более частые циклы. Здесь не учитываются GOMEMLIMIT и минимальная цель runtime."));
    paint();
    return area;
  }
  function channel(){
    return choices("handoff","Когда отправитель может продолжить работу?",["Без буфера","Буфер на одно число"],mode=>{
      const steps=[],add=(a,b,value,note)=>steps.push({height:148,values:[a,b,value],note});
      add("Работает","Готова","—","G1 хочет отправить число 7. G2 готова к исполнению, но ещё не начала приём. В этой модели один P.");
      if(mode){
        add("Работает","Готова","7","Место свободно. Отправка завершена. G1 может продолжать работу, хотя G2 ещё не читала число.");
        add("Завершена","Работает","7","G1 уже завершилась. Пока другая горутина имеет доступ к каналу, значение в буфере доступно для получения.");
        add("Завершена","Читает","—","G2 прочитала 7 из буфера. Освободилось место для следующего значения.");
      }else{
        add("Ожидает","Готова","—","У канала нет места для хранения числа. G1 приостанавливается на отправке, освобождая возможность исполнения G2.");
        add("Готова","Читает","—","G2 получает 7 непосредственно от отправителя. Теперь G1 может продолжить выполнение. Это не значит, что G2 уже обработала данные.");
        add("Работает","Завершена","—","В этом варианте G2 завершилась до возобновления G1. Возможен и другой порядок. Договор канала гарантирует передачу, но не очередность следующего шага.");
      }
      return player("Передача числа 7",["G1 · отправка","G2 · приём","В буфере"],steps,(s,f)=>{
        const [a,b,v]=f.values;
        label(s,59,25,"G1","minor");label(s,301,25,"G2","minor");
        label(s,180,25,mode?"Буфер":"Канал","minor");
        line(s,59,59,301,59,"lit");
        box(s,2,43,114,a,a==="Ожидает"?"stalled":a==="Работает"?"current":"idle");
        box(s,134,43,92,mode?v:"0 мест",v==="7"?"known":"idle");
        box(s,244,43,114,b,b==="Читает"?"known":b==="Работает"?"current":"idle");
        label(s,180,112,b==="Читает"?"G2 получила 7":a==="Ожидает"?"G1 ждёт получателя":v==="7"?"7 хранится в канале":b==="Завершена"?"Передача завершена":"Отправка 7 →","accent");
      });
    });
  }
  return {scheduler,garbage,budget,channel};
})();
