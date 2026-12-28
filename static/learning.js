"use strict";

// Navigation uses the same canonical task objects as the workspace and exams.
function studyPlan(role) {
  const panel=E("section","","studyPlan");
  const groups=role.blocks.map(block=>blockModules(block).flatMap(m=>m.items));
  const pending=groups.findIndex(group=>!group.every(done));
  const focus=Math.max(0,Math.min(pending<0?groups.length-3:pending,groups.length-3));
  const header=E("div","","planHeader");
  header.append(E("h2",role.name), B("Вся программа →",()=>showRole(role),"back"));
  const line=E("ol");
  role.blocks.slice(focus,focus+3).forEach((block,i)=>{
    const n=focus+i, tasks=groups[n], count=tasks.filter(done).length;
    const li=E("li"), link=B("",()=>showRole(role,n));
    const label=n===pending?"Следующий блок":n===pending+1 && n===1 && role.key==="backend"?"Можно параллельно":"Блок "+(n+1);
    link.append(E("small",count===tasks.length?"Практика пройдена":count?"В работе":label),
      E("b",block[0]),E("span",count+" из "+tasks.length+" заданий"));
    li.classList.toggle("onPath",n===pending);
    li.append(link);line.append(li);
  });
  panel.append(header,line);
  return panel;
}

function modelMap() {
  const map=E("section","","modelMap");
  map.append(E("h2","Прокат велосипедов"),E("p","Читай связи в обе стороны. У одного клиента может быть много выдач. Каждая выдача оформлена на одного клиента."));
  const list=E("ol");
  for(const [name,key,description] of [
    ["Клиент","client","Один человек"],["Выдача","rental","Один договор"],
    ["Позиция","rental + bike","Одна рама в договоре"],["Велосипед","bike","Один экземпляр"]]){
    const li=E("li");
    li.append(E("strong",name),E("code",key),E("span",description));
    list.append(li);
  }
  map.append(list,E("p","Велосипед 8 можно сдавать много раз. В договоре 51 он встречается только один раз. Поэтому для позиции нужны оба номера. В занятиях про магазин и кинотеатр проверь, где встречается та же связь."));
  return map;
}

