"use strict";

// Models are intentionally deterministic. The adjacent terminal uses real processes.
const serviceModels={
  "01":{
    title:"Что останется в журнале после второй команды?",
    controls:["Вторая команда использует >>","Повторить вторую команду"],
    labels:["Первая запись","Вторая запись","Строк в файле"],
    run([append,again]){
      const rows=append?["start","ready"]:["ready"];
      if(again&&append)rows.push("ready");
      return [["echo start > log",append?"echo ready >> log":"echo ready > log",rows.length],-1,
        "Сначала записали строку start, затем ready. Содержимое по строкам — "+rows.join(", ")+". "+
        (append?"Каждая новая запись дополняет файл.":"При каждом открытии через > прежнее содержимое теряется.")];
    }
  },
  "02":{
    title:"Где окажется копия src/main?",
    controls:["Каталог dst уже существует","Копировать src/. вместо src"],
    labels:["Команда","До запуска","После запуска"],
    run([exists,contents]){
      const nested=exists&&!contents;
      return [[contents?"cp -a src/. dst":"cp -a src dst",exists?"есть dst":"нет dst",nested?"dst/src/main":"dst/main"],-1,
        nested?"В существующий каталог скопирован весь каталог src.":contents?"Точка выбирает содержимое src вместе со скрытыми именами.":"Создана копия каталога src с новым именем dst."];
    }
  },
  "05":{
    title:"Какие узлы пропустит select в jq?",
    controls:["Добавить узел c со строкой «false»","Сравнить с логическим true"],
    labels:["Значения up","Условие","Выбранные id"],
    run([dirty,strict]){
      const wrong=dirty&&!strict;
      return [[dirty?'true, false, "false"':"true, false",strict?".up == true":".up",wrong?"a, c":"a"],wrong?2:-1,
        wrong?"Строка не равна логическому false. Фильтр select(.up) пропустил и узел c.":dirty?"Сравнение типов исключило строковое значение у c.":"У a и b значения логические. Только у a значение true."];
    }
  },
  "06":{
    title:"Куда распакуется файл базы?",
    controls:["Включить каталог data в архив","Распаковать в restore"],
    labels:["В архиве","Папка распаковки","Итоговый путь"],
    run([root,restore]){
      const file=root?"data/db":"db",dir=restore?"restore":"tmp";
      return [[file,dir,dir+"/"+file],-1,"Оба каталога назначения пусты. Архиватор сохраняет вложенность пути из архива внутри выбранной папки."];
    }
  },
  "07":{
    title:"PID какой задачи попадёт в файл?",
    controls:["Запустить второй sleep","Сохранить PID сразу после первого запуска"],
    labels:["Первый PID","Последний $!","В файле"],
    run([second,save]){
      const last=second?414:410,wrong=second&&!save;
      return [[410,last,save?410:last],wrong?2:-1,wrong?"Новый фоновый запуск заменил $!. В файл попал PID второго sleep.":"PID первого sleep сохранён. Номера процессов в этой модели условны."];
    }
  },
  17:{
    title:"Какой статус получит вызывающий сценарий?",
    controls:["Команда работает три секунды","Быстрая команда возвращает 1"],
    labels:["Срок","Событие","Код timeout"],
    run([slow,fail]){
      return [["1 секунда",slow?"Срок истёк":"Завершение",slow?124:fail?1:0],slow?1:fail?2:-1,
        slow?"В модели процесс завершился по TERM. Код 124 сообщает об истечении времени. Второй переключатель влияет только на быструю команду.":"Команда успела завершиться сама. timeout передал её собственный код."];
    }
  },

  98:{
    title:"Два обработчика прочитали счётчик 10",
    controls:["Оба прочитали до первой записи","Использовать INCRBY вместо чтения и SET"],
    labels:["Первая запись","Вторая запись","Сохранено"],
    run([overlap,atomic]){
      const lost=overlap&&!atomic;
      return [[11,lost?11:12,lost?11:12],lost?2:-1,
        atomic?"INCRBY читает и меняет значение за одну команду. Второе увеличение прибавляет единицу к 11. Предварительные чтения на результат не влияют.":lost?"Обе копии вычислили 10 + 1. Вторая записала 11 поверх 11. Обе команды SET прошли успешно, но одно посещение потерялось.":"Второй обработчик прочитал 11 уже после первой записи. В этот раз результат совпал с ожидаемым. Включи одновременное чтение."];
    }
  },
  101:{
    title:"На устройстве осталась цена 1000 и метка r8. Что покажет экран?",
    controls:["В PostgreSQL цена выросла до 1100, версия r9","Удалить старую копию из Redis","Послать If-None-Match с r8"],
    labels:["Источник","HTTP","Цена на экране"],
    run([updated,evicted,conditional]){
      const fresh=updated&&evicted;
      const reuse=conditional&&!fresh;
      return [[evicted?"PostgreSQL":"Redis",reuse?304:200,fresh?1100:1000],updated&&!evicted?2:-1,
        (reuse?"Клиент оставляет прежнее тело. ":"Клиент получил тело ответа. ")+
        (updated&&!evicted?"Приложение прочитало из Redis старую версию. Даже запрос без условия сейчас вернёт старую цену.":fresh?"После промаха в Redis приложение прочитало новую версию из базы. Метка r8 к ней уже не подходит.":"Цена не менялась. С условным запросом можно обойтись без повторной передачи тела.")];
    }
  },
  10:{
    title:"Что попадёт в jq после curl?",
    controls:["Добавить заголовки через -i","Сервер вернул 404 и HTML","Применить --fail"],
    labels:["HTTP","Вход jq","Код curl"],
    run([headers,missing,fail]){
      const reject=missing&&fail;
      return [[missing?404:200,headers?"HTTP/…":reject?"Пусто":missing?"HTML":"JSON",reject?22:0],
        headers||missing?1:-1,headers?"Сначала идёт строка статуса HTTP. jq ожидает JSON с первого значения. Отдели заголовки от тела опцией -D.":reject?"Опция --fail не передала тело ошибки в канал. Если последний процесс завершится успешно, без pipefail можно пропустить ошибку curl.":missing?"Сервер вернул страницу ошибки. Для curl обмен окончен успешно, но jq получит HTML.":"В поток идёт только тело ответа. Теперь можно прочитать нужное поле и проверить значение."];
    }
  },
  38:{
    title:"Что клиент увидит при ошибке в обработчике?",
    controls:["Сначала записать часть тела","Заранее задать X-Version: v2"],
    labels:["Первый вызов","X-Version","Код у клиента"],
    run([started,header]){
      return [[started?"Write":"WriteHeader",header?"v2":"Нет",started?"200":"503"],started?2:-1,
        (started?"Первый Write уже зафиксировал 200. Поздний WriteHeader(503) не изменит ответ. ":"Ошибка обнаружена до записи тела. Можно отправить статус 503. ")+
        (header?"Версия v2 войдёт в первый набор заголовков.":"Если добавить X-Version после записи статуса, клиент не увидит этот заголовок.")];
    }
  },
  73:{
    title:"Отличит ли тест вес ≤ 10 от веса < 10?",
    controls:["Проверить 9 кг","Проверить 10 кг","Проверить 11 кг"],
    labels:["Верный код","Подмена","Итог"],
    run([low,equal,high]){
      const outcomes=ok=>[low&&"да",equal&&ok,high&&"нет"].filter(Boolean).join(" · ")||"—";
      return [[outcomes("да"),outcomes("нет"),equal?"Обнаружена":"Пропущена"],equal?-1:2,
        !low&&!equal&&!high?"Пока нет ни одного случая. Добавь входы, на которых хочешь проверить программу.":equal?"На границе исправная функция принимает посылку, а подмена отклоняет. Проверка ожидаемого ответа выявит ошибку.":"На выбранных значениях обе функции отвечают одинаково. Зелёный тест не заметит эту подмену."];
    }
  },
  80:{
    title:"Что останется после слияния?",
    controls:["Взять таймаут 5 с из main","Включить кеш из feature"],
    labels:["Общий предок","Выбрано","Выполнено"],
    run([timeout,cache]){
      const chosen=(timeout?"5 с":"2 с")+(cache?" · кеш":" · без кеша");
      return [["2 с · без кеша",chosen,(Number(timeout)+Number(cache))+" из 2"],timeout&&cache?-1:1,
        timeout&&cache?"Обе правки сохранены. Теперь проверь поведение приложения при медленном ответе с пустым кешем.":timeout?"Сохранилась версия main целиком. Кеш из feature исчез.":cache?"Кеш включён, но вернулся старый таймаут. Запрос длиной 3 секунды снова не успеет завершиться.":"Сейчас выбран общий предок. Маркеров конфликта нет, но обе правки потеряны."];
    }
  },
  36:{
    title:"Что разбудит получателя в select?",
    controls:["Канал закрыт и пуст","Контекст отменён","Отключить канал через nil"],
    labels:["Чтение","ctx.Done()","Результат"],
    run([closed,cancel,nil]){
      const ready=closed&&!nil;
      return [[ready?"0, false":nil?"Отключено":"Ждём",cancel?"Готов":"Ждём",
        ready&&cancel?"Любая ветка":ready?"Конец потока":cancel?"Отмена":"Ожидание"],
        ready&&cancel?2:-1,ready&&cancel?"Обе ветки готовы. Положение case в исходном коде не даёт приоритета.":ready?"Чтение завершится сразу. Проверь ok, чтобы не принять ноль за данные.":cancel?"Можно выйти по отмене даже при отключённом входе.":"В select нет default. Пока ни одна ветка не готова, горутина спит."];
    }
  },
  37:{
    title:"Как два работника занимают одно место?",
    controls:["Оба прочитали 1 до записи","Проверять значение через CAS"],
    labels:["Первый","Второй","Выдано мест"],
    run([overlap,cas]){
      const twice=overlap&&!cas;
      return [["Занял",twice?"Занял":overlap?"CAS не прошёл":"Увидел 0",twice?2:1],twice?2:-1,
        twice?"Даже отдельные атомарные Load и Store не спасут. Обе проверки прошли, и оба работника записали 0.":overlap?"После первой замены в счётчике уже 0. Вторая попытка заменить 1 на 0 отклонена.":"Второй работник начал позже и увидел ноль. Такой порядок мог скрыть ошибку при проверке."];
    }
  },
  39:{
    title:"Клиент дождался подтверждения покупки?",
    controls:["COMMIT выполнен","Связь оборвалась до ответа","Повтор с тем же уникальным ключом"],
    labels:["После запроса","Клиент","Заказов в итоге"],
    run([commit,lost,key]){
      const twice=commit&&lost&&!key;
      return [[commit?"1 заказ":"0 заказов",lost?"Не знает":commit?"Успех":"Отказ",twice?2:1],twice?2:-1,
        !lost&&commit?"Успех подтверждён. Повтор не нужен.":!commit?"Первый запрос не изменил базу. В модели следующая попытка успешна.":key?"При повторе сервер находит уже созданный заказ по тому же ключу и возвращает его.":"Первая покупка сохранилась. Без защиты повторный запрос создаст ещё один заказ."];
    }
  },
  54:{
    title:"Где продолжит чтение группа Kafka?",
    controls:["Событие 41 ещё в работе","Подтвердить по последнему готовому"],
    labels:["Записи 40–42","Позиция группы","После сбоя"],
    run([gap,last]){
      const skip=gap&&last;
      return [[gap?"40 и 42 готовы":"Все готовы",gap&&!last?41:43,skip?"41 пропущено":gap?"42 повторится":"С позиции 43"],skip?2:-1,
        skip?"После перезапуска группа начнёт с 43. Запись 41 в журнале есть, но при обычном продолжении её пропустят.":gap?"Читаем с первой незавершённой записи. Для повторной обработки 42 нужна защита от дубля.":"Работа по всем трём записям завершена. Можно сохранить следующую позицию 43."];
    }
  },
  55:{
    title:"Что будет с заданием после обрыва канала?",
    controls:["Отчёт уже сохранён","Брокер получил Ack"],
    labels:["До сбоя","Очередь","После восстановления"],
    run([saved,ack]){
      return [[saved?"Есть отчёт":"Нет отчёта",ack?"Подтверждено":"Повтор",ack?(saved?"Готово":"Потеря"):saved?"Риск дубля":"Новая попытка"],
        saved!==ack?2:-1,ack?(saved?"Работа завершена, доставка подтверждена.":"Брокер уже считает задание выполненным. После сбоя некому сохранить результат."):saved?"Получатель может создать второй отчёт. Используй устойчивый идентификатор задания.":"При ручном подтверждении ещё не обработанное сообщение вернётся в очередь после закрытия канала."];
    }
  },
  66:{
    title:"Две доставки одного события. Сколько товара осталось из пяти?",
    controls:["Сбой после списания до Ack","Сохранять ключ вместе со списанием"],
    labels:["Первое списание","Доставка","Остаток"],
    run([crash,inbox]){
      const twice=crash&&!inbox;
      return [["5 → 4",crash?"Повтор":"Завершена",twice?3:4],twice?2:-1,
        !crash?"Подтверждение получено с первого раза. Разницу между обработчиками видно при сбое.":inbox?"Ключ e-17 уже зафиксирован вместе с остатком 4. Повторная доставка не меняет товар.":"Сбой после фиксации не откатил продажу. Работник повторно списал единицу по тому же событию."];
    }
  },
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
    title:"Первый шаг обновления трёх реплик",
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
    controls:["Основной вернул 503","Повторять при 503","Резерв тоже вернул 503"],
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
// Two snapshots of a single update step. Terminating Pods are omitted.
function rolloutDiagram(space,ready){
  const canReplace=space && ready;
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 360 185");
  svg.setAttribute("role","img");
  svg.setAttribute("aria-label",canReplace
    ?"Новая реплика готова. После удаления одной старой останутся две старые и одна новая."
    :"Три старые реплики продолжают работать. Новая "+(space?"не готова.":"ожидает назначения на узел."));
  svg.classList.add("rolloutDiagram");
  function node(tag,attrs,text){
    const el=document.createElementNS(svg.namespaceURI,tag);
    for(const [name,value] of Object.entries(attrs)) el.setAttribute(name,value);
    if(text)el.textContent=text;
    svg.append(el);
  }
  for(const [step,y] of [23,113].entries()){
    const replaced=step===1 && canReplace;
    const caption=!step?"После создания Pod v2":replaced?"После удаления одного Pod v1":"Замена приостановлена";
    node("text",{x:8,y,fill:"#282654","font-weight":650},caption);
    for(let i=0;i<4;i++){
      const x=8+i*87;
      const empty=replaced && i===3;
      const fresh=i===(replaced?2:3);
      const waiting=fresh && !canReplace;
      const color=empty?"#575a72":waiting?"#803b10":fresh?"#4930a2":"#125543";
      const fill=empty?"#f6f7fc":waiting?"#fff0df":fresh?"#eae6ff":"#dcf4eb";
      node("rect",{x,y:y+9,width:81,height:51,rx:9,fill,stroke:color,"stroke-dasharray":empty?"4 3":"none"});
      const style={x:x+40.5,fill:color,"text-anchor":"middle"};
      node("text",{...style,y:y+29,"font-weight":650},empty?"Свободно":fresh?"v2":"v1");
      node("text",{...style,y:y+48},empty?"—":waiting?(space?"Не готов":"Pending"):"Готов");
    }
  }
  return svg;
}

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
    const diagram=this.dataset.lab==="59" ? E("div","","rolloutPreview") : null;
    if(diagram) grid.before(diagram);
    function paint(){
      const flags=inputs.map(i=>i.checked);
      const [values,failure,why]=model.run(flags);
      if(diagram) diagram.replaceChildren(rolloutDiagram(...flags));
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

// A fixed prefix location, without regexes, rewrites or variables in proxy_pass.
function routeExperiment() {
  const box=E("section","","rentalDemo uriLab");
  const controls=E("div","","uriChoices");
  const output=E("output");
  const result=E("samp");
  const rule=E("samp");
  const path=E("select");
  const uri=E("select");
  const addSelect=(name,select,choices)=>{
    const label=E("label",name);
    for(const [text,value] of choices)select.add(new Option(text,value));
    select.onchange=paint;
    label.append(select);
    controls.append(label);
  };
  addSelect("Запрос клиента",path,[
    ["/shop/tea?size=2","/shop/tea?size=2"],
    ["/shop/cart/7","/shop/cart/7"],
    ["/shops/tea","/shops/tea"]
  ]);
  addSelect("Путь в proxy_pass",uri,[
    ["Без пути",""],["/","/"],["/inventory/","/inventory/"],["/inventory","/inventory"]
  ]);
  function paint() {
    const p=path.value, prefix="/shop/", target=uri.value;
    rule.textContent="location /shop/ {\n    proxy_pass http://catalog"+target+";\n}";
    const hit=p.startsWith(prefix);
    const route=!target?p:target+p.slice(prefix.length);
    result.replaceChildren();
    if(hit){
      const size=target?target.length:prefix.length;
      result.append(E("b",route.slice(0,size)),document.createTextNode(route.slice(size)));
    }else result.textContent="Запрос не передан";
    output.textContent=!hit?"Путь начинается с /shops/. Правило /shop/ его не выберет. В модели других правил нет.":
      !target?"После имени сервера нет пути. В приложение уходит весь исходный адрес после имени хоста.":
      !target.endsWith("/")?"После inventory нет слеша. Nginx соединит части буквально. Проверь название маршрута приложения.":
      "Подсвеченная часть заменила /shop/. Остаток пути и параметры сохранились.";
  }
  output.setAttribute("aria-live","polite");
  box.append(E("small","МОДЕЛЬ NGINX"),E("h3","Какой адрес получит приложение?"),
    controls,rule,E("small","ПУТЬ У ПРИЛОЖЕНИЯ"),result,output);
  paint();
  return box;
}

function cacheCostDemo(){
  const panel=E("section","","cacheCost");
  const result=E("output");
  result.setAttribute("aria-live","polite");
  panel.append(E("h3","Среднее время чтения с кешем"),
    E("p","Учебная модель, без замеров стенда. При промахе приложение ждёт и чтение из базы, и запись копии. Чтение и запись Redis занимают одинаковое время с учётом сети."));
  const fmt=n=>n.toLocaleString("ru-RU",{maximumFractionDigits:3});
  const controls=[
    ["Попадания из 100 запросов",0,100,1,80,""],
    ["Подготовка ответа из PostgreSQL",0.1,30,0.1,6," мс"],
    ["Одно обращение к Redis",0.1,10,0.1,1," мс"]
  ].map(([label,min,max,step,value,unit])=>{
    const row=E("label"),amount=E("strong"),input=E("input");
    Object.assign(input,{type:"range",min,max,step,value});
    input.setAttribute("aria-label",label);
    row.append(E("span",label),amount,input);
    panel.append(row);
    input.oninput=render;
    return {input,amount,unit};
  });
  const bars=["Без кеша","С кешем"].map(text=>{
    const row=E("div","","costRow"),bar=E("i"),amount=E("strong");
    row.append(E("span",text),bar,amount);
    panel.append(row);
    return {bar,amount};
  });
  function render(){
    const [hits,db,redis]=controls.map(({input,amount,unit})=>{
      const value=Number(input.value);
      amount.textContent=fmt(value)+unit;
      return value;
    });
    const miss=db+2*redis;
    const mean=(hits*redis+(100-hits)*miss)/100;
    [db,mean].forEach((value,i)=>{
      bars[i].amount.textContent=fmt(value)+" мс";
      bars[i].bar.style.width=(100*value/Math.max(db,mean))+"%";
    });
    const diff=db-mean;
    // mean = redis + (1 - hitRate) * (db + redis). Solve mean < db.
    const threshold=200*redis/(db+redis);
    result.textContent="Попадание занимает "+fmt(redis)+" мс, промах — "+fmt(miss)+" мс. Среднее за 100 запросов равно ("+hits+" × "+fmt(redis)+" + "+(100-hits)+" × "+fmt(miss)+") / 100 = "+fmt(mean)+" мс. "+
      (Math.abs(diff)<1e-8?"Время одинаковое.":(diff>0?"С кешем быстрее на ":"С кешем медленнее на ")+fmt(Math.abs(diff))+" мс.")+
      (threshold>=100?" Даже попадание занимает не меньше времени, чем прямое чтение.":" Для выигрыша нужно минимум "+(Math.floor(threshold+1e-9)+1)+" попаданий из 100.");
  }
  panel.append(result);
  render();
  return panel;
}
