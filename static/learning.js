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
    const fields=["Рама (bike)","Работа (skill)","Мастер (mechanic)"], inputs=fields.map((name,i)=>{
      const label=E("label"), input=E("input");
      input.type="checkbox";input.checked=i===2;
      label.append(input,document.createTextNode(name));controls.append(label);
      return input;
    });
    function closure(){
      const known=inputs.map(c=>c.checked), implied=known.slice();
      const names=["bike","skill","mechanic"];
      const steps=[];
      if(known[2] && !known[1]){
        implied[1]=true;
        steps.push("mechanic → skill. У каждого мастера одна специализация.");
      }
      if(known[0] && known[1] && !known[2]){
        implied[2]=true;
        steps.push("(bike, skill) → mechanic. Для этой работы на раме определён единственный мастер.");
      }
      const missing=names.filter((_,i)=>!implied[i]);
      const summary=missing.length
        ? "Не хватает полей: "+missing.join(", ")+". "+(!known[0]
          ? "Номер рамы нельзя получить ни из одной зависимости."
          : "Для одной рамы возможны разные работы и мастера.")
        : known.every(Boolean)
          ? "Это суперключ с лишним полем. Убери skill или mechanic и проверь, что восстановится."
          : "Это минимальный ключ. Убери любое выбранное поле и проверь, что потеряется.";
      paint(names,[implied.map((v,i)=>known[i]?"Дано":v?"Выведено":"Неизвестно")],
        [...steps,summary].join(" "),(_,j)=>implied[j]&&!known[j]);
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

// Small deterministic models. No learner code is executed in the browser.
const goExamples = {
  77: {
    after:1, title:"Сравнение границ при доставке за 150 ₽",
    choices:["Сумма ≥ 1000","Сумма > 1000"],
    columns:["Корзина","Условие","Доставка"],
    run(strict){
      const rows=[999,1000,1001].map(n=>{
        const free=strict?n>1000:n>=1000;
        return [n+" ₽",String(free),free?"0 ₽":"150 ₽"];
      });
      return [rows,1,strict?"Ровно при 1000 ₽ появилась плата. Заказы на 999 и 1001 такую ошибку не обнаружат.":"При 1000 ₽ условие уже истинно. Измени знак и посмотри на среднюю строку."];
    }
  },
  78: {
    after:7, title:"Накопление суммы между итерациями",
    choices:["Сумма до цикла","Сумма внутри цикла","Пустой список"],
    columns:["Индекс","Цена","До","После"],
    run(mode){
      let sum=0;
      const rows=(mode===2?[]:[40,15,20]).map((price,i)=>{
        if(mode===1)sum=0;
        const before=sum;
        sum+=price;
        return [i,price,before,sum];
      });
      return [rows,rows.length-1,["Ответ 75. В начале каждого шага уже учтены все предыдущие покупки.","Ответ 20. При каждом новом товаре предыдущий итог теряется.","Ответ 0. Цикл не начался, функция вернула начальное значение суммы."][mode]];
    }
  },
  79: {
    after:5,title:"Изменение поля через копию и указатель",
    choices:["b := a","b := &a"],
    columns:["Операция","a.Paid","b.Paid"],
    run(pointer){
      const a={Paid:false}, b=pointer?a:{...a};
      const rows=[[pointer?"b := &a":"b := a",a.Paid,b.Paid]];
      b.Paid=true;
      rows.push(["b.Paid = true",a.Paid,b.Paid]);
      return [rows,1,pointer?"Обе переменные ведут к одной записи. Изменение видно и через a.":"У каждой записи своё поле Paid. Исходная запись a не изменилась."];
    }
  },
  34: {
    after:6,title:"Влияние ёмкости на запись в массив",
    choices:["all[:1]","all[:1:1]","Копия"],
    columns:["Срез","До","После добавления 99"],
    run(mode){
      const all=[10,20,30];
      if(mode===0)all[1]=99;
      return [[["all","10, 20, 30",all.join(", ")],["part","10","10, 99"]],0,
        ["У part есть запас ёмкости. Запись проходит по существующей второй ячейке all.","Длина и ёмкость равны 1. При добавлении нужен другой массив. До добавления первая ячейка общая.","У копии отдельные числа с самого начала. Даже до append запись в part[0] не затрагивает all."][mode]];
    }
  },
  35: {
    after:7,title:"Данные и ошибка последнего чтения",
    choices:["Данные и EOF","Только EOF","Данные и ошибка"],
    columns:["Буфер","n","err","В обработку"],
    run(mode){
      const n=mode===1?0:2, buf=n?"XYCDE":"ABCDE";
      return [[[buf,n,mode===2?"сбой":"EOF",buf.slice(0,n)||"пусто"]],0,
        ["Обработай XY, затем заверши чтение. Ранний выход по EOF потерял бы два байта.","Буфер может содержать старые байты. При n = 0 ни один из них не новый.","Сохрани XY и сообщи об ошибке. По этим данным нельзя считать сообщение полным."][mode]];
    }
  },
  36: {
    after:7,title:"Готовность канала к отправке",
    choices:["Есть место","Буфер полон","Канал nil"],
    columns:["Вариант","До отправки","Действие"],
    run(mode){
      const state=["0 из 1","1 из 1","nil"][mode];
      return [[["ch <- v",state,mode?"ожидание":"отправка"],["select с default",state,mode?"пропуск":"отправка"]],1,
        ["Значение помещается в буфер, получатель сейчас не нужен.","Никто не читает канал. Обычная отправка ждёт освобождения места, default позволяет выйти сразу.","Отправка в nil-канал заблокирована. В select эта ветка не готова, поэтому сработает default."][mode]];
    }
  },
  37: {
    after:3,title:"Один остаток, два покупателя",
    choices:["Раздельные блокировки","Одна критическая секция"],
    columns:["Шаг","Остаток","Выдано"],
    run(lock){
      const rows=lock?[["А вошёл",1,0],["А купил и вышел",0,1],["Б увидел 0",0,1]]:
        [["А прочитал 1",1,0],["Б прочитал 1",1,0],["А записал 0",0,1],["Б записал 0",0,2]];
      return [rows,rows.length-1,lock?"Б читает значение после завершения А. Один товар достался одному человеку.":"Оба увидели единицу. В счётчике остался ноль, но покупку подтвердили дважды. Это один из возможных порядков выполнения."];
    }
  },
  38: {
    after:6,title:"Фиксация статуса ответа",
    choices:["Сначала статус","Сначала тело"],
    columns:["Вызов","Статус клиента","Тело"],
    run(bodyFirst){
      const rows=bodyFirst?[["Write",200,"created"],["WriteHeader(201)",200,"created"]]:
        [["WriteHeader(201)",201,"пусто"],["Write",201,"created"]];
      return [rows,0,bodyFirst?"Первая запись тела уже закрепила 200. Поздний вызов WriteHeader не меняет ответ.":"Клиент увидит 201. Позже можно дописать тело, статус уже выбран."];
    }
  },
  39: {
    after:5,title:"Отсутствие строки и пустое поле",
    choices:["Заказ без курьера","Курьер назначен","Нет заказа"],
    columns:["Строки","courier_id","Scan"],
    run(mode){
      return [[[[1,"NULL","nil"],[1,17,"nil"],[0,"—","sql.ErrNoRows"]][mode]],0,
        ["Строка есть. У sql.NullInt64 поле Valid равно false. Можно показать «Ищем курьера».","Valid равно true. Идентификатор 17 можно взять из Int64.","Заказа нет. До проверки Valid обработай ошибку Scan. Для SUM без GROUP BY пустой набор обычно даёт одну строку с NULL, это другой запрос."][mode]];
    }
  }
};

function goExamplePanel(model){
  const box=E("section","","rentalDemo goExample");
  const controls=E("div","","demoControls"), grid=E("div","","demoGrid"), out=E("output");
  const table=E("table"), body=E("tbody");
  const head=table.createTHead().insertRow();
  for(const name of model.columns)head.append(E("th",name));
  table.append(body);
  table.setAttribute("aria-label",model.title);
  grid.append(table);
  out.setAttribute("aria-live","polite");
  const buttons=model.choices.map((name,i)=>B(name,()=>paint(i)));
  function paint(i){
    const [rows,focus,text]=model.run(i);
    buttons.forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
    body.replaceChildren();
    rows.forEach((values,j)=>{
      const row=body.insertRow();
      for(const value of values)row.append(E("td",String(value),j===focus?"changed":""));
    });
    if(!rows.length){
      const cell=body.insertRow().insertCell();
      cell.colSpan=model.columns.length;
      cell.textContent="Нет итераций";
    }
    out.textContent=text;
  }
  controls.append(...buttons);
  box.append(E("small","GO  /  МОДЕЛЬ"),E("h3",model.title),controls,grid,out);
  paint(0);
  return box;
}

// A small, local ER sketch. It never writes to the SQL editor.
function parseDesign(text) {
  const tables=new Map(), links=[], warnings=[];
  const id=/^[\p{L}_][\p{L}\d_]*$/u;
  const lines=text.split("\n");
  for(let i=0;i<lines.length;i++) {
    if(!lines[i].trim())continue;
    const [name,body,extra]=lines[i].split(":").map(s=>s.trim());
    if(!id.test(name)||!body||extra!==undefined||tables.has(name)){
      warnings.push("Строка "+(i+1)+". Укажи уникальное имя таблицы, двоеточие и поля.");
      continue;
    }
    const fields=new Map();
    tables.set(name,fields);
    for(const input of body.split(",")){
      const [raw,to,tail]=input.split(">").map(s=>s.trim());
      const primary=raw.startsWith("*"), field=primary?raw.slice(1).trim():raw;
      if(!id.test(field)||fields.has(field)||tail!==undefined){
        warnings.push("Строка "+(i+1)+". Проверь имя или повтор поля «"+input.trim()+"».");
        continue;
      }
      fields.set(field,{primary,to});
      if(to!==undefined) links.push({from:name+"."+field,to});
    }
    if(![...fields.values()].some(f=>f.primary))warnings.push("У "+name+" пока нет первичного ключа.");
  }
  for(const {from,to} of links) {
    const [table,key,extra]=to.split(".");
    if(extra!==undefined||!tables.get(table)?.has(key))warnings.push("Проверь ссылку "+from+" → "+(to||"?")+". Такого поля нет.");
  }
  return {tables,links,warnings};
}

function drawDesign(model) {
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("role","img");
  svg.setAttribute("aria-label","Связи таблиц. Стрелка указывает на поле родительской таблицы.");
  function add(tag,attrs,label) {
    const node=document.createElementNS(svg.namespaceURI,tag);
    for(const [key,val] of Object.entries(attrs))node.setAttribute(key,val);
    if(label!=null)node.textContent=label;
    svg.append(node);
    return node;
  }
  const pos=new Map();
  let y=10;
  const width=Math.max(300,...[...model.tables].flatMap(([name,fields])=>[name,...fields.keys()].map(s=>s.length*10+104)));
  for(const [name,fields] of model.tables){
    add("rect",{x:5,y,width,height:40+fields.size*27,rx:10,fill:"#fff",stroke:"#bdb6e7"});
    add("text",{x:17,y:y+23,fill:"#362575","font-weight":700},name);
    y+=35;
    for(const [field,{primary,to}] of fields){
      const key=name+"."+field;
      pos.set(key,y+10);
      add("text",{x:17,y:y+15,fill:"#20283f"},field);
      add("text",{x:width-8,y:y+15,"text-anchor":"end",fill:"#185b60","font-size":12},
          [primary?"PK":"",to!==undefined?"FK":""].filter(Boolean).join(" · "));
      y+=27;
    }
    y+=25;
  }
  let lane=width+12;
  for(const {from,to} of model.links){
    const a=pos.get(from),b=pos.get(to);
    if(!a||!b)continue;
    lane+=12;
    const x=width+5;
    add("path",{d:"M"+x+" "+a+" H"+lane+" V"+b+" H"+x,fill:"none",stroke:"#5942b7","stroke-width":1.8});
    add("path",{d:"M"+x+" "+b+" l7 -4 v8 z",fill:"#5942b7"});
  }
  svg.setAttribute("width",lane+8);
  svg.setAttribute("height",y);
  return svg;
}

function designProject(task) {
  const panel=E("section","","designProject");
  for(const [title,lines] of task.brief){
    const list=E("ul");
    for(const line of lines)list.append(E("li",line));
    panel.append(E("h2",title),list);
  }
  panel.append(box("Интерфейс приложения",task.contract),E("h2","Мой ER-эскиз"));
  const example="authors: *id, name\nbooks: *id, author_id > authors.id, title";
  panel.append(E("p","Одна строка на таблицу. Поставь * перед каждым полем первичного ключа. Для внешнего ключа укажи через > таблицу и поле. Пример из библиотеки"),E("samp",example));
  const key="forge-design-"+task.id;
  const sketch=E("textarea"), note=E("textarea"), output=E("div","","erCanvas"), status=E("output");
  sketch.placeholder="Имя таблицы: *ключ, поле";
  sketch.setAttribute("aria-label","Таблицы и связи");
  sketch.spellcheck=false;
  sketch.maxLength=4000;
  sketch.value=draftStore.getItem(key)||"";
  function paint() {
    const model=parseDesign(sketch.value);
    output.replaceChildren();
    if(model.tables.size)output.append(drawDesign(model));
    status.textContent=model.warnings.join("\n")||(model.tables.size
      ? "Таблиц — "+model.tables.size+". Ссылок — "+model.links.length+". PK — первичный ключ, FK — внешний."
      : "Введи первую таблицу, чтобы увидеть схему.");
  }
  sketch.oninput=()=>{draftStore.setItem(key,sketch.value);paint()};
  note.setAttribute("aria-label","Обоснование ключей");
  note.value=draftStore.getItem(key+"-note")||"";
  note.placeholder="Почему выбрал эти ключи? Какие изменения запрещены? Что останется в старом счёте после смены цены?";
  note.oninput=()=>draftStore.setItem(key+"-note",note.value);
  panel.append(sketch,status,output,E("h3","Почему схема устроена так"),note,
    E("p","Эскиз помогает найти опечатки в ссылках. Структуру таблиц, ключи и ограничения перенеси в SQL самостоятельно. Проверка читает только migration.sql."));
  paint();
  return panel;
}

function saleRace() {
  const panel=E("section","","hostDemo metricDemo queryDemo saleRace");
  const stock=E("input"), count=E("b"), action=picker([["commit","А фиксирует продажу"],["rollback","А отменяет продажу"]]);
  Object.assign(stock,{type:"range",min:"2",max:"9",value:"5"});
  stock.setAttribute("aria-label","Коробок до продажи");
  action.setAttribute("aria-label","Чем закончится продажа А");
  const result=E("output"), table=E("table"), body=table.createTBody();
  table.setAttribute("aria-label","События в двух транзакциях Read Committed");
  result.setAttribute("aria-live","polite");
  const header=table.createTHead().insertRow();
  for(const name of ["Шаг","Касса А","Касса Б"])header.append(E("th",name));
  function paint(){
    const n=Number(stock.value), commit=action.value==="commit";
    const left=commit?n-2:n, enough=left>=4;
    count.textContent="На складе "+n+" шт.";
    body.replaceChildren();
    for(const values of [
      ["1","Списала 2, осталось "+(n-2),"—"],
      ["2","Держит строку",n>=4?"Ждёт строку":"Уже отказ"],
      ["3",commit?"COMMIT":"ROLLBACK",n>=4?"Проверяет "+left+" ≥ 4":"Без ожидания"],
      ["4","—",enough?"Вернула "+(left-4):"Нет строк"]
    ]){
      const row=body.insertRow();
      for(const value of values)row.insertCell().textContent=value;
    }
    result.textContent="Остаток после обеих касс — "+(enough?left-4:left)+". "+
      (n<4?"До начала продажи Б уже видит меньше четырёх. Строка не подходит под WHERE, ждать незачем.":enough?
        "После снятия блокировки условие выполнено. Б списывает четыре. Даже если осталось ноль, RETURNING возвращает строку.":
        "Б дождалась фиксации А. Повторная проверка условия не прошла, поэтому списания Б нет.");
  }
  stock.oninput=action.onchange=paint;
  panel.append(E("b","Два UPDATE на одну строку"),E("p","Касса А покупает две коробки, Б — четыре. Обе списывают товар только при достаточном остатке. Б фиксирует успешную продажу."),count,stock,action,table,result);
  paint();
  return panel;
}
// Independent outcomes from the same diverged main, before publication.
function gitIntegrationDemo(){
  const panel=E("section","","rentalDemo integrationGraph"), controls=E("div","","demoControls");
  const ns="http://www.w3.org/2000/svg";
  function shape(parent,tag,attrs,content){
    const node=document.createElementNS(ns,tag);
    for(const [key,val] of Object.entries(attrs))node.setAttribute(key,val);
    if(content!==undefined)node.textContent=content;
    parent.append(node);
    return node;
  }
  panel.append(E("h3","Как изменится история main"),E("p","A — общий предок. Ты добавил валюту в B, коллега изменил тариф в C. Каждый вариант начинается с одного расхождения. Линия соединяет коммит с родителем слева."),controls);
  const svg=shape(panel,"svg",{viewBox:"0 0 450 182",role:"img",width:"100%"});
  const result=E("output");
  result.setAttribute("aria-live","polite");
  panel.append(result);
  const scenarios=[
    ["До объединения","main указывает на B. В origin/main уже есть C. Обычный push отклонят, потому что B не содержит C в своей истории."],
    ["rebase","Локальная main теперь на B′. Правка валюты применена заново поверх C. В истории main больше нет исходного B. Такой вариант подходит для неопубликованной работы."],
    ["merge","Локальная main теперь на M. Его первый родитель B, второй C. Оба исходных коммита остаются в истории вместе с их идентификаторами."]
  ];
  const buttons=scenarios.map(([title],i)=>B(title,()=>render(i)));
  controls.append(...buttons);
  function render(i){
    buttons.forEach((b,j)=>b.setAttribute("aria-pressed",String(i===j)));
    svg.replaceChildren();
    svg.setAttribute("aria-label",scenarios[i][1]);
    const points={A:[48,95],C:[206,132]};
    if(i!==1)points.B=[206,48];
    if(i===1)points["B′"]=[373,132];
    if(i===2)points.M=[373,48];
    const edge=(a,b)=>{
      const [x1,y1]=points[a],[x2,y2]=points[b];
      shape(svg,"line",{x1,y1,x2,y2,stroke:"#918bb3","stroke-width":3});
    };
    edge("A","C");
    if(i!==1)edge("A","B");
    if(i===1)edge("C","B′");
    if(i===2){edge("B","M");edge("C","M");}
    const head=["B","B′","M"][i];
    for(const [name,[x,y]] of Object.entries(points)){
      const active=head===name;
      shape(svg,"circle",{cx:x,cy:y,r:19,fill:active?"#5842c6":"#edeaff",stroke:"#7665c9"});
      const style={x,"text-anchor":"middle","font-size":15,"font-weight":650};
      shape(svg,"text",{...style,y:y+5,fill:active?"white":"#28204f"},name);
      if(active||name==="C")shape(svg,"text",{...style,y:name==="C"?y+40:y-28,fill:"currentColor"},active?"main":"origin/main");
    }
    result.textContent=scenarios[i][1]+" Ссылка origin/main до отправки остаётся на C.";
  }
  render(0);
  return panel;
}
