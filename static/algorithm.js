"use strict";

// Each experiment computes both the explanation and its picture from one snapshot.
const forgeDiagrams = (() => {
  const ns="http://www.w3.org/2000/svg";
  function node(parent,tag,attrs,text){
    const el=document.createElementNS(ns,tag);
    for(const [name,value] of Object.entries(attrs))el.setAttribute(name,value);
    if(text!==undefined)el.textContent=text;
    parent.append(el);
    return el;
  }
  const label=(s,x,y,text,cls="")=>node(s,"text",{x,y,class:cls},text);
  const line=(s,x1,y1,x2,y2,cls="")=>node(s,"line",{x1,y1,x2,y2,class:cls});
  function picture(host,scene,description){
    const svg=node(host,"svg",{viewBox:"0 0 360 "+scene.height,role:"img","aria-label":description});
    node(svg,"title",{},description);
    scene.draw(svg);
  }
  function scheduler(host,frame){
    const [running,ready,waiting]=frame;
    picture(host,{height:158,draw(s){
      function box(x,y,w,title,value,style){
        label(s,x+w/2,y-9,title,"minor");
        const group=node(s,"g",{class:style});
        node(group,"rect",{x,y,width:w,height:36,rx:8});
        label(group,x+w/2,y+23,value,"value");
      }
      line(s,58,47,302,47,"lit");
      box(6,29,100,"Поток ОС","M1","idle");
      box(130,29,100,"Ресурс Go","P1","known");
      box(254,29,100,"Исполнение",running,"current");
      box(6,110,168,"Готовы",ready,ready==="—"?"idle":"known");
      box(186,110,168,"Ждут сеть",waiting,"idle");
    }},'Один поток M1 с P1 выполняет '+running+'. Готовы '+ready+'. Ожидают сеть '+waiting);
  }
  function memory(host,step,frame){
    const labels=["Кеш","A","B","C","D","E"];
    const points=[[36,42],[123,42],[218,42],[315,42],[123,115],[218,115]];
    const alive=k=>k===0||frame[1].includes(labels[k]);
    picture(host,{height:157,draw(s){
      function arrow(x,y,end,on){
        const color=on?"#99e8d1":"#a8b2c7",sign=Math.sign(end-x);
        node(s,"path",{d:"M"+x+" "+y+" H"+end,stroke:color,"stroke-width":2,fill:"none"});
        node(s,"path",{d:`M${end-sign*7} ${y-4} L${end} ${y} L${end-sign*7} ${y+4}`,stroke:color,"stroke-width":2,fill:"none"});
      }
      for(let j=0;j<3;j++){
        const start=points[j][0]+27,end=points[j+1][0]-27;
        if((j===0 && step>=2)||(j===1 && step>=1)){
          if(step<3)label(s,(start+end)/2,47,"×","cut");
        }else if(step<3)arrow(start,42,end,alive(j+1));
      }
      if(step<3){
        arrow(149,109,192,false);arrow(192,121,149,false);
        label(s,269,119,"цикл","minor");
      }
      points.forEach(([x,y],k)=>{
        const removed=step===3&&k>0;
        const g=node(s,"g",{class:removed?"released":alive(k)?"known":"idle"});
        node(g,"rect",{x:x-25,y:y-18,width:50,height:36,rx:10});
        label(g,x,y+5,removed?"·":labels[k],"value");
      });
      label(s,180,80,step===3?"Память можно использовать снова":"Зелёный путь от корня сохраняет объект","minor");
    }},frame.join(". "));
  }
  return {node,label,line,picture,memory,scheduler};
})();

