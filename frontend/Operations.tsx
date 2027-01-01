import {useState,type ReactElement} from "react"

type RangeProps={name:string;value:number;set:(n:number)=>void;min?:number;max:number;step?:number;unit?:string}
export function Range({name,value,set,min=0,max,step=1,unit=""}:RangeProps){
  return <label><b>{name} · {value}{unit}</b>
    <input type="range" min={min} max={max} step={step} value={value}
      aria-label={name} aria-valuetext={value+unit} onInput={e=>set(e.currentTarget.valueAsNumber)}/>
  </label>
}
const fmt=(n:number)=>n.toLocaleString("ru-RU",{maximumFractionDigits:2})

function Retry(){
  const [pause,set]=useState(100)
  const left=Math.max(0,150-pause)
  return <section className={"hostDemo loadDemo"+(left<80?" tight":"")}>
    <b>Повторный запрос в пределах дедлайна</b>
    <p>Клиент ждёт 500 мс. Первая попытка заняла 300 мс. Оставим 50 мс на отправку ответа. Повтору нужно ещё 80 мс. Сравни паузы 70 и 80 мс.</p>
    <Range name="Пауза перед повтором" unit=" мс" value={pause} set={set} max={250} step={10}/>
    <progress max={150} value={left} aria-label="Оставшееся время в мс"/>
    <output aria-live="polite">На повтор осталось {left} мс. {left>=80?
      "Попытка помещается. Запас сверх 80 мс составит "+(left-80)+" мс.":
      "Попытка не помещается. Даже если начать её после паузы, времени на полный ответ уже не хватит."}</output>
    <small>Повтор допустим, только если он безопасен для операции. При таймауте сервер мог уже принять первый запрос.</small>
  </section>
}

function Capacity(){
  const [ms,set]=useState(150)
  const demand=100*ms/1000
  return <section className={"hostDemo loadDemo"+(demand>=20?" tight":"")}>
    <b>Когда начнёт расти очередь</b>
    <p>Каждую секунду поступает 100 запросов. Одновременно работают 20 обработчиков. Каждый занят до конца своего запроса. Время в очереди в расчёт не входит.</p>
    <Range name="Среднее время обработки" unit=" мс" min={50} max={1000} step={50} value={ms} set={set}/>
    <progress max={20} value={Math.min(20,demand)} aria-label="Спрос в пределах доступных мест"/>
    <output aria-live="polite">100 × {fmt(ms/1000)} с → {demand} мест при полной нагрузке. Пропускная способность при непрерывной работе — примерно {fmt(20000/ms)} запросов в секунду. {demand>20?
      "Если принимать все запросы, очередь будет расти примерно на "+fmt(100-20000/ms)+" запросов в секунду.":
      demand===20?"Запаса нет. Всплеск нагрузки создаст очередь.":"Есть запас, но всплеск может занять все места."}</output>
  </section>
}

function Percentile(){
  const [slow,set]=useState(1)
  const fast=20-slow,p95=fast>=19?80:2000
  return <section className="hostDemo percentileDemo">
    <b>Задержка на 95-м процентиле</b>
    <p>Отсортируем 20 ответов по длительности. В методе ближайшего ранга умножаем 20 на 0,95 и округляем вверх. Получаем позицию 19, считая с единицы. Она выделена рамкой. Сравни один и два медленных ответа.</p>
    <Range name="Число медленных запросов" value={slow} set={set} max={5}/>
    <div className="latencyBars" role="img" aria-label={fast+" ответов по 80 мс, "+slow+" по 2000 мс. На позиции 19 — "+p95+" мс."}>
      {Array.from({length:20},(_,i)=><span key={i} className={(i<fast?"fast":"slow")+(i===18?" rank":"")}/>)}
    </div>
    <output aria-live="polite">p95 = {p95} мс · среднее = {(fast*80+slow*2000)/20} мс · доля медленных = {slow*5} %</output>
    <small>Низкая полоса — 80 мс, высокая — 2000 мс. Здесь известны все измерения. В гистограмме Prometheus точные значения внутри корзины обычно неизвестны, поэтому оценка может отличаться.</small>
  </section>
}

