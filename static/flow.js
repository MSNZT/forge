"use strict";

// Models are intentionally deterministic. The adjacent terminal uses real processes.
const serviceModels={
  115:{
    title:"К какому файлу ведёт дескриптор?",
    controls:["Переименовать журнал","Переоткрыть файл"],
    labels:["Процесс","Дескриптор","Файл"],
    run([rotated,opened]){
      const old=rotated&&!opened;
      return [["writer.py",opened?"Новый":"Исходный",old?"api.log.1":"api.log"],old?2:-1,
        old?"Имя изменилось. Следующая строка уйдёт в архив, пока процесс не откроет новый файл.":rotated?"Программа открыла новый api.log. Архив перестал расти.":"До ротации имя api.log по-прежнему ведёт к исходному файлу."];
    }
  },
  116:{
    title:"Можно ли заменить вчерашний отчёт?",
    controls:["Сбой выгрузки","Включить pipefail"],
    labels:["Источник","Сортировка","Код Bash"],
    run([failure,strict]){
      const code=failure&&strict?17:0;
      return [[failure?17:0,0,code],failure?0:-1,code?"Код 17. Оставляем старый отчёт.":failure?"Код 0 скрывает сбой. Неполные данные могут заменить вчерашний отчёт.":"Обе команды завершились успешно. Можно переходить к проверке содержимого."];
    }
  },
  117:{
    title:"В какой момент прервалась загрузка?",
    controls:["Закрыть порт","Оборвать тело","Вернуть 503"],
    labels:["TCP","HTTP","Код curl"],
    run([refused,cut,busy]){
      if(refused)return [["Отказ","Нет ответа",7],0,"До запроса дело не дошло. HTTP-статус неизвестен."];
      return [["Связь есть",busy?503:200,cut?18:0],cut?2:busy?1:-1,
        cut?"Заголовки получены. Тело короче обещанного. Передача завершилась ошибкой.":busy?"Передача завершена полностью, но сервер временно недоступен. Обычный curl вернул ноль.":"Получен полный ответ 200. Дальше проверяй сами данные."];
    }
  },
  118:{
    title:"Как ответит прокси?",
    controls:["Основной вернул 503","Повторять при 503","Резерв недоступен"],
    labels:["Основной","Резерв","Клиент"],
    run([down,retry,backupDown]){
      const fallback=down&&retry, fail=down&&(!retry||backupDown);
      return [[down?503:200,fallback?(backupDown?503:200):"Пропуск",fail?503:200],fail?2:down?0:-1,
        !down?"Первая попытка успешна. Резерв свободен.":!retry?"Прокси передал первый ответ клиенту. Правило повторной попытки выключено.":backupDown?"Обе копии вернули 503. Лимит исчерпан.":"Вторая копия ответила 200. В журнале останутся оба статуса."];
    }
  },
  119:{
    title:"Куда ведёт имя catalog?",
    controls:["Дать имя blue","Дать имя green"],
    labels:["Клиент","Имя в edge","Ответ"],
    run([blue,green]){
      return [["shop",blue&&green?"Оба":blue?"blue":green?"green":"Нет адреса",blue&&green?"v1 или v2":blue?"v1":green?"v2":"Нет связи"],blue===green?1:-1,
        blue&&green?"Одно имя у двух контейнеров. Порядок адресов не гарантирует выбор новой версии.":blue?"Запрос к catalog попадает в blue.":green?"Имя указывает на новую версию. Адрес в настройках shop прежний.":"Оба процесса работают, но у клиента нет адреса catalog в сети edge."];
    }
  },
  120:{
    title:"Что осталось в резервной копии?",
    controls:["Скопировать только *","Изменить источник"],
    labels:["Исходный заказ","Архив","Восстановлено"],
    run([glob,changed]){
      return [[changed?99:42,glob?"Без .schema":"Со схемой",42],glob?1:-1,glob?"Заказ найден, но приложение не знает формат данных. Проверка только номера пропустит ошибку.":changed?"В копии остался вчерашний заказ 42. Источник уже содержит 99.":"Обе версии пока совпадают. Измени исходные данные после копирования."];
    }
  }
};
customElements.define("forge-flow",class extends HTMLElement {
  connectedCallback(){
    if(this.children.length)return;
    const model=serviceModels[this.dataset.lab];
    const controls=E("div","","demoControls"), grid=E("ol"), result=E("output");
    result.setAttribute("aria-live","polite");
    const inputs=model.controls.map((label,i)=>{
      const holder=E("label"), input=E("input");
      input.type="checkbox";
      input.checked=i===(this.dataset.lab==="117"?1:0);
      holder.append(input,document.createTextNode(label));controls.append(holder);
      input.onchange=paint;
      return input;
    });
    this.append(E("small","ИНТЕРАКТИВНАЯ МОДЕЛЬ"),E("h3",model.title),controls,grid,result);
    function paint(){
      const [values,failure,why]=model.run(inputs.map(i=>i.checked));
      grid.replaceChildren();
      values.forEach((value,i)=>{
        const node=E("li","",i===failure?"alert":"");
        node.append(E("span",model.labels[i]),E("strong",String(value)));
        grid.append(node);
      });
      result.textContent=why;
    }
    paint();
  }
});
function lessonExperiment(m){
  if(m.capstone)return checkoutExperiment(m.id);
  if(m.pgLab)return postgresExperiment(m.id);
  if(m.trace){
    const player=E("forge-trace");
    player.dataset.lab=m.id;
    player.model=m.trace;
    return player;
  }
  if(serviceModels[m.id]){
    const flow=E("forge-flow","","rentalDemo");
    flow.dataset.lab=m.id;
    return flow;
  }
  return m.section==="Git"?gitDemo(m.id):rentalDemo(m.id);
}