function searchCostDemo(){
  const box=E("section","","searchCost"), control=E("label"), slider=E("input");
  const size=E("strong"), summary=E("output");
  slider.type="range";
  slider.min="0";
  slider.max="12";
  slider.value="5";
  slider.setAttribute("aria-label","Число элементов");
  control.append("Размер среза ",size,slider);
  box.append(E("h3","Сколько сравнений нужно для поиска"),
    E("p","В отсортированном срезе лежат числа от 0 до n − 1. Ищем отсутствующее число n. Считаем только сравнения значений с искомым числом."),control);
  const rows=["Линейный поиск","Бинарный поиск"].map(title=>{
    const row=E("div","","costRow"), value=E("b"), meter=E("div","","costTrack"), fill=E("div");
    meter.setAttribute("aria-hidden","true");
    meter.append(fill);
    row.append(E("span",title),value,meter);
    box.append(row);
    return {value,fill};
  });
  summary.setAttribute("aria-live","polite");
  box.append(summary);
  function paint(){
    const n=2**slider.valueAsNumber;
    size.textContent="n = "+n;
    slider.setAttribute("aria-valuetext",String(n));
    const a=Array.from({length:n},(_,i)=>i);
    let linear=0,binary=0,l=0,r=n;
    for(const x of a){
      linear++;
      if(x===n)break;
    }
    while(l<r){
      const mid=l+Math.floor((r-l)/2);
      binary++;
      if(a[mid]<n)l=mid+1;
      else r=mid;
    }
    [linear,binary].forEach((count,i)=>{
      rows[i].value.textContent=String(count);
      rows[i].fill.style.width=(100*count/n)+"%";
    });
    summary.textContent="Число сравнений при n = "+n+". Линейный поиск — "+linear+
      ", бинарный — "+binary+". "+(n<4?
      "На коротких срезах разница мала. Увеличь размер.":"Бинарный поиск исключает сразу часть отсортированного диапазона. Стоимость сортировки здесь не учитывается.");
  }
  slider.oninput=paint;
  paint();
  return box;
}

