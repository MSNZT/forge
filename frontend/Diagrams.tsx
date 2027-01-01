import {Fragment,createElement,type ReactNode,type SVGProps} from "react"

export type Layer=ReactNode[]
export type Scene={height:number;draw:(layer:Layer)=>void}
type Point=number
type Shape="rect"|"circle"|"path"|"g"

// Lesson functions append shapes in paint order. Only React touches the SVG.
function node(layer:Layer,tag:Shape,props:SVGProps<SVGElement>){
  const children:Layer=[]
  layer.push(createElement(tag,{...props,key:layer.length},tag==="g"?children:undefined))
  return children
}
function label(layer:Layer,x:Point,y:Point,text:string|number,className=""){
  layer.push(<text key={layer.length} x={x} y={y} className={className}>{text}</text>)
}
function line(layer:Layer,x1:Point,y1:Point,x2:Point,y2:Point,className=""){
  layer.push(<line key={layer.length} {...{x1,y1,x2,y2,className}}/>)
}
function picture(scene:Scene,description:string){
  const layer:Layer=[]
  scene.draw(layer)
  return <svg viewBox={`0 0 360 ${scene.height}`} role="img" aria-label={description}>
    <title>{description}</title>{layer}
  </svg>
}
export const diagrams={node,label,line,picture}

function Scheduler({frame:[running,ready,waiting]}:{frame:string[]}){
  const title=`Один поток M1 с P1 выполняет ${running}. Готовы ${ready}. Ожидают сеть ${waiting}.`
  function cell(x:number,y:number,width:number,name:string,value:string,style:string){
    return <g transform={`translate(${x} ${y})`}>
      <text x={width/2} y={-9} className="minor">{name}</text>
      <g className={style}><rect width={width} height={36} rx={8}/>
        <text x={width/2} y={23} className="value">{value}</text></g>
    </g>
  }
  return <svg viewBox="0 0 360 158" role="img" aria-label={title}>
    <title>{title}</title>
    <line x1="58" y1="47" x2="302" y2="47" className="lit"/>
    {cell(6,29,100,"Поток ОС","M1","idle")}
    {cell(130,29,100,"Ресурс Go","P1","known")}
    {cell(254,29,100,"Исполнение",running,"current")}
    {cell(6,110,168,"Готовы",ready,ready==="—"?"idle":"known")}
    {cell(186,110,168,"Ждут сеть",waiting,"idle")}
  </svg>
}

function Memory({step,frame}:{step:number;frame:string[]}){
  const labels=["Кеш","A","B","C","D","E"]
  const points=[[36,42],[123,42],[218,42],[315,42],[123,115],[218,115]]
  const alive=(k:number)=>k===0||frame[1].includes(labels[k])
  const title=frame.join(". ")
  function arrow(x:number,y:number,end:number,on=false){
    const tail=end-Math.sign(end-x)*7
    return <path d={`M${x} ${y} H${end} M${tail} ${y-4} L${end} ${y} L${tail} ${y+4}`}
      stroke={on?"#accfff":"#a8b2c7"} strokeWidth={2} fill="none"/>
  }
  return <svg viewBox="0 0 360 157" role="img" aria-label={title}>
    <title>{title}</title>
    {step<3&&<>
      {[0,1,2].map(j=>{
        const start=points[j][0]+27,end=points[j+1][0]-27
        const cut=j===0&&step>=2||j===1&&step>=1
        return <Fragment key={j}>{cut?<text x={(start+end)/2} y={47} className="cut">×</text>:arrow(start,42,end,alive(j+1))}</Fragment>
      })}
      {arrow(149,109,192)}{arrow(192,121,149)}<text x="269" y="119" className="minor">цикл</text>
    </>}
    {points.map(([x,y],k)=>{
      const removed=step===3&&k>0
      return <g key={k} className={removed?"released":alive(k)?"known":"idle"}>
        <rect x={x-25} y={y-18} width={50} height={36} rx={10}/>
        <text x={x} y={y+5} className="value">{removed?"·":labels[k]}</text>
      </g>
    })}
    <text x={180} y={80} className="minor">{step===3?"Память можно использовать снова":"Объект жив, пока достижим от корня"}</text>
  </svg>
}

export function GoFrame({id,i,frame}:{id:string;i:number;frame:string[]}){
    const rows:Layer=[]
    function row(name:string,values:string[],style:(k:number)=>string){
      rows.push(<div key={name} className="traceStrip"><span>{name}</span>
        {values.map((v,k)=><b key={k} className={style(k)}>{v}</b>)}</div>)
    }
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
        return <Scheduler frame={frame}/>
      case "126":
        row("Доступ",["Запись",["—","→","ждёт","← Ack","—"][i],"Чтение"],
            k=>k===1?"edge":k===(i===1||i===2?2:0)?"live":"");
        row("Данные",frame[1].split(""),()=>i===4?"hot":"live");
        break;
      case "127":
        return <Memory frame={frame} step={i}/>
      case "129": {
        const typed=frame[1]!=="Нет";
        row("Тип",[frame[1]],()=>typed?"hot":"");
        row("Знач.",[typed?"nil":"—"],()=>typed?"live":"");
        row("err==nil",[frame[2]],()=>typed?"gap":"live");
        break;
      }
      case "128":
        const elapsed=parseInt(frame[1],10), cpu=parseInt(frame[2],10);
        const times:[string,number][]=[["Время запроса",elapsed],["Время CPU",cpu],["Ожидание",elapsed-cpu]]
        return <>{times.map(([name,ms])=><Fragment key={name}>
          <span>{name} · {ms} мс из 1000</span>
          <div className="traceBar"><div style={{width:ms/10+"%"}}/></div>
        </Fragment>)}</>
    }
    return <>{rows}</>
}
