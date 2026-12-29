"use strict";

// Models are intentionally deterministic. The adjacent terminal uses real processes.
const serviceModels={
  "03":{
    title:"Сможет ли владелец прочитать /data/log?",
    controls:["У каталога есть x","У файла есть r"],
    labels:["Вход в /data","Чтение log","cat /data/log"],
    run([search,read]){
      return [[search?"Можно":"Закрыт",read?"Разрешено":"Закрыто",search&&read?"Текст":"Отказ"],
        !search?0:!read?1:-1,!search?"Обычный пользователь без x не пройдёт по известному пути. Проверка остановится до открытия файла.":!read?"До файла добрались. Право x у каталога не даёт права читать сам файл.":"Путь известен. Даже без права перечислять имена в каталоге можно прочитать log по имени."];
    }
  },
  "04":{
    title:"Куда попадёт сообщение об ошибке?",
    controls:["Сначала 2>&1","Записать stdout в файл"],
    labels:["После команды","stdout","stderr"],
    run([first,file]){
      const target=file?"out":"Терминал";
      return [[!file?"2>&1":first?"2>&1 >out":">out 2>&1",target,first?"Терминал":target],first&&file?2:-1,
        !file?"Оба потока изначально подключены к терминалу. Добавь перенаправление вывода.":first?"В момент копирования stdout ещё ведёт в терминал. Переключение stdout позже не изменит stderr.":"Сначала открыт out. Теперь копирование дескриптора направляет диагностику в тот же файл."];
    }
  },
  "08":{
    title:"Что вернёт grep WARN log | wc -l?",
    controls:["Файл log отсутствует","Включить pipefail"],
    labels:["Код grep","Вывод wc","Код конвейера"],
    run([missing,strict]){
      const code=missing?2:1;
      return [[code,0,strict?code:0],strict?0:2,(missing?"grep не открыл файл. Диагностика ушла в stderr. ":"В существующем файле нет WARN. Для grep это код 1. ")+(strict?"При pipefail виден последний ненулевой код. Отличай отсутствие совпадений от ошибки чтения.":"wc успешно посчитал ноль строк. По умолчанию его код стал кодом всего конвейера.")];
    }
  },
  12:{
    title:"Найдёт ли docker exec контейнер?",
    controls:["Главный процесс завершился","Запуск с --rm"],
    labels:["Главный процесс","docker ps -a","docker exec"],
    run([done,remove]){
      return [[done?"Завершён":"Работает",done?(remove?"Нет строки":"Exited"):"Up",done?"Недоступен":"Можно"],done?1:-1,
        !done?"Пока главный процесс работает, можно запустить дополнительную команду. Опция --rm сработает после остановки.":remove?"Одноразовый контейнер уже удалён. Повтори запуск без --rm для разбора остановки.":"Контейнер остался. Его можно изучить через inspect и logs, но exec нужен работающий процесс."];
    }
  },
  13:{
    title:"Что запустится вместо cat version?",
    controls:["ENTRYPOINT закрепляет cat","Передать /etc/hostname"],
    labels:["ENTRYPOINT","Аргументы запуска","Команда"],
    run([fixed,override]){
      const args=override?"/etc/hostname":fixed?"version":"cat version";
      return [[fixed?"cat":"—",args,fixed?"cat "+args:args],!fixed&&override?2:-1,
        !fixed&&override?"Вместо всей команды CMD движок попытается выполнить /etc/hostname. Это текстовый файл.":override?"Путь заменил значение CMD. Программа cat осталась в ENTRYPOINT.":fixed?"CMD содержит один аргумент version. Он добавляется к cat.":"Вся команда cat version задана через CMD. Попробуй передать другой путь после имени образа."];
    }
  },
  14:{
    title:"Останется ли заказ при замене контейнера?",
    controls:["Записать в том orders","Подключить orders при чтении"],
    labels:["Запись № 42","После удаления","Новый /data"],
    run([write,read]){
      return [[write?"Том":"Слой",write?"Сохранено":"Удалено",write&&read?"№ 42":"Пусто"],!write?1:!read?2:-1,
        !write?"Заказ был в слое удалённого контейнера. Подключение пустого тома позже не вернёт запись.":read?"Оба контейнера использовали один том. Второй нашёл запись первого.":"Данные целы, но новый процесс смотрит в собственный каталог. Подключи тот же том."];
    }
  },
  15:{
    title:"Какое значение MODE увидит worker?",
    controls:["Изменить slow на fast","Выполнить up -d вместо restart"],
    labels:["compose.yaml","Действие","MODE процесса"],
    run([edit,apply]){
      return [[edit?"fast":"slow",apply?"up -d":"restart",edit&&apply?"fast":"slow"],edit&&!apply?2:-1,
        !edit?"У созданного контейнера уже задано slow. Измени значение в конфигурации.":apply?"Compose увидит новую конфигурацию и пересоздаст контейнер с fast.":"Перезапуск сохраняет старое окружение контейнера. Сравни config и exec worker env."];
    }
  },
  18:{
    title:"Кто дождётся готовности базы?",
    controls:["База ещё загружается","Задать service_healthy"],
    labels:["Процесс БД","Проверка БД","Старт API"],
    run([loading,wait]){
      return [["Запущен",loading?"starting":"healthy",!loading?"Запуск":wait?"Ожидание":"Рано"],loading&&!wait?2:-1,
        !loading?"База принимает соединения. Оба условия запуска выполнены.":wait?"Compose ждёт успешной проверки зависимости. Если база пропадёт позже, приложению всё равно нужны повторные подключения.":"Условие service_started уже выполнено. Первый запрос API к базе может получить отказ."];
    }
  },
  59:{
    title:"Три реплики, обновляем по одной",
    controls:["Есть место для четвёртой","Новая копия прошла readiness"],
    labels:["Старые готовы","Новая","Убрать старую"],
    run([space,ready]){
      return [[3,space?(ready?"Ready":"Не готова"):"Pending",space&&ready?"Можно":"Ждём"],space&&ready?-1:1,
        "maxSurge=1, maxUnavailable=0, minReadySeconds=0. "+(!space?"Новую копию негде запустить. До проверки готовности дело не дойдёт.":ready?"Теперь доступны четыре копии. После удаления одной старой останутся требуемые три.":"Процесс запущен, но доступны только три старых экземпляра. Удалять один пока рано.")];
    }
  },
  72:{
    title:"Попадёт ли запрос через Service в единственный Pod?",
    controls:["Метки совпадают","Pod готов","targetPort совпадает с портом HTTP"],
    labels:["Выбор Pod","Готовый адрес","Запрос"],
    run([match,ready,port]){
      return [[match?"Выбран":"Мимо",match&&ready?"Есть":"Нет",match&&ready&&port?"HTTP 200":"Нет ответа"],
        !match?0:!ready?1:!port?2:-1,!match?"Начни с selector и меток Pod. Изменение порта пока не даст эффекта.":!ready?"Pod выбран, но обычный Service не направляет на него трафик до готовности.":!port?"Адрес готов, но на целевом порту никто не слушает. Проверь targetPort.":"Маршрут работает. В этом примере сервер слушает адрес Pod и отвечает 200, сетевых ограничений нет."];
    }
  },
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