const algorithmLab = (() => {
  const {node,label,line,picture}=forgeDiagrams;
  // An index, value and caption stay aligned, even when the algorithm moves a boundary.
  function cells(values,marked=[],focus=[],captions={},note=""){
    return {height:118,draw(s){
      const step=344/values.length;
      values.forEach((v,k)=>{
        const x=8+step*(k+.5),active=focus.includes(k);
        const g=node(s,"g",{class:active?"current":marked.includes(k)?"known":"idle"});
        label(g,x,17,k,"minor");
        node(g,"rect",{x:x-step/2+2,y:28,width:step-4,height:38,rx:7});
        label(g,x,52,v,"value");
        if(captions[k])label(g,x,84,captions[k],"accent");
      });
      label(s,180,109,note,"minor");
    }};
  }
  // Keep the input and the derived state on screen together. Copy at capture
  // time so a later mutation never changes a previous frame.
  function pairedRows(topName,top,bottomName,bottom,topFocus=[],bottomFocus=[],caption=""){
    const rows=[[topName,top.slice(),topFocus.slice()],[bottomName,bottom.slice(),bottomFocus.slice()]];
    return {height:166,draw(s){
      rows.forEach(([name,values,focus],k)=>{
        const y=k*72,step=344/values.length;
        label(s,180,y+14,name,"minor");
        values.forEach((v,i)=>{
          const x=8+step*(i+.5);
          const box=node(s,"g",{class:focus.includes(i)?"current":v==="·"?"idle":"known"});
          node(box,"rect",{x:x-step/2+2,y:y+22,width:step-4,height:28,rx:5});
          label(box,x,y+41,v,"value");
          label(s,x,y+64,i,"minor");
        });
      });
      label(s,180,159,caption,"accent");
    }};
  }
  function searchFrame(a,l,r,mid){
    const done=l===r;
    const scene=cells(a,range(l,r),done?[l]:[mid],{},
      done?"Граница · "+l:"Непроверенные индексы · ["+l+", "+r+")");
    return {height:scene.height,draw(s){
      scene.draw(s);
      // l and r are gaps between elements, including the gap at len(a).
      for(const i of new Set([l,r])){
        const x=8+344*i/a.length;
        line(s,x,25,x,70,"cursor");
        label(s,Math.max(22,Math.min(338,x)),85,done?"L = R":i===l?"L":"R","minor");
      }
    }};
  }
  function graph(points,edges,seen,now,values,weighted=false,route=[]){
    return {height:175,draw(s){
      for(const [a,b,w] of edges){
        const [x,y]=points[a],[u,v]=points[b];
        const onPath=route.some((to,i)=>i>0 && ((route[i-1]===a && to===b)||(route[i-1]===b && to===a)));
        line(s,x,y,u,v,onPath?"pathEdge":a===now||b===now?"lit":"");
        if(weighted){
          node(s,"circle",{cx:(x+u)/2,cy:(y+v)/2,r:11,class:"tag"});
          label(s,(x+u)/2,(y+v)/2+4,w,"weight");
        }
      }
      points.forEach(([x,y],k)=>{
        const g=node(s,"g",{class:k===now?"current":seen.includes(k)?"known":"idle"});
        node(g,"circle",{cx:x,cy:y,r:19});
        label(g,x,y+5,String.fromCharCode(65+k),"value");
        label(g,x,y+36,values[k]??"","minor");
      });
    }};
  }
  function timeline(slots,t,chosen){
    return {height:150,draw(s){
      const x=v=>28+v*37;
      for(let v=0;v<=8;v++){
        line(s,x(v),24,x(v),140);
        label(s,x(v),16,v,"minor");
      }
      slots.forEach(([a,b,w],i)=>{
        const y=30+i*28;
        const g=node(s,"g",{class:chosen.includes(i)?"known":"idle"});
        node(g,"rect",{x:x(a),y,width:x(b)-x(a),height:21,rx:5});
        const id=String.fromCharCode(65+i);
        label(g,(x(a)+x(b))/2,y+15,w==null?id:id+" · "+w,"value");
      });
      line(s,x(t),23,x(t),142,"cursor");
    }};
  }
  const range=(l,r)=>Array.from({length:Math.max(0,r-l)},(_,i)=>l+i);
  const names=a=>a.map(i=>String.fromCharCode(65+i)).join(" ")||"—";
  function pathTo(parent,target){
    const path=[];
    for(let v=target;v!==undefined;v=parent[v])path.push(v);
    return path.reverse();
  }
  const routeText=path=>path.map(i=>names([i])).join(" → ");
  const experiments={
    42:["Сумма продаж за период",["Дни 2–4","Только первый день"],["Слагаемое","Накоплено","Период"],(alt,add)=>{
      const a=[4,2,7,3,5],l=alt?0:1,r=alt?1:4,p=[0];
      add("—",0,"—","Перед первым днём продаж ещё нет. Поэтому в начале таблицы стоит ноль.",pairedRows("Продажи · a",a,"Сумма первых i значений · p",[0,"·","·","·","·","·"],[],[0],"p[0] = 0"));
      a.forEach((v,i)=>{
        p.push(p[i]+v);
        add(v,p[i+1],"—",`День ${i+1} добавил ${v}. До границы ${i+1} накоплено ${p[i]} + ${v} = ${p[i+1]}.`,
          pairedRows("Продажи · a",a,"Сумма первых i значений · p",[...p,...Array(4-i).fill("·")],[i],[i+1],"p["+(i+1)+"] = p["+i+"] + a["+i+"]"));
      });
      add("—",p[r],p[r]-p[l],`Из суммы первых ${r} дней вычитаем сумму первых ${l}. Получаем ${p[r]} − ${p[l]} = ${p[r]-p[l]}.`,pairedRows("Продажи · a",a,"Сумма первых i значений · p",p,range(l,r),[l,r],"p["+r+"] − p["+l+"] = "+(p[r]-p[l])));
    }],
    43:["Два платежа на сумму 10",["Есть два платежа по 5","Только одна пятёрка"],["Сумма","Ищем","Индексы"],(alt,add)=>{
      const a=alt?[5,2,6,1]:[5,2,6,5],seen=new Map();
      for(const [i,x] of a.entries()){
        const j=seen.get(10-x),found=j!==undefined;
        add(x,10-x,found?j+" и "+i:"—",found?`В таблице уже есть ${10-x} с индексом ${j}. Текущий платёж имеет другой индекс.`:
          `Сначала ищем ${10-x} среди предыдущих платежей. Совпадения нет, запоминаем ${x}.`,
          cells(a,range(0,i),found?[j,i]:[i],{[i]:"сейчас"},`В таблице до поиска · ${[...seen.keys()].join(", ")||"пусто"}`));
        if(found)return;
        if(!seen.has(x))seen.set(x,i);
      }
      add("—","—","нет пары","Все платежи проверены. Единственную пятёрку нельзя использовать дважды.",cells(a,range(0,a.length)));
    }],
    44:["Минимальная длина окна с суммой от порога",["Нужно хотя бы 8","Нужно хотя бы 14"],["Границы","Сумма","Мин. длина"],(alt,add)=>{
      const a=[2,3,1,6,2],goal=alt?14:8;
      let l=0,sum=0,best=Infinity;
      for(let r=0;r<a.length;r++){
        sum+=a[r];
        while(true){
          if(sum>=goal)best=Math.min(best,r-l+1);
          add(`[${l}, ${r+1})`,sum,best===Infinity?"—":best,sum>=goal?
            `Порог достигнут. Запомним длину ${r-l+1} и попробуем убрать слева ${a[l]}.`:
            r===a.length-1?"Справа больше нет элементов. Самое короткое подходящее окно уже найдено.":"Сумма ниже порога. Сдвиг левой границы её только уменьшит, поэтому расширяем окно вправо.",
            cells(a,range(l,r+1),[l,r],l===r?{[l]:"L=R−1"}:{[l]:"L",[r]:"R−1"},`Окно [L, R) · порог ${goal}`));
          if(sum<goal)break;
          sum-=a[l++];
        }
      }
    }],
    45:["Следующее большее значение",["Резкий рост","Равные значения"],["Индекс","Стек индексов","Ответ на шаге"],(alt,add)=>{
      const a=alt?[3,3,3,4]:[5,2,1,4,6],stack=[],answers=Array(a.length).fill("·");
      const state=(focus,changed)=>pairedRows("Исходные числа",a,"Индекс следующего большего",answers,focus,changed,
        "Стек индексов · "+(stack.join(" → ")||"пусто"));
      for(const [i,v] of a.entries()){
        while(stack.length && a[stack.at(-1)]<v){
          const k=stack.pop();
          answers[k]=i;
          add(i,stack.join(" ")||"—",k+" → "+i,`Для ${a[k]} первое строго большее значение равно ${v}. Убираем индекс ${k}. Проверим новую вершину.`,
            state([k,i],[k]));
        }
        stack.push(i);
        add(i,stack.join(" "),"—",`Индекс ${i} остаётся в стеке, пока не встретится строго большее число.`,state([i],[]));
      }
      for(const k of stack)answers[k]=-1;
      add("—",stack.join(" "),answers.join(", "),"Для оставшихся индексов справа нет большего значения. Записываем −1. Внизу показан весь срез ответов в исходном порядке.",state([],stack));
    }],
    46:["Порядок обращений в LRU",["Повторно читаем A","Повторно читаем B"],["Запрос","Результат","Вытеснен"],(alt,add)=>{
      const cache=[];
      for(const key of ["A","B",alt?"B":"A","C"]){
        const i=cache.indexOf(key);
        if(i>=0)cache.splice(i,1);
        cache.unshift(key);
        const gone=cache.length>2?cache.pop():null;
        add(key,i<0?"Промах":"Попадание",gone||"—",gone?`Свободных мест нет. Дольше всех без обращения оставался ${gone}, поэтому его удаляем.`:
          i>=0?"Обращение обновило порядок. Вторую копию ключа хранить не нужно.":"Добавляем новый ключ в начало списка.",
          cells([cache[0],cache[1]||"·"],cache.length===2?[1]:[],[0],{0:"Недавно",1:cache.length===2?"Давно":"Свободно"},"Порядок обращений · ёмкость 2"));
      }
    }],
    47:["Первая подходящая версия",["Первая версия ≥ 4","Версия ≥ 12 отсутствует"],["Левая","Правая","Середина"],(alt,add)=>{
      const a=[1,2,4,4,4,7,9],x=alt?12:4;
      let l=0,r=a.length;
      while(l<r){
        const mid=l+Math.floor((r-l)/2);
        add(l,r,mid,a[mid]<x?`${a[mid]} меньше ${x}. Весь отрезок до середины включительно можно пропустить.`:
          `${a[mid]} подходит, но левее может быть ещё один ответ. Оставим индекс ${mid} правой границей.`,
          searchFrame(a,l,r,mid));
        if(a[mid]<x)l=mid+1;else r=mid;
      }
      add(l,r,"—",l===a.length?"Получили длину массива. Подходящей версии нет, обращаться по этому индексу нельзя.":`Границы сошлись на индексе ${l}. Слева все версии меньше ${x}.`,
        searchFrame(a,l,r,null));
    }],
    48:["Путь в дереве поиска",["Найти 6","Найти 5"],["Ключ","Ищем","Действие"],(alt,add)=>{
      const keys=[8,4,12,2,6,10,14],x=alt?5:6,visited=[];
      const points=[[180,21],[95,75],[265,75],[48,136],[136,136],[224,136],[312,136]];
      const edges=range(1,7).map(i=>[Math.floor((i-1)/2),i]);
      // Render actual keys in this tree instead of vertex names.
      function tree(i){
        const scene=graph(points,edges,visited.slice(),i,[]);
        return {height:175,draw(s){
          scene.draw(s);
          s.querySelectorAll(".value").forEach((el,k)=>el.textContent=keys[k]);
        }};
      }
      let i=0;
      while(i<keys.length){
        const v=keys[i],dir=x<v?"влево":"вправо";
        add(v,x,x===v?"найден":dir,x===v?"Ключ совпал. Дальше спускаться не нужно.":`${x} ${x<v?"меньше":"больше"} ${v}. По свойству дерева поиска идём ${dir}.`,tree(i));
        if(v===x)return;
        visited.push(i);
        i=2*i+(x<v?1:2);
      }
      add("—",x,"нет","Нужного потомка нет. В другой ветви такого ключа быть не может.",tree(-1));
    }],
    49:["Очередь обхода в ширину",["Связный граф","Изолировать E"],["Вершина","Очередь","До E"],(alt,add)=>breadth(alt?[[0,1],[0,2],[1,3],[2,3]]:links,[0],add)],
    50:["Минимальная стоимость пути до E",["Прямая дорога стоит 9","Прямая дорога стоит 2"],["Закрепили","Цена","До E"],(alt,add)=>{
      const edges=[[0,1,1],[1,3,2],[3,4,1],[0,2,5],[2,4,2],[0,4,alt?2:9]];
      const adjacent=Array.from({length:5},()=>[]);
      for(const [a,b,w] of edges){adjacent[a].push([b,w]);adjacent[b].push([a,w])}
      const parent=[];
      const d=[0,Infinity,Infinity,Infinity,Infinity],done=[],fixed=d.map(()=>false);
      for(let k=0;k<5;k++){
        let v=-1;
        for(let i=0;i<d.length;i++){
          if(!fixed[i] && (v<0 || d[i]<d[v])) v=i;
        }
        if(v<0 || !Number.isFinite(d[v])) break;
        fixed[v]=true;
        done.push(v);
        const better=[];
        for(const [u,w] of adjacent[v]){
          if(d[v]+w<d[u]){
            d[u]=d[v]+w;
            parent[u]=v;
            better.push(`${names([u])} = ${d[v]} + ${w}`);
          }
        }
        const route=pathTo(parent,4);
        add(names([v]),d[v],d[4],v===4?`Только сейчас цена до E окончательна. Маршрут ${routeText(route)} стоит ${d[4]}.`:
          "Текущий путь до E выделен золотым. "+(better.length?"Улучшили "+better.join(", ")+".":"Ничего улучшить не удалось."),
          graph([[32,88],[120,22],[178,138],[239,22],[325,88]],edges,done.slice(),v,d.map(n=>isFinite(n)?n:"∞"),true,route));
        if(v===4)break;
      }
    }],
    51:["Минимальное число монет для суммы 6",["Монеты 1, 3, 4","Только 3 и 4"],["Сумма","Остаток → монет","Минимум"],(alt,add)=>{
      const coins=alt?[3,4]:[1,3,4],dp=[0];
      for(let i=1;i<=6;i++){
        const prev=coins.filter(v=>v<=i).map(v=>i-v);
        dp[i]=1+Math.min(...prev.map(k=>dp[k]));
        const show=n=>isFinite(n)?String(n):"∞";
        add(i,prev.map(k=>k+" → "+show(dp[k])).join(" · ")||"—",show(dp[i]),
          i===6?(alt?"После четвёрки остаётся недостижимая сумма 2. Две тройки дают 6.":"После четвёрки нужны две единицы. Две тройки дают ту же сумму всего за две монеты."):isFinite(dp[i])?
          "Сравниваем число монет для подсвеченных остатков. К минимуму прибавляем одну последнюю монету.":"Для этой суммы нет достижимого остатка. Бесконечность означает, что размен пока невозможен.",
          cells([...dp.map(show),...Array(6-i).fill("·")],prev,[i],{},"Индекс — сумма, значение — число монет"));
      }
    }],
    130:["Пиковая нагрузка",["Встреча на границе","Перекрытие на час"],["Час","Активны","Пик"],(alt,add)=>{
      const slots=[[0,3],[1,4],[alt?2:3,6],[5,8]];
      let peak=0;
      for(const t of [...new Set(slots.flat())].sort((a,b)=>a-b)){
        const active=range(0,slots.length).filter(i=>slots[i][0]<=t && t<slots[i][1]);
        peak=Math.max(peak,active.length);
        const ends=slots.filter(v=>v[1]===t).length,starts=slots.filter(v=>v[0]===t).length;
        add(t,active.length,peak,"Завершилось заявок — "+ends+", началось — "+starts+". "+(active.length?"После всех изменений в этот час активны "+names(active)+".":"Все заявки завершились."),timeline(slots,t,active));
      }
    }],
    131:["Сумма из блоков Фенвика",["Первые 7 дней","Первые 8 дней"],["Граница","Блок","Сумма"],(alt,add)=>{
      const a=[3,1,2,4,1,2,5,3];
      const bit=Array(a.length+1).fill(0);
      a.forEach((value,k)=>{
        for(let i=k+1;i<bit.length;i+=(i&-i))bit[i]+=value;
      });
      let sum=0;
      add(alt?8:7,"—",0,"На схеме показаны исходные дни. В дереве их суммы уже собраны в блоки. Начинаем с правой границы.",pairedRows("Дни · a",a,"Суммы блоков · bit",["·",...bit.slice(1)],[],[],"Ячейка 0 служебная"));
      for(let r=alt?8:7;r>0;){
        const size=r&-r,l=r-size,v=bit[r];
        sum+=v;
        add(r,size,sum,"Ячейка bit["+r+"] хранит сумму "+v+" на участке ["+l+", "+r+"). "+(l?"Следующая граница — "+l+".":"Дошли до нуля."),
          pairedRows("Дни · a",a,"Суммы блоков · bit",["·",...bit.slice(1)],range(l,r),[r],"bit["+r+"] = "+v+" · диапазон ["+l+", "+r+")"));
        r=l;
      }
    }],
    132:["Ближайшая точка выдачи",["Источники A и E","Только источник A"],["Сейчас","Очередь","До E"],(alt,add)=>breadth(links,alt?[0]:[0,4],add)],
    133:["Выбор совместимых броней",["Длинная стоит 9","Длинная стоит 15"],["Бронь","Взять / пропустить","Лучший доход"],(alt,add)=>{
      const slots=[[0,2,5],[2,4,6],[0,5,alt?15:9],[5,8,4]],d=[0],sets=[[]];
      slots.forEach(([a,b,w],i)=>{
        let p=0,right=i;
        while(p<right){
          const mid=p+Math.floor((right-p)/2);
          if(slots[mid][1]<=a)p=mid+1;
          else right=mid;
        }
        const take=d[p]+w;
        d.push(Math.max(take,d[i]));
        sets.push(take>d[i]?[...sets[p],i]:sets[i]);
        add(names([i]),take+" / "+d[i],d[i+1],`За ${names([i])} заплатят ${w}. Длина совместимого префикса равна ${p}, d[${p}] = ${d[p]}. Лучший набор среди первых ${i+1} предложений — ${names(sets[i+1])}.`,timeline(slots,b,sets[i+1]));
      });
    }]
  };
  const links=[[0,1],[0,2],[1,3],[2,3],[3,4]];
  function breadth(edges,sources,add){
    const parent=[],q=sources.slice(),dist=Array(5).fill(null),seen=[];
    let head=0;
    const adjacent=dist.map(()=>[]);
    for(const [a,b] of edges){adjacent[a].push(b);adjacent[b].push(a)}
    sources.forEach(v=>dist[v]=0);
    function step(v,msg){
      const route=dist[4]===null?[]:pathTo(parent,4);
      if(route.length>1)msg+=" Путь до E по первым обнаруженным рёбрам — "+routeText(route)+".";
      else if(route.length===1)msg+=" E сама является источником. Длина пути до неё равна нулю.";
      add(v<0?"—":names([v]),names(q.slice(head)),dist[4]??"∞",msg,
        graph([[26,79],[115,23],[115,135],[216,79],[324,79]],edges,seen.slice(),v,dist.map(n=>n??"∞"),false,route));
    }
    step(-1,sources.length>1?"Помещаем оба склада в очередь. Числа под вершинами покажут расстояния до ближайшего склада.":"Начинаем с A. До неё самой ноль шагов. Остальным расстояние пока не назначено.");
    while(head<q.length){
      const v=q[head++],fresh=[];
      seen.push(v);
      for(const u of adjacent[v]){
        if(dist[u]!==null)continue;
        parent[u]=v;dist[u]=dist[v]+1;q.push(u);fresh.push(u);
      }
      step(v,fresh.length?`Добавляем ${names(fresh)} на расстоянии ${dist[v]+1}. Отмечаем их сразу при постановке в очередь.`:
        head<q.length?"У всех соседей уже есть расстояние. Повторно их не ставим.":"Очередь пуста. Знак ∞ остаётся только у недостижимых вершин.");
    }
  }
  return function mount(root,id){
    const config=experiments[id];
    if(!config)return;
    const [title,options,columns,build]=config;
    const section=E("section","","algoExperiment"),select=E("select");
    select.setAttribute("aria-label","Исходные данные · "+title);
    options.forEach(text=>select.add(new Option(text)));
    const slot=E("div");
    function refresh(){
      const frames=[],scenes=[];
      build(select.selectedIndex===1,(a,b,c,why,scene)=>{
        frames.push([String(a),String(b),String(c),why]);scenes.push(scene);
      });
      const player=E("forge-trace");
      player.model={columns,frames,render:(host,i)=>picture(host,scenes[i],frames[i].join(". "))};
      slot.replaceChildren(player);
    }
    section.append(E("h3",title),select,slot);
    root.append(section);
    select.onchange=refresh;
    refresh();
  };
})();