function rentalDemo(id) {
  const demo=E("section","","rentalDemo");
  demo.dataset.lab=id;
  const title=E("h3"), controls=E("div","","demoControls"), grid=E("div","","demoGrid"), result=E("output");
  result.setAttribute("aria-live","polite");
  demo.append(E("small","ПРОКАТ  /  ЭКСПЕРИМЕНТ"),title,controls,grid,result);
  function paint(head,rows,summary,mark=()=>false) {
    const table=E("table"), header=E("tr");
    for(const text of head) header.append(E("th",text));
    table.createTHead().append(header);
    const body=table.createTBody();
    rows.forEach((row,i)=>{
      const tr=body.insertRow();
      row.forEach((v,j)=>{
        const cell=tr.insertCell();
        cell.textContent=v;
        if(mark(i,j))cell.classList.add("changed");
      });
    });
    grid.replaceChildren(table);
    result.textContent=summary;
  }
  function toggle(label,checked,render) {
    const el=E("label"), input=E("input");
    input.type="checkbox";input.checked=checked;
    el.append(input,document.createTextNode(label));controls.append(el);
    input.onchange=()=>render(input.checked);
    render(checked);
  }
  function scale(label,min,max,value,render,step=1) {
    const el=E("label"), input=E("input"), amount=E("b");
    Object.assign(input,{type:"range",min,max,step,value});
    el.className="demoScale";
    el.append(document.createTextNode(label),amount,input);
    controls.append(el);
    input.oninput=()=>{amount.textContent=input.value;render(Number(input.value))};
    input.oninput();
  }
  if(id==="106"){
    title.textContent="Один договор — один клиент";
    toggle("Записать вторую раму на клиента 9",false,other=>{
      paint(["Договор","Клиент","Рама"],[[31,7,8],[31,other?9:7,3],[32,9,6]],
        other?"У договора 31 два разных клиента. Это опровергает зависимость rental → client.":"У договора 31 две позиции, но обе принадлежат клиенту 7. Нарушений в этой выборке нет.",
        (i,j)=>other && i<2 && j===1);
    });
  } else if(id==="107"){
    title.textContent="Сколько строк появится в позициях?";
    scale("Велосипедов в заявке 51",0,5,3,n=>{
      const rows=[8,3,5,12,16].slice(0,n).map(b=>[51,b]);
      rows.push([53,8]);
      paint(["Заявка","Велосипед"],rows,"Заявки 51, 52 и 53 остаются в базе. Позиций всего "+rows.length+". "+(n?"У пустой заявки 52 нет строки в позициях.":"Теперь без позиций две заявки — 51 и 52."),(i,j)=>i<n&&j===1);
    });
  } else if(id==="108"){
    title.textContent="Исправь название рамы 8";
    toggle("Использовать единый справочник",false,joined=>{
      paint(["Заявка","Рама","Модель","Цена"],[[51,8,joined?"Urban":"City",120],[51,3,"Road",200],[53,8,"Urban",150]],
        joined?"Одно изменение в frames видно в обеих выдачах. Цены сохранились у позиций.":"Исправили только последнюю выдачу. У рамы 8 теперь два разных текущих названия.",
        (i,j)=>i!==1&&j===2);
    });
  } else if(id==="109"){
    title.textContent="Пункт 4 переехал";
    toggle("Изменить адрес в справочнике",true,move=>{
      const address=move?"Набережная":"Лесная";
      paint(["Договор","Пункт","Куда вернуть"],[[61,4,address],[62,4,address],[63,5,"Парк"]],
        move?"Одна правка в hubs изменила результат JOIN для двух договоров. Пункт 5 остался на месте.":"До переезда оба договора указывают на Лесную. Посмотри, какие строки затронет переезд.",
        (i,j)=>move&&i<2&&j===2);
    });
  } else if(id==="110"){
    title.textContent="Какие поля можно восстановить?";
    const fields=["Рама","Работа","Мастер"], inputs=fields.map((name,i)=>{
      const label=E("label"), input=E("input");
      input.type="checkbox";input.checked=i===2;
      label.append(input,document.createTextNode(name));controls.append(label);
      return input;
    });
    function closure(){
      const known=inputs.map(c=>c.checked), implied=known.slice();
      if(known[2])implied[1]=true;
      if(known[0]&&known[1])implied[2]=true;
      const n=known.filter(Boolean).length;
      paint(fields,[implied.map((v,i)=>known[i]?"Дано":v?"Выведено":"?")],
        implied.every(Boolean)?n===3?"Это суперключ. Убери поле «Работа» или «Мастер», чтобы получить минимальный ключ.":"Получены все поля. Это минимальный ключ.":!known[0]?"Из специализации и мастера нельзя вывести раму.":"У одной рамы может быть несколько видов работ. Нужен ещё мастер или вид работы.",
        (_,j)=>implied[j]&&!known[j]);
    }
    inputs.forEach(c=>c.onchange=closure); closure();
  } else if(id==="111"){
    title.textContent="Измени сегодняшний тариф";
    scale("Рублей за час",60,240,150,rate=>{
      paint(["Источник","Часов","Итого"],[["Каталог",2,rate*2+" ₽"],["Чек",2,"240 ₽"]],
        rate===120?"Сегодня суммы совпадают. Сдвинь ползунок и проверь, какая сумма зависит от текущей ставки.":"При пересчёте по каталогу сумма отличалась бы на "+Math.abs(rate*2-240)+" ₽. В чеке зафиксирована ставка 120 ₽.",
        (i,j)=>i===0&&j===2&&rate!==120);
    },10);
  }
  return demo;
}

