"use strict";

function drawTrace(id,target,i,frame){
    const row=(name,values,style)=>{
      const strip=E("div","","traceStrip");
      strip.append(E("span",name));
      values.forEach((v,k)=>strip.append(E("b",v,style(k))));
      target.append(strip);
    };
    target.replaceChildren();
    switch(id){
      case "121":
        for(const offset of [0,8]){
          const bytes=Array.from({length:8},(_,k)=>offset+k);
          row(offset?"8–15":"0–7",bytes.map(n=>n>=+frame[0]?"·":n===0?"OK":n<8?"–":"ID"),
            k=>offset+k>=+frame[0]?"":offset?"live":k?"gap":"hot");
        }
        break;
      case "122": {
        const n=parseInt(frame[0],10)||0, bytes=frame[1].split(" ");
        row("Буфер",bytes,k=>k<n?"live":bytes[k]==="·"?"":"gap");
        row("Итог",frame[2]==="Пусто"?["—"]:[...frame[2]],k=>k>=frame[2].length-n?"live":"");
        break;
      }
      case "123":
        row("Вызовы",i===1?["demo","→","next"]:["demo"],k=>k===1?"edge":"live");
        if(i>0)row("Доступ",[i===1?"v":"a","→",i===3?"42":"8"],k=>k===1?"edge":"hot");
        break;
      case "124":
        row("Массив",frame[0].split(" "),k=>i===1 && k===2?"hot":i<3 && k<2?"live":"");
        row(i===3?"Копия":"Окно",frame[2].split(" "),k=>i===3 || k===2?"hot":"live");
        break;
      case "125":
        forgeDiagrams.scheduler(target,frame);
        break;
      case "126":
        row("Доступ",["Запись",["—","→","ждёт","← Ack","—"][i],"Чтение"],
            k=>k===1?"edge":k===(i===1||i===2?2:0)?"live":"");
        row("Данные",frame[1].split(""),()=>i===4?"hot":"live");
        break;
      case "127":
        forgeDiagrams.memory(target,i,frame);
        break;
      case "129": {
        const typed=frame[1]!=="Нет";
        row("Тип",[frame[1]],()=>typed?"hot":"");
        row("Знач.",[typed?"nil":"—"],()=>typed?"live":"");
        row("err==nil",[frame[2]],()=>typed?"gap":"live");
        break;
      }
      case "128":
        const elapsed=parseInt(frame[1],10), cpu=parseInt(frame[2],10);
        for(const [name,ms] of [["Время запроса",elapsed],["Время CPU",cpu],["Ожидание",elapsed-cpu]]){
          const track=E("div","","traceBar"),bar=E("div");
          bar.style.width=ms/10+"%";
          track.append(bar);
          target.append(E("span",name+" · "+ms+" мс из 1000"),track);
        }
        break;
    }
}
