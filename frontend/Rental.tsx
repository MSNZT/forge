import {useState} from "react"

const fields=["Рама (bike)","Работа (skill)","Мастер (mechanic)"]

export function Rental({id}:{id:string}){
  const [flags,setFlags]=useState([false,false,true])
  const [value,setValue]=useState(id==="107"?3:150)
  const [enabled,toggle]=useState(id==="109")
  function paint(title:string,label:string,head:string[],rows:(number|string)[][],summary:string,mark:(i:number,j:number)=>boolean=()=>false){
    const quantity=id==="107"
    return <section className="rentalDemo" data-lab={id}>
      <small>ПРОКАТ / ЭКСПЕРИМЕНТ</small><h3>{title}</h3>
      <div className="demoControls">
        {id==="110"?fields.map((name,i)=><label key={name}>
          <input type="checkbox" checked={flags[i]} onChange={()=>setFlags(prev=>prev.map((v,j)=>j===i?!v:v))}/>{name}
        </label>):quantity||id==="111"?<label className="demoScale">{label}<b>{value}</b>
          <input type="range" min={quantity?0:60} max={quantity?5:240} step={quantity?1:10} value={value}
            onInput={e=>setValue(e.currentTarget.valueAsNumber)}/>
        </label>:<label><input type="checkbox" checked={enabled} onChange={e=>toggle(e.currentTarget.checked)}/>{label}</label>}
      </div>
      <div className="demoGrid"><table>
        <thead><tr>{head.map(name=><th scope="col" key={name}>{name}</th>)}</tr></thead>
        <tbody>{rows.map((row,i)=><tr key={i}>{row.map((v,j)=>
          <td key={j} className={mark(i,j)?"changed":undefined}>{v}</td>)}</tr>)}</tbody>
      </table></div>
      <output aria-live="polite">{summary}</output>
    </section>
  }
  if(id==="106"){
    const other=enabled
    return paint("Один договор — один клиент","Записать вторую раму на клиента 9",
      ["Договор","Клиент","Рама"],[[31,7,8],[31,other?9:7,3],[32,9,6]],
      other?"У договора 31 два разных клиента. Это опровергает зависимость rental → client.":"У договора 31 две позиции, но обе принадлежат клиенту 7. Нарушений в этой выборке нет.",
      (i,j)=>other && i<2 && j===1);
  }
  if(id==="107"){
    const n=value
    const rows=[8,3,5,12,16].slice(0,n).map(b=>[51,b]);
    rows.push([53,8]);
    return paint("Сколько строк появится в позициях?","Велосипедов в заявке 51",
      ["Заявка","Велосипед"],rows,"Заявки 51, 52 и 53 остаются в базе. Позиций всего "+rows.length+". "+(n?"У пустой заявки 52 нет строки в позициях.":"Теперь без позиций две заявки — 51 и 52."),(i,j)=>i<n&&j===1);
  }
  if(id==="108"){
    const joined=enabled
    return paint("Исправь название рамы 8","Использовать единый справочник",
      ["Заявка","Рама","Модель","Цена"],[[51,8,joined?"Urban":"City",120],[51,3,"Road",200],[53,8,"Urban",150]],
      joined?"Одно изменение в frames видно в обеих выдачах. Цены сохранились у позиций.":"Исправили только последнюю выдачу. У рамы 8 теперь два разных текущих названия.",
      (i,j)=>i!==1&&j===2);
  }
  if(id==="109"){
    const move=enabled
    const address=move?"Набережная":"Лесная";
    return paint("Пункт 4 переехал","Изменить адрес в справочнике",
      ["Договор","Пункт","Куда вернуть"],[[61,4,address],[62,4,address],[63,5,"Парк"]],
      move?"Одна правка в hubs изменила результат JOIN для двух договоров. Пункт 5 остался на месте.":"До переезда оба договора указывают на Лесную. Посмотри, какие строки затронет переезд.",
      (i,j)=>move&&i<2&&j===2);
  }
  if(id==="110"){
    const known=flags, implied=known.slice();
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
    return paint("Какие поля можно восстановить?","",
      names,[implied.map((v,i)=>known[i]?"Дано":v?"Выведено":"Неизвестно")],
      [...steps,summary].join(" "),(_,j)=>implied[j]&&!known[j]);
  }
  if(id==="111"){
    const rate=value
    return paint("Измени сегодняшний тариф","Рублей за час",
      ["Источник","Часов","Итого"],[["Каталог",2,rate*2+" ₽"],["Чек",2,"240 ₽"]],
      rate===120?"Сегодня суммы совпадают. Сдвинь ползунок и проверь, какая сумма зависит от текущей ставки.":"При пересчёте по каталогу сумма отличалась бы на "+Math.abs(rate*2-240)+" ₽. В чеке зафиксирована ставка 120 ₽.",
      (i,j)=>i===0&&j===2&&rate!==120);
  }
  return null
}