function gitDemo(id) {
  const box=E("section","","rentalDemo gitDemo"), title=E("h3"), row=E("div","","demoControls"),
    graph=E("div","","gitGraph"), output=E("output");
  box.dataset.lab=id;
  output.setAttribute("aria-live","polite");
  box.append(E("small","GIT  /  МОДЕЛЬ ИСТОРИИ"),title,row,graph,output);
  const lane=(name,labels)=>{
    const line=E("div","","gitLane");
    line.append(E("strong",name));
    labels.forEach(label=>line.append(E("span",label)));
    graph.append(line);
  };
  if(id==="146"){
    title.textContent="Какая версия сейчас в файле rate?";
    const stages=[
      ["Старт",0,0,0,"Все видят тариф 120. Твоя main и origin/main указывают на A."],
      ["Коллега сделал push",1,0,0,"Коллега отправил B. У тебя обе ссылки ещё на A, поэтому status не показывает отставание."],
      ["git fetch origin",1,1,0,"Теперь Git знает про B. Твоя main на один коммит позади, файл на диске по-прежнему содержит 120."],
      ["git merge --ff-only origin/main",1,1,1,"Локальная main передвинулась на B. В файле 150. Нового коммита слияния не понадобилось."]
    ];
    const history=advanced=>advanced?["A · 120","B · 150"]:["A · 120"];
    const choices=stages.map(([label],i)=>B(label,()=>render(i)));
    function render(step){
      const [,server,tracking,local,why]=stages[step];
      choices.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===step)));
      graph.replaceChildren();
      lane("Общая main",history(server));
      lane("origin/main",history(tracking));
      lane("Твоя main",history(local));
      lane("cat rate",[local?"150":"120"]);
      output.textContent=why;
    }
    row.append(...choices);
    render(0);
    return box;
  }
  if(id==="114"){
    title.textContent="Найди первую ошибку за три проверки";
    const scale=E("input"), caption=E("label"), restart=B("Сначала",reset);
    scale.type="range";scale.min=1;scale.max=8;scale.value=5;
    let good,bad,turn;
    const advance=B("Проверить середину",()=>{
      const mid=Math.floor((good+bad)/2);
      const broken=mid>=Number(scale.value);
      if(broken)bad=mid;else good=mid;
      turn++;
      paint("Версия "+mid+(broken?" уже сломана.":" работает."));
    });
    function paint(msg){
      const ended=bad-good===1;
      advance.disabled=ended;
      graph.replaceChildren();
      const strip=E("div","","bisectStrip");
      for(let n=0;n<=8;n++){
        const cell=E("span",n,n<=good?"ok":n>=bad?"bad":"unknown");
        if(!ended&&n===Math.floor((good+bad)/2))cell.classList.add("midpoint");
        if(ended&&n===bad)cell.classList.add("firstBad");
        strip.append(cell);
      }
      graph.append(strip);
      output.textContent=msg+" "+(ended?"Первая ошибка в версии "+bad+". Проверок — "+turn+".":"Последняя подтверждённая рабочая версия — "+good+", первая известная с ошибкой — "+bad+". Следующая проверка — "+Math.floor((good+bad)/2)+".");
    }
    function reset(){
      good=0;bad=8;turn=0;
      caption.firstChild.textContent="Внести ошибку в версию "+scale.value;
      paint("Начальные границы заданы.");
    }
    caption.className="demoScale";
    caption.append(document.createTextNode("Версия"),scale);
    scale.oninput=reset;
    row.append(caption,advance,restart);reset();
    return box;
  }
  const recovery=id==="112";
  title.textContent=recovery?"Что осталось после удаления ветки?":"Откуда взялся новый коммит?";
  const choices=recovery?["До удаления","Удалить draft","Вернуть rescue"]:["До переноса","cherry-pick","rebase"];
  const buttons=choices.map((name,index)=>B(name,()=>paint(index)));
  function paint(step){
    buttons.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===step)));
    graph.replaceChildren();
    if(recovery){
      lane("main",["A · база"]);
      if(step!==1)lane(step===0?"draft":"rescue",["A","B · тариф"]);
      lane("reflog",["B · тариф","A · база"]);
      output.textContent=["Два имени указывают на разные коммиты. Сейчас ты в main.","Имя draft исчезло. В журнале HEAD осталась запись о переходе с B на A.","Новая ветка указывает на тот же B. Мы не меняли main и не создавали копию коммита."][step];
    }else{
      lane("main",step===1?["A","D · настройки","B′ · тариф"]:["A","D · настройки"]);
      lane("feature",step===2?["A","D","B′ · тариф","C′ · выгрузка"]:["A","B · тариф","C · выгрузка"]);
      output.textContent=["Общий предок — A. В main и feature продолжили работу независимо.","В main появился B′. У него другой родитель, но та же правка тарифа. Выгрузка осталась в feature.","В feature изменения B и C воспроизведены после D. Ветка main осталась на месте."][step];
    }
  }
  row.append(...buttons);paint(0);
  return box;
}