function AlertRule(){
  const [total,setTotal]=useState(10),[bad,setBad]=useState(3),[age,setAge]=useState(2)
  const eligible=total>=5&&bad*5>total
  const reason=total===0?"Доля не определена.":total<5?"В окне меньше пяти запросов.":
    bad*5<=total?"Доля не превышает 20 %.":age<3?"До firing ещё "+(3-age)+" с при сохранении условия.":
    "Оба условия держатся не меньше трёх секунд. Правило перешло в firing."
  return <section className="hostDemo alertRuleDemo">
    <b>Когда сработает CheckoutErrors</b>
    <p>За последние 10 секунд должно быть хотя бы пять запросов и строго больше 20 % ответов 5xx. Правило проверяется раз в секунду. В этой модели все оценки одинаковы. Сравни 2 и 3 ошибки из 10.</p>
    <div>
      <Range name="Запросы за окно" max={30} value={total} set={n=>{setTotal(n);setBad(Math.min(bad,n))}}/>
      <Range name="Из них 5xx" max={total} value={bad} set={setBad}/>
      <Range name="Секунды с первой оценки" max={5} value={age} set={setAge}/>
    </div>
    <ol aria-label="Оценки правила раз в секунду">{[0,1,2,3,4,5].map(i=>{
      const phase=!eligible?"inactive":i<3?"pending":"firing"
      return <li key={i} className={phase} aria-current={age===i?"step":undefined}><span>{i} с</span><strong>{phase}</strong></li>
    })}</ol>
    <output aria-live="polite">Доля 5xx · {total?fmt(100*bad/total)+" %":"нет данных"}. {reason}</output>
    <small>В реальном окне старые запросы постепенно выбывают. Если условие перестанет выполняться, отсчёт pending сбросится. Доставка уведомления занимает дополнительное время.</small>
  </section>
}

function Shutdown(){
  const [ms,set]=useState(50)
  return <section className="hostDemo shutdownDemo">
    <b>Остановка HTTP-сервера</b>
    <p>Сервер снял готовность и вызвал Shutdown. Единственный активный запрос завершится через 120 мс. Процесс после возврата из Shutdown продолжает работать. Пунктир отмечает срок ожидания.</p>
    <Range name="Время на остановку" unit=" мс" max={240} step={10} value={ms} set={set}/>
    <svg viewBox="0 0 360 112" role="img">
      <title>До конца запроса 120 мс. Срок ожидания {ms} мс.</title>
      <g fill="#364563" fontSize="12">
        <text x="12" y="18">Запрос · 120 мс</text><text x="12" y="68">Ожидание · {ms} мс</text>
      </g>
      <rect x="12" y="26" width="168" height="14" rx="4" fill="#6278aa"/>
      <rect x="12" y="76" width={ms*1.4} height="14" rx="4" fill={ms<120?"#b46123":"#7365b0"}/>
      <path d={"M"+(12+ms*1.4)+" 23 v26 m0 24 v28"} stroke="#28395a" strokeWidth="2" strokeDasharray="4 3"/>
    </svg>
    <output aria-live="polite">{ms<120?"Дедлайн наступит на "+(120-ms)+" мс раньше завершения запроса. Shutdown вернёт ошибку контекста. Само истечение срока не прервёт обработчик.":
      ms===120?"Запаса нет. Результат зависит от того, когда сервер заметит завершение запроса.":
      "После ответа остаётся "+(ms-120)+" мс. Если сервер успеет заметить освобождение соединения, Shutdown вернёт nil."}</output>
  </section>
}

type Row=[string,string|number]
function Snapshot({caption,rows}:{caption:string;rows:Row[]}){
  return <div className="dataScroll wideData"><table>
    <caption>{caption}</caption>
    <thead><tr><th scope="col">Что проверяем</th><th scope="col">Состояние</th></tr></thead>
    <tbody>{rows.map(([name,value])=><tr key={name}><th scope="row">{name}</th><td>{value}</td></tr>)}</tbody>
  </table></div>
}

