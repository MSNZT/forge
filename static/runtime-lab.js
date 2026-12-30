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
  function pages(){
    const area=E("section","","runtimeLab"),plot=E("div","","traceDiagram"),out=E("output");
    area.dataset.runtime="pages";
    area.append(E("h4","Диапазон чтения в памяти"),E("p","В модели страница занимает 8 байтов. Каждая строка — одна страница, число в ячейке — адрес байта. Сдвинь начало с 6 на 7 при длине 2."));
    function control(name,max,value){
      const wrap=E("label"),range=E("input"),caption=E("span");
      range.type="range";range.min=0;range.max=max;range.value=value;
      range.oninput=paint;
      wrap.append(caption,range);area.append(wrap);
      return ()=>{caption.textContent=name+" · "+range.value;return Number(range.value)};
    }
    const start=control("Начальный адрес",15,6),size=control("Число байтов",8,2);
    function paint(){
      const a=start(),len=size(),end=a+len;
      const count=len?Math.floor((end-1)/8)-Math.floor(a/8)+1:0;
      const text=len?"Первый адрес "+a+", последний "+(end-1)+". Затронуто страниц — "+count+".":"Чтения нет. Затронуто страниц — 0.";
      plot.replaceChildren();
      picture(plot,{height:131,draw(s){
        for(let i=0;i<24;i++){
          const y=6+43*Math.floor(i/8);
          if(i%8===0) label(s,24,y+21,"№"+i/8,"minor");
          box(s,45+39*(i%8),y,35,String(i),i>=a&&i<end?"known":"idle");
        }
      }},text);
      out.textContent=text;
    }
    out.setAttribute("aria-live","polite");area.append(plot,out);paint();
    return area;
  }

  function slots(){
    return choices("slots","Занятые места и работа процессора",["Одно место","Два места"],mode=>{
      const capacity=mode+1;
      const states=[
        ["работает","нет",1,"Первая задача получила место. Горутина G1 исполняется на потоке с единственным P."],
        ["ждёт сеть","нет",1,"G1 приостановлена до готовности сокета. P доступен другой горутине, но работа G1 ещё не закончена."],
        ["ждёт сеть",mode?"работает":"отказ",capacity,mode?"Вторая отправка в slots прошла. G2 может исполнять Go-код, пока G1 ждёт. Одного P для этого достаточно.":"Буфер заполнен. TryStart сразу вернула false. Для второй работы горутина не создавалась."],
        ["ждёт сеть",mode?"готово":"отказ",1,mode?"G2 завершилась и освободила своё место. G1 всё ещё удерживает первое.":"Вторая задача не стоит в очереди. Без повторного вызова она не запустится."],
        ["готово",mode?"готово":"отказ",0,"Сокет стал доступен, G1 продолжила работу и вышла. Теперь свободны все места."]
      ];
      return player("GOMAXPROCS = 1",["Первая","Вторая","Занято"],states.map(([a,b,n,note])=>({
        height:123,values:[a,b,n+"/"+capacity],n,note
      })),(svg,s)=>{
        s.values.slice(0,2).forEach((v,i)=>box(svg,8+i*176,7,166,(i+1)+" · "+v,v==="работает"?"current":v==="ждёт сеть"?"stalled":"idle"));
        label(svg,180,65,"Буфер канала slots","minor");
        for(let i=0;i<capacity;i++)box(svg,180-80*capacity+160*i+4,79,152,i<s.n?"занято":"свободно",i<s.n?"known":"idle");
      });
    });
  }

  function ack(){
    return choices("ack","Когда можно снова писать в массив",["Без защиты","С подтверждением","С копией"],mode=>{
      const copy=mode===2,wait=mode===1;
      const steps=[
        ["PAY","—","—","Отправитель записал три байта. Получатель пока не видит пакет."],
        ["PAY","PAY","—",copy?"Отправитель скопировал данные в отдельный массив и передал срез копии.":"Получатель принял описание среза. Оба среза указывают на один массив. Чтение байтов ещё впереди."],
        [wait?"PAY":"NEW",copy||wait?"PAY":"NEW","—",wait?"Отправитель ждёт закрытия Ack. До подтверждения он не может перезаписать PAY.":copy?"Отправитель записал NEW в рабочий буфер. Копия осталась прежней.":"В этом возможном порядке отправитель успел перезаписать массив. Между перезаписью и чтением нет синхронизации, возникает гонка."],
        [wait?"PAY":"NEW",copy||wait?"PAY":"NEW",copy||wait?"PAY":"NEW",wait?"Получатель прочитал PAY, сохранил результат как строку и только затем закрыл Ack.":copy?"Получатель прочитал PAY из своей копии. За независимость пришлось заплатить копированием.":"Здесь получатель увидел NEW. При гонке на такой результат полагаться нельзя. Отправка среза не гарантирует завершения его обработки."],
        ...(wait?[["NEW","—","PAY","Отправитель дождался закрытия Ack и записал NEW. Получатель больше не использует переданный срез. Строка PAY сохранена."]]:[])
      ];
      return player("Передача пакета",["Буфер","Данные","Прочитано"],steps.map(([a,b,c,note])=>({height:137,values:[a,b,c],note})),(svg,s)=>{
        ["Рабочий массив",copy?"Срез копии":"Срез получателя","Строка"].forEach((title,i)=>{
          const y=6+i*45;
          label(svg,98,y+21,title,"minor");
          [...s.values[i].padEnd(3,"·")].forEach((ch,j)=>box(svg,198+j*52,y,46,ch,s.values[i]==="—"?"idle":s.values[i]==="PAY"?"known":"stalled"));
        });
      });
    });
  }

  function prune(){
    return choices("prune","Ссылки за пределами длины среза",["Только укоротить","Очистить хвост"],clear=>{
      const rows=[
        ["ABCD",4,"Сохраняем A и C. В этой модели каждый объект доступен только из массива очереди."],
        ["ACCD",4,"Записали C на место B. Ссылок на B больше нет. Две ячейки указывают на один C."],
        [clear?"AC––":"ACCD",2,clear?"В последние две ячейки записали nil и вернули срез длиной 2. Ссылки на D больше нет.":"Вернули срез длиной 2. Его массив по-прежнему содержит D. Пока массив нужен, сборщик видит эту ссылку."]
      ];
      return player("Очередь указателей",["Длина","Хвост","Достижимы"],rows.map(([arr,n,note])=>({
        height:153,arr,n,note,values:[String(n),n===4?"—":clear?"nil, nil":"C, D",[...new Set(arr.replaceAll("–",""))].join(", ")]
      })),(svg,s)=>{
        label(svg,180,18,"Ячейки исходного массива","minor");
        [...s.arr].forEach((v,i)=>{
          const x=12+86*i;
          if(v!=="–")line(svg,x+38,60,50+86*"ABCD".indexOf(v),108,"edge");
          box(svg,x,28,76,v==="–"?"nil":"→ "+v,i<s.n?"current":v==="–"?"idle":"stalled");
        });
        [..."ABCD"].forEach((v,i)=>box(svg,12+86*i,108,76,v,s.arr.includes(v)?"known":"idle"));
      });
    });
  }

  return {scheduler,garbage,budget,channel,pages,slots,ack,prune};
})();
