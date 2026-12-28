"use strict";

// Frames come from the lesson. This component never runs or modifies student code.
customElements.define("forge-trace", class extends HTMLElement {
  connectedCallback(){
    if(this.children.length) return;
    const {columns,frames}=this.model, last=frames.length-1;
    const head=E("div","","traceHead"), counter=E("span");
    head.append(E("strong","Пошаговая модель"),counter);
    const panel=E("div","","traceCells"), diagram=E("div","","traceDiagram");
    const cells=columns.map(label=>{
      const cell=E("div"),value=E("b");
      cell.append(E("span",label),value);
      panel.append(cell);
      return value;
    });
    let cursor=0;
    const readout=E("output"), controls=E("div","","traceControls");
    readout.setAttribute("aria-live","polite");
    const slider=E("input");
    slider.type="range";
    slider.min=0;
    slider.max=last;
    slider.setAttribute("aria-label","Шаг модели");
    const stop=()=>{
      clearInterval(this.timer);
      this.timer=null;
      play.textContent=cursor===last?"Повторить":"Пуск";
    };
    const seek=i=>{stop();paint(i)};
    const back=B("←",()=>seek(cursor-1)), next=B("→",()=>seek(cursor+1));
    back.setAttribute("aria-label","Шаг назад");
    next.setAttribute("aria-label","Шаг вперёд");
    const play=B("Пуск",()=>{
      if(this.timer) return stop();
      if(cursor===last) paint(0);
      play.textContent="Пауза";
      this.timer=setInterval(()=>paint(cursor+1),4300);
    });
    this.stopPlayback=stop;
    slider.oninput=()=>seek(slider.valueAsNumber);
    controls.append(play,back,slider,next);
    this.append(head,diagram,panel,readout,controls);
    const paint=i=>{
      cursor=Math.max(0,Math.min(last,i));
      const frame=frames[cursor];
      counter.textContent=(cursor+1)+" из "+frames.length;
      slider.value=cursor;
      slider.setAttribute("aria-valuetext",counter.textContent);
      back.disabled=cursor===0;
      next.disabled=cursor===last;
      if(cursor===last || !this.timer) stop();
      cells.forEach((value,k)=>{
        const changed=value.textContent!==frame[k];
        value.parentNode.classList.toggle("changed",changed && cursor>0);
        if(changed)value.textContent=frame[k];
      });
      this.draw(diagram,cursor,frame);
      readout.textContent=frame[3];
    };
    paint(0);
  }
  disconnectedCallback(){this.stopPlayback?.()}
  draw(target,i,frame){
    const row=(name,values,style)=>{
      const strip=E("div","","traceStrip");
      strip.append(E("span",name));
      values.forEach((v,k)=>strip.append(E("b",v,style(k))));
      target.append(strip);
    };
    target.replaceChildren();
    switch(this.dataset.lab){
      case "121":
        for(const offset of [0,8]){
          const bytes=Array.from({length:8},(_,k)=>offset+k);
          row(offset?"8–15":"0–7",bytes.map(n=>n>=+frame[0]?"·":n===0?"OK":n<8?"–":"ID"),
            k=>offset+k>=+frame[0]?"":offset?"live":k?"gap":"hot");
        }
        break;
      case "122":
        row("Буфер",frame[1].split(" "),k=>k<[0,3,1,0][i]?"live":"");
        break;
      case "123":
        row("Вызовы",i===1?["handler","→","next"]:["handler"],k=>k===1?"edge":"live");
        if(i>0)row("Доступ",[i===1?"v":"a","→",i===3?"42":"8"],k=>k===1?"edge":"hot");
        break;
      case "124":
        row("Массив",frame[0].split(" "),k=>i===1 && k===2?"hot":i<3 && k<2?"live":"");
        row(i===3?"Копия":"Окно",frame[2].split(" "),k=>i===3 || k===2?"hot":"live");
        break;
      case "125":
        row("Поток",["G1","G2","G3"],k=>frame[0]==="G"+(k+1)?"live":frame[2].includes("G"+(k+1))?"gap":frame[1].includes("G"+(k+1))?"hot":"");
        break;
      case "126":
        row("Доступ",["Запись",i===3?"←":"→","Чтение"],k=>k===1?"edge":k===(i===1||i===2?2:0)?"live":"");
        row("Данные",frame[1].split(""),()=>i===4?"hot":"live");
        break;
      case "127":
        if(i===3){target.append(E("span","Все пять объектов собраны"));break}
        row("Ссылки",["Кеш",i<2?"→":"×","A",i===0?"→":"×","B","→","C"],
          k=>k%2?"edge":k===0 || frame[1].includes("ABC"[k/2-1])?"live":"");
        row("Цикл",["D","⇄","E"],k=>k===1?"edge":"");
        break;
      case "129":
        row("Тип",i===2?["*Problem"]:["—"],()=>i===2?"hot":"");
        row("Адрес",[i===2?"nil":"—"],()=>i===2?"live":"");
        break;
      case "128":
        for(const k of [1,2]){
          const track=E("div","","traceBar"),bar=E("div");
          bar.style.width=parseInt(frame[k],10)/10+"%";
          track.append(bar);
          target.append(E("span",k===1?"Время запроса · шкала 1 с":"Время CPU · шкала 1 с"),track);
        }
        break;
    }
  }
});