function Broker({kafka}:{kafka:boolean}){
  const [action,pick]=useState(kafka?"failed":"paid"),[mode,choose]=useState(kafka?"new":"yes")
  const rows:Row[]=[]
  const row=(name:string,value:string|number)=>rows.push([name,value])
  let note:string
    if(kafka){
      const saved=action!=="failed",committed=action==="committed";
      const repeat=mode==="new"&&!committed;
      row("Результат pay",saved?"Сохранён":"Не сохранён");
      row("Позиция после чтения",8);
      row("Позиция группы",committed?8:7);
      row("Следующая запись",repeat?"7 · pay":"8 · ship");
      note=repeat?(saved?"Эффект уже сохранён. Повтор pay не должен применить его второй раз.":"После перезапуска можно заново обработать pay."):
        committed?"Новая позиция группы совпадает с позицией клиента.":
        saved?"Клиент продвинулся. При перезапуске до фиксации pay придёт снова.":"Клиент уже перешёл к ship. Фиксация более поздней позиции без восстановления pay приведёт к пропуску работы.";
    }else{
      const routed=action==="paid",returned=!routed&&mode==="yes";
      row("Publisher confirm","Ack");
      row("Возврат basic.return",returned?"Да":"Нет");
      row("Очередь invoices",routed?"1 сообщение":"Пуста");
      note=routed?"Ключ совпал. Работа доступна в очереди. Подтверждение обработки от работника ещё не получено.":
        returned?"Маршрута нет. Издатель получает возврат до положительного подтверждения публикации.":
        "Маршрута нет, возврат отключён. Издатель видит Ack, хотя задание не попало в очередь.";
    }
  return <section className="hostDemo brokerDemo">
    <b>{kafka?"Откуда продолжится чтение Kafka":"Что видит издатель RabbitMQ"}</b>
    <p>{kafka?"В разделе две записи с позициями 7 (pay) и 8 (ship). Группа сохранила позицию 7. Клиент уже прочитал pay. Сравни, что прочитает тот же клиент и что получит новый участник группы после повторного назначения раздела.":
      "Очередь invoices привязана по ключу paid. Других маршрутов нет. Подтверждения публикации включены. Потребителей пока нет. Сравни отправку по ключу void с включённым и выключенным mandatory."}</p>
    <div className="brokerInputs">
      <label>{kafka?"Что успел обработчик":"Ключ публикации"}
        <select name="brokerAction" value={action} onChange={e=>pick(e.target.value)}>
          {kafka?<><option value="failed">Ошибка сохранения</option><option value="saved">Сохранить без commit</option>
          <option value="committed">Сохранить и зафиксировать позицию</option></>:
          <><option>paid</option><option>void</option></>}
        </select>
      </label>
      <label>{kafka?"Кто читает дальше":"Обязательная маршрутизация"}
        <select name="brokerMode" value={mode} onChange={e=>choose(e.target.value)}>
          {kafka?<><option value="new">Новый клиент той же группы</option><option value="same">Тот же клиент</option></>:
          <><option value="yes">mandatory = true</option><option value="no">mandatory = false</option></>}
        </select>
      </label>
    </div>
    <Snapshot caption={kafka?"Один раздел · автофиксация отключена":"Один обменник direct · привязка paid"} rows={rows}/>
    <output aria-live="polite">{note}</output>
  </section>
}

function Outbox(){
  const [i,seek]=useState(2),[ok,set]=useState(true)
    const [a,b,note]=[
      ["Читает pending с блокировкой","Ещё не начал","Обработчик A заблокировал только строку 42."],
      ["Обновил до confirmed","Ждёт строку 42","Обычный SELECT на третьем соединении по-прежнему видит старую зафиксированную версию."],
      ok?["Записал ship","Ждёт строку 42","Обе записи пока видны только A."]:["Ошибка вставки ship","Ожидает результат A","У A произошла ошибка. Изменения не фиксируются. B может продолжить после снятия блокировки."],
      ok?["COMMIT","Прочитал confirmed","B получил уже обновлённую строку. Повтор paid не требует команды."]:["ROLLBACK","Прочитал pending","B первым сможет зафиксировать оплату. В этой модели сбой вставки был только у A."],
      [ok?"COMMIT":"ROLLBACK",ok?"COMMIT без изменений":"COMMIT с записью ship","Итог одинаковый. Команду записал обработчик "+(ok?"A":"B")+". Доставка на склад ещё не подтверждена."]
    ][i];
    const visible=i===4 || (i===3 && ok);
  return <section className="hostDemo outboxDemo">
    <b>Два обработчика одного платежа</b>
    <p>Оба получили paid для заказа 42. A заблокировал строку первым. Выбери исход его транзакции. Последние две строки показывают, что увидит независимый читатель при новом запросе в режиме Read Committed.</p>
    <select aria-label="Исход первой транзакции" value={ok?"commit":"rollback"} onChange={e=>set(e.target.value==="commit")}>
      <option value="commit">A фиксирует изменения</option>
      <option value="rollback">A откатывает изменения</option>
    </select>
    <Range name="Шаг транзакций" min={1} max={5} value={i+1} set={n=>seek(n-1)} unit=" из 5"/>
    <Snapshot caption="Заказ 42 · два события paid" rows={[
      ["A",a],["B",b],["deliveries",visible?"confirmed":"pending"],["dispatch_outbox",visible?"(42, ship)":"пусто"]
    ]}/>
    <output aria-live="polite">{note}</output>
  </section>
}

  const states={pending:"Ждём ответ банка",unknown:"Проверяем платёж",confirmed:"Заказ оплачен",
    releasing:"Ждём освобождения резерва",cancelled:"Резерв снят",review:"Нужна ручная сверка"};
  const events={timeout:"Время вышло",paid:"Оплата прошла",declined:"Банк отказал",released:"Резерв снят"};
  const commands={check:"запросить статус",ship:"отправить товар",release:"снять резерв"};
  type State=keyof typeof states
  type Signal=keyof typeof events
  type Command=keyof typeof commands
  const rules:Partial<Record<State,Partial<Record<Signal,[State,Command?]>>>>={
    pending:{timeout:["unknown","check"],paid:["confirmed","ship"],declined:["releasing","release"]},
    unknown:{paid:["confirmed","ship"],declined:["releasing","release"]},
    releasing:{released:["cancelled"],paid:["review"]},
    cancelled:{paid:["review"]}
  };

function Saga(){
  const [model,set]=useState<{state:State;history:string[];ships:number}>({state:"pending",history:[],ships:0})
  function apply(event:Signal){
    set(({state,history,ships})=>{
      const [next,command]:[State,Command?]=rules[state]?.[event]??[state]
      const action=command?command+" · "+commands[command]:next===state?"без изменений":"без новой команды"
      return {state:next,history:[...history,events[event]+" → "+next+" · "+action].slice(-6),
        ships:ships+Number(command==="ship")}
    })
  }
  return <section className="hostDemo metricDemo sagaDemo">
    <b>Один заказ, разные исходы</b>
    <p>Банк не ответил вовремя. Выбери «Время вышло», затем дважды подтверди оплату. Сколько команд отгрузки сформирует координатор?</p>
    <output aria-live="polite">{states[model.state]} · {model.state} · Команд отгрузки за весь опыт — {model.ships}</output>
    <div>{(Object.keys(events) as Signal[]).map(event=>
      <button key={event} data-event={event} onClick={()=>apply(event)}>{events[event]}</button>)}
      <button data-event="reset" onClick={()=>set({state:"pending",history:[],ships:0})}>Сначала</button>
    </div>
    <ol>{model.history.map((entry,i)=><li key={i}>{entry}</li>)}</ol>
    <small>Показаны последние шесть событий. Попробуй отказ, снятие резерва и запоздалую оплату. После снятия резерва товар уже может быть недоступен. Поэтому здесь нужна ручная сверка.</small>
  </section>
}

const experiments:Record<string,()=>ReactElement>={
  "58:2":Percentile,"64:5":()=> <Broker kafka/>,"65:3":()=> <Broker kafka={false}/>,
  "85:1":Retry,"86:1":Capacity,"87:4":Shutdown,"96:3":Saga,"97:3":Outbox,"145:3":AlertRule
}
export function operation(id:string,position:number){
  const Demo=experiments[id+":"+position]
  return Demo?<Demo key={id}/>:null
}
