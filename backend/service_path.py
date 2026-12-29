"""A service from its open file to its reverse proxy and container network."""
from .spec import chapter, task, write
from .proxy import proxy, conf

writer = r"""import os, signal, time
log = open("api.log","a",buffering=1)
def reopen(*_):
    global log
    new = open("api.log","a",buffering=1)
    log.close()
    log = new
    log.write("reopened\n")
signal.signal(signal.SIGHUP, reopen)
signal.signal(signal.SIGUSR1, lambda *_: log.write("order=42\n"))
log.write("started\n")
with open("writer.pid","w") as f:
    f.write(str(os.getpid()))
while True:
    signal.pause()
"""
logging = write("writer.py",writer)+"""
nohup python3 writer.py </dev/null >writer.out 2>&1 &
for n in {1..50}; do test -s writer.pid && break; sleep .05; done
test -s writer.pid
cp writer.pid /tmp/original.pid
mv api.log api.log.1
touch api.log
"""
chapter(115,"Почему журнал перестал расти",
    "Проследи путь от процесса до открытого файла и восстанови запись без перезапуска.",
    ("Заказы есть, а журнал пуст","После полуночи дежурный видит пустой api.log. Магазин по-прежнему принимает заказы. Вчерашний api.log.1 при этом продолжает расти.",
     "00:00   api.log  →  api.log.1\n00:01   создан новый api.log\n00:02   заказ 42 попал в api.log.1",
     "Программа открыла журнал вчера. После переименования она продолжает использовать уже открытую запись в таблице файлов процесса."),
    ("Куда попадёт следующая запись до переоткрытия?", "В прежний файл", "В новый api.log", "Само переименование не заставляет программу заново искать файл по имени."),
    ("""pid=$(cat writer.pid)
ls -li api.log api.log.1
ls -l /proc/$pid/fd
tail api.log.1""",
     "Команда ls -i показывает номер inode. В пределах одной файловой системы он помогает отличить объекты. На свежем стенде в архиве видна строка started. Пока не отправляй сигналы. В первом задании нужно продемонстрировать запись в архив, во втором важно оставить его в исходном состоянии."),
    [
    ("Имя файла и открытый файл","Каталог связывает имя с объектом файловой системы. Когда программа вызывает open, ядро возвращает небольшой номер — файловый дескриптор. Для записи через него программе больше не нужен поиск по пути. При переименовании каталожная запись меняется, а уже открытый дескриптор продолжает вести к тому же объекту."),
    ("Смотрим глазами процесса","В Linux каждому процессу соответствует каталог /proc с его номером PID. Внутри fd находятся ссылки на открытые ресурсы. Номера 0, 1 и 2 обычно соответствуют стандартному вводу, выводу и потоку ошибок. Журнал может получить номер 3 или любой другой свободный номер. Посмотри, на какой путь указывает ссылка, прежде чем выбирать номер."),
    ("Что произошло в полночь","Ротация ограничивает размер одного журнала. Старый файл переименовали и создали новый с прежним именем. У программы по-прежнему открыт вчерашний файл. Если его удалить при открытом дескрипторе, место на диске может оставаться занятым до закрытия последней ссылки на открытый файл. Поэтому показания du по каталогу и df по файловой системе иногда расходятся."),
    ("Как вернуть запись","Прочитай writer.py. Наша программа обрабатывает HUP и заново открывает api.log. Команда kill -HUP PID посылает этот сигнал. У других программ реакция может быть иной, вплоть до завершения процесса. Проверь документацию своего сервиса. Здесь USR1 просит записать order=42. В первом задании после чтения writer.pid выполни kill -USR1 PID, подставив номер процесса вместо PID. Посмотри tail api.log.1. Во втором сначала отправь HUP, дождись строки reopened через grep -qx reopened api.log и только тогда отправляй USR1. Сразу после kill обработчик может ещё не успеть отработать."),
    ("Проверка результата","Во втором задании проверка попросит процесс сделать ещё одну запись. Должен вырасти новый журнал. Архив и номер процесса должны остаться прежними. Если приложение пишет в стандартный вывод контейнера, за сбор и ротацию может отвечать уже внешний журналирующий компонент.")
    ],
    ("Почему touch api.log не решает проблему?", "Он создаёт имя или обновляет время файла. Таблица дескрипторов работающего процесса не меняется."),
    ("Место не освободилось","После удаления большого файла df всё ещё показывает занятый диск. Что искать?", "Посмотри lsof +L1 в пределах своих прав. Проверь, какой процесс удерживает удалённый файл, и выясни, как корректно попросить его закрыть дескриптор."),
    subject="Linux",env="linux",setup=logging)
same="""set -eu
pid=$(cat /tmp/original.pid)
cmp writer.pid /tmp/original.pid
kill -0 "$pid"
"""
task("trace","Куда пишет процесс","Найди номер дескриптора открытого api.log.1 у процесса из writer.pid. Запиши только номер в fd.txt. Отправь USR1 и дождись заказа 42 в архиве. Новый журнал должен остаться пустым.",
    "Путь /proc/PID/fd/N зависит от номера процесса и его собственных дескрипторов.","После ls -l проверь ссылку через readlink. Имя ссылки и есть номер.",
    """pid=$(cat writer.pid)
for file in /proc/$pid/fd/*; do
  if [[ $(readlink "$file") == /lab/api.log.1 ]]; then basename "$file" > fd.txt; fi
done
kill -USR1 "$pid"
sleep .1""",same+"""fd=$(cat fd.txt)
[[ $fd =~ ^[0-9]+$ ]]
test "$(readlink /proc/$pid/fd/$fd)" = /lab/api.log.1
grep -qx order=42 api.log.1
test ! -s api.log""")
task("rotate","Переключить журнал","Попроси уже работающий writer.py переоткрыть журнал. Отправь USR1 после появления reopened. Сохрани PID и содержимое api.log.1. Проверка отправит ещё один заказ.",
    "Доставка сигнала асинхронна. Сначала убедись, что обработчик завершился.","Используй kill -HUP и дождись строки через grep.",
    """pid=$(cat writer.pid)
kill -HUP "$pid"
for i in {1..40}; do grep -qx reopened api.log && break; sleep .05; done
kill -USR1 "$pid"
sleep .1""",same+"""grep -qx reopened api.log
grep -qx order=42 api.log
before=$(wc -l < api.log)
kill -USR1 "$pid"
for i in {1..40}; do [ "$(wc -l < api.log)" -gt "$before" ] && break; sleep .05; done
test "$(wc -l < api.log)" -gt "$before"
test "$(tail -1 api.log)" = order=42
test "$(cat api.log.1)" = started""")

exporter=write("export.sh",'''#!/bin/bash
case "$1" in
 ok) printf 'paid 8\\nnew 3\\npaid 8\\npaid 2\\n' ;;
 empty) echo 'new 3' ;;
 other) printf 'paid 90\\npaid 11\\npaid 4\\n' ;;
 *) echo 'paid 7'; echo 'source offline' >&2; exit 17 ;;
esac''')
chapter(116,"Как не опубликовать половину отчёта",
    "Проверь код завершения конвейера и сохрани прежний файл при сбое.",
    ("Пять тысяч заказов превратились в один","Скрипт отдаёт выгрузку сортировщику. Источник успевает вернуть одну строку и падает. Сортировщик успешно обрабатывает всё, что получил.",
     "Выгрузка     17  ·  соединение прервано\nСортировка    0  ·  одна строка готова",
     "У каждого участника конвейера свой результат. По умолчанию Bash сообщает код последней команды."),
    ("Можно ли публиковать отчёт только по успеху sort?", "Нет", "Да", "Сортировщик не знает, сколько строк планировал передать источник."),
    ("""bash export.sh fail | sort
echo "${PIPESTATUS[@]}"
set -o pipefail
bash export.sh fail | sort
echo "$?" """,
     "В первом опыте получишь 17 и 0. Во втором итоговый код равен 17. Посмотри PIPESTATUS сразу после конвейера. Даже следующая команда echo изменит этот массив."),
    [
    ("Два потока","Вертикальная черта соединяет стандартный вывод одной программы со стандартным вводом другой. Диагностика из потока ошибок остаётся в терминале. Проверь это на bash export.sh fail. Строка paid 7 относится к данным, а source offline должна попасть в сообщение об ошибке."),
    ("Решение принимает оболочка","В Bash команда set -o pipefail меняет итоговый код конвейера. При нескольких ошибках берётся код самой правой неуспешной команды. Если все успешны, получится ноль. Это свойство действует только в той оболочке, где его включили. Поэтому запиши настройку в самом pipeline.sh."),
    ("Пустой результат бывает правильным","Здесь строка состоит из статуса и числового номера. Команда awk '$1 == \"paid\" {print $2}' выводит второе поле для оплаченных заказов. Для дня без оплат она успешно вернёт пустой результат. Команда sort -nu упорядочит номера как числа и уберёт повторы. Проверяй и такой день."),
    ("Старый отчёт должен пережить ошибку","При записи через > report оболочка обнуляет файл до завершения программы. Создай временный файл рядом с результатом через tmp=$(mktemp \"$out.tmp.XXXXXX\") || exit 1. Команда trap 'rm -f -- \"$tmp\"' EXIT уберёт его при выходе оболочки. Записывай в него, а mv -- \"$tmp\" \"$out\" выполняй только после успеха. В одной файловой системе замена через переименование атомарна для читателей пути. Это не гарантия сохранности при отключении питания."),
    ("Проверка в терминале","В первой задаче сравни bash pipeline.sh ok и bash pipeline.sh fail. После запуска сразу выполни echo $?. Во второй задаче нужен ещё путь. Запусти bash pipeline.sh ok report, затем bash pipeline.sh fail report. Прочитай отчёт и отдельно попробуй bash pipeline.sh empty report. В каком из двух случаев файл должен опустеть? Первый аргумент доступен как $1, второй как $2. Кавычки вокруг переменной сохраняют пробелы в имени файла. Проверь и код возврата, и то, что осталось на диске.")
    ],
    ("Что изменится, если направить поток ошибок в конвейер через 2>&1?", "Диагностика смешается с данными. Она может попасть в отчёт, хотя фильтр ожидает только строки заказов."),
    ("Ночью нет оплат","Оператор решил оставить старый отчёт, если новый пуст. В чём риск?", "После успешной выгрузки без оплат останутся вчерашние данные. Различай отсутствие продаж и ошибку чтения источника."),
    subject="Автоматизация",env="linux",setup=exporter)
pipe="""set -o pipefail
bash export.sh "$1" | awk '$1 == "paid" {print $2}' | sort -nu"""
script=dict(file="pipeline.sh",starter="#!/bin/bash\n# Напиши сценарий. Запуск через bash pipeline.sh\n")
task("status","Не потерять ошибку","При запуске bash pipeline.sh РЕЖИМ передай режим в bash export.sh. Выведи номера paid по возрастанию без повторов. При ошибке верни код источника и оставь диагностику в stderr. Неполный stdout при сбое здесь допустим.",
    "Успешные режимы ok, empty и other дают разные данные. Любой другой режим имитирует сбой.","Включи pipefail до конвейера.",pipe,
    r"""set -eu
bash pipeline.sh ok > /tmp/actual
diff <(printf '2\n8\n') /tmp/actual
bash pipeline.sh other > /tmp/actual
diff <(printf '4\n11\n90\n') /tmp/actual
bash pipeline.sh empty > /tmp/actual
test ! -s /tmp/actual
rc=0
bash pipeline.sh fail >/tmp/actual 2>/tmp/errors || rc=$?
test "$rc" = 17
grep -qx 'source offline' /tmp/errors
! grep -q offline /tmp/actual""",**script)
task("atomic","Сохранить предыдущий отчёт","Вызов bash pipeline.sh РЕЖИМ ПУТЬ публикует номера paid по возрастанию без повторов. Успешный пустой день даёт пустой файл. При сбое верни ненулевой код и оставь прежний файл нетронутым. Временных файлов оставаться не должно.",
    "Путь может содержать пробелы. Исходный export.sh находится в рабочем каталоге.","Запиши результат во временный файл рядом с целевым и замени целевой файл через mv после успеха.",
    """out=$2
tmp=$(mktemp "$out.tmp.XXXXXX") || exit 1
trap 'rm -f -- "$tmp"' EXIT
"""+pipe+""" > "$tmp" || exit 1
mv -- "$tmp" "$out" """,
    r"""set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
out="$d/today report"
echo previous > "$out"
if bash pipeline.sh fail "$out"; then exit 1; fi
test "$(cat "$out")" = previous
bash pipeline.sh other "$out"
diff <(printf '4\n11\n90\n') "$out"
bash pipeline.sh empty "$out"
test -f "$out" && test ! -s "$out" || exit 1
bash pipeline.sh ok "$out"
diff <(printf '2\n8\n') "$out"
test "$(find "$d" -type f | wc -l)" = 1""",**script)

origin=write("service.py",r'''from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import sys
from pathlib import Path
name=sys.argv[1]
class Service(BaseHTTPRequestHandler):
    def do_GET(self):
        path=self.path.split('?')[0]
        code=200
        if path in ('/missing','/shop/missing'):code=404
        elif path=='/busy' or (name=='primary' and Path('/tmp/outage').exists()):code=503
        body=(name+' '+self.path+'\n').encode()
        self.send_response(code)
        self.send_header("Content-Length",str(len(body)+20 if path=='/broken' else len(body)))
        self.send_header("X-Worker",name)
        self.end_headers()
        self.wfile.write(body)
ThreadingHTTPServer(('127.0.0.1',int(sys.argv[2])),Service).serve_forever()''')+"""
nohup python3 service.py primary 9000 </dev/null >primary.log 2>&1 &
for i in {1..50}; do curl -fs http://127.0.0.1:9000/ready >/dev/null && break; sleep .05; done
curl -fs http://127.0.0.1:9000/ready >/dev/null
"""
chapter(117,"Сервер ответил 200, но файл оборвался",
    "Раздели ошибку соединения, HTTP-статус и полноту ответа.",
    ("Куда пропал конец отчёта?","Клиент скачал выгрузку и увидел строку 200 OK. Однако последнего заказа в файле нет. По журналам сервер успел передать заголовки и завершился во время отправки тела.",
     "Заголовок Content-Length  ·  36 байт\nПолучено                  ·  16 байт",
     "Заголовки идут раньше тела. Получение успешного статуса не гарантирует, что оставшиеся байты дойдут."),
    ("Какой результат следует проверить после завершения curl?", "Код выхода программы", "Только первую строку заголовков", "При преждевременном закрытии соединения curl может обнаружить недостающие байты по Content-Length."),
    (r"""curl -sS -D response.headers -o body -w '%{http_code}\n' http://127.0.0.1:9000/broken
echo "$?"
grep -i '^Content-Length:' response.headers
wc -c < body""",
     "Сначала увидишь HTTP 200 и сообщение curl об обрыве. Код процесса равен 18. Сравни размер, который сервер обещал в заголовке, с числом байтов на диске. Файл меньше обещанного на 20 байт."),
    [
    ("До запроса","Имя вроде api.test сначала нужно преобразовать в адрес. Для лаборатории используем числовой адрес 127.0.0.1 внутри контейнера. Выбор порта определяет, к какому слушающему сокету подключится клиент. Посмотри ss -ltn. На порту 9000 есть HTTP-сервер, на 9001 никто не слушает. В последнем случае не будет даже HTTP-заголовков."),
    ("Почему у одного запроса два кода","Посмотри на /ready, /busy и /broken на 9000, затем на /ready на 9001. Нужны отдельно статус HTTP и код завершения curl. Сочетание -sS убирает шкалу прогресса, оставляя сообщение об ошибке в stderr. Ключ -o отправляет тело в файл, а -w печатает статус в stdout. Вызов echo $? прочитает результат только предыдущей команды. Если успел выполнить даже удачный cat, ты узнаешь результат cat."),
    ("Как читать четыре возможных результата","На /ready получатся 200 и 0. На /busy увидишь 503 и 0. Приложение отказало, но ответ пришёл полностью. Для /broken результат 200 и 18. Получены заголовки успеха, а тело оборвалось. При обращении к закрытому порту на этом стенде увидишь 000 и 7. Обозначение 000 придумал curl для отсутствующего статуса. Для такого сравнения не передавай --fail, иначе HTTP-ошибка тоже изменит код выхода программы."),
    ("Когда можно заменить вчерашний прайс","На /broken заголовок Content-Length обещает ещё 20 байтов после фактического конца файла. Если направить вывод сразу в рабочий файл, вчерашние данные уже потеряны. Создай временный файл рядом с целевым через mktemp, задай очистку через trap при EXIT и загружай туда. Первым проверяй результат передачи. Только у полностью полученного ответа проверяй статус. Если он подходит, переименуй файл через mv в том же каталоге. Читатели увидят либо старую, либо новую версию."),
    ("Что включить в проверку перед выпуском","Получатель прайса ждёт JSON с номером версии. Прокси может вернуть страницу обслуживания с кодом 200. Даже при совпадении длины тела с Content-Length проверь, что ответ разбирается как JSON и содержит обязательное поле. На стенде в этом уроке проверяется только передача и статус, а содержимое ответов — обычный текст.")
    ],
    ("Может ли ошибка клиента сопровождаться HTTP 200?", "Да. В нашем опыте сервер успел передать успешный статус, а потом оборвал передачу тела."),
    ("Кто вернул 503?","Клиент получил полный ответ со статусом 503. Можно ли заключить, что приложение обработало запрос?", "Ответить мог промежуточный прокси. Сопоставь журнал прокси с журналом приложения по идентификатору запроса."),
    subject="Сети",env="linux",setup=origin)

def probe(slug,title,goal,note,hint,answer,expectations):
    check="""set -eu
audit() {
  local url=http://127.0.0.1:$1/$2
  local code=0
  bash pipeline.sh "$url" > /tmp/response || code=$?
  test "$code" = "$3" && test "$(cat /tmp/response)" = "$4" || {
    echo "$url — ожидалось $4 с кодом $3. Получено $(cat /tmp/response) с кодом $code"; exit 1;
  }
}
"""
    task(slug,title,goal,note,hint,answer,check+"\n".join("audit "+case for case in expectations),**script)

probe("observe","Два числа для каждого запроса",
    "Вызов bash pipeline.sh URL печатает через пробел HTTP-статус и код завершения curl без --fail. Если HTTP-ответа нет, статус 000. Сам сценарий завершается успешно. Тело не печатай.",
    "Проверь /ready, /busy и /broken на 9000 и недоступный адрес на 9001.",
    "Сохрани код выхода до следующей команды.",
    """status=$(curl -sS --max-time 2 -o /dev/null -w '%{http_code}' "$1")
rc=$?
echo "$status $rc" """,
    ["9000 ready 0 '200 0'","9000 busy 0 '503 0'","9000 broken 0 '200 18'","9001 ready 0 '000 7'"])
probe("decide","Проверка перед выпуском",
    "Вызов bash pipeline.sh URL печатает ready и возвращает 0 только при полной передаче с HTTP 200. При сбое передачи печатай transfer и возвращай 2. Для любого другого полностью полученного статуса печатай http и возвращай 1.",
    "Ошибка передачи важнее статуса. В тесте есть запросы с параметрами.","Проверь код curl до сравнения статуса.",
    """status=$(curl -sS --max-time 2 -o /dev/null -w '%{http_code}' "$1") || { echo transfer; exit 2; }
if [[ "$status" != 200 ]]; then echo http; exit 1; fi
echo ready""",
    ["9000 ready?x=3 0 ready","9000 missing 1 http","9000 busy 1 http","9000 broken 2 transfer","9001 ready 2 transfer"])

probe("entry", "Можно ли повторить загрузку",
    "Вызов bash pipeline.sh URL печатает ok при полной передаче с HTTP 200, absent при полной передаче с HTTP 404 и retry при 503, обрыве или отсутствии соединения. Во всех случаях завершается с кодом 0. Не печатай тело.",
    "Проверь и передачу, и статус.", "Сначала выясни, получено ли тело целиком.",
    """code=$(curl -sS --max-time 2 -o /dev/null -w '%{http_code}' "$1") || { echo retry; exit 0; }
case "$code" in
  200) echo ok ;;
  404) echo absent ;;
  *) echo retry ;;
esac""",
    ["9000 missing 0 absent","9000 ready?x=3 0 ok","9000 busy 0 retry","9000 broken 0 retry","9001 ready 0 retry"])

task("exam", "Загрузить новый прайс без потери старого",
     "Вызов bash pipeline.sh URL ФАЙЛ заменяет ФАЙЛ полным телом HTTP 200 и возвращает 0. При обрыве, недоступном порте или другом статусе верни ненулевой код. В этих случаях прежний файл должен остаться целым, а отсутствующий не должен появиться. Не оставляй временных файлов рядом с результатом. Путь может содержать пробелы.",
     "Сначала проверь загруженный ответ.", "Раздели загрузку и замену.",
     """out=$2
tmp=$(mktemp "$out.XXXXXX") || exit 1
trap 'rm -f "$tmp"' EXIT
code=$(curl -sS --max-time 2 -o "$tmp" -w '%{http_code}' "$1") || exit 1
test "$code" = 200 || exit 1
mv -- "$tmp" "$out" """,
     r"""set -eu
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
out="$d/price list"
for url in 9000/broken 9000/busy 9000/missing 9001/ready; do
  rm -f "$out"
  if bash pipeline.sh "http://127.0.0.1:$url" "$out"; then echo "Сбой принят за успех при $url"; exit 1; fi
  test ! -e "$out" || { echo 'Появился неполный файл'; exit 1; }
  echo stable > "$out"
  if bash pipeline.sh "http://127.0.0.1:$url" "$out"; then exit 1; fi
  echo stable | cmp - "$out"
done
for path in 'prices?city=1&day=2' 'report/v2'; do
  bash pipeline.sh "http://127.0.0.1:9000/$path" "$out"
  echo "primary /$path" | cmp - "$out"
done
test "$(find "$d" -mindepth 1 | wc -l)" = 1 || { echo 'Рядом остались временные файлы'; exit 1; }""", **script)


pool=conf.replace("    server {","""    upstream catalog {
        server 127.0.0.1:9000 max_fails=0;
        server 127.0.0.1:9001 backup;
    }
    server {""")
boot=origin+write("nginx.conf",pool)+"""
nohup python3 service.py backup 9001 </dev/null >backup.log 2>&1 &
for i in {1..50}; do curl -fs http://127.0.0.1:9001/ready >/dev/null && break; sleep .05; done
curl -fs http://127.0.0.1:9001/ready >/dev/null
"""
chapter(118,"Резервный сервер за Nginx",
    "Разреши резервную попытку для чтения и проверь поведение при отказе основной копии.",
    ("Два сервера, а каталог недоступен","Основной сервер отвечает 503, резервная копия исправна. Клиенты продолжают видеть ошибку. Посмотрим, когда прокси вообще имеет право попробовать другой сервер.",
     "Nginx   8080\nОсновной   9000  ·  primary\nРезервный  9001  ·  backup",
     "Обе копии уже запущены. Настроить нужно поведение прокси. Запросы в этом занятии только читают данные."),
    ("Обязательно ли повторять запрос, если товар отсутствует?", "Нет", "Да", "Обычный ответ 404 может означать, что товара нет. Повтор на каждой копии увеличит нагрузку."),
    ("""curl -si http://127.0.0.1:9000/ready
curl -si http://127.0.0.1:9001/ready""",
     "На свежем стенде оба запроса вернут 200. Найди заголовок X-Worker. Сначала увидишь primary, затем backup. Пока ты проверил только две копии по отдельности. Чтобы увидеть переключение между ними, понадобится запрос на порт 8080 через Nginx."),
    [
    ("Как прочитать конфигурацию стенда","Порт 8080 принадлежит Nginx. В nginx.conf уже есть группа upstream с именем catalog. Она объединяет primary на 9000 и backup на 9001. Ключевое слово backup определяет запасной адрес. Чтобы прокси до него дошёл, первая попытка должна закончиться событием, при котором разрешён переход. На стенде max_fails=0 отключает учёт прежних неудач основного узла, поэтому новый запрос снова начинает с него."),
    ("Какие ответы повторять","При закрытом порте нет соединения, а при 503 сервер доступен и сообщает об отказе. По умолчанию proxy_next_upstream допускает error и timeout. Условие http_503 добавляет полученный ответ к причинам перейти на резерв. Число в proxy_next_upstream_tries включает первый запрос. Ответ 404 может быть верным ответом об отсутствующем товаре. На стенде повтор для него только скрывал бы источник ошибки."),
    ("Чем опасен повтор","Представь, что первый сервер успел создать заказ, но ответ потерялся. Повторная отправка может создать второй заказ. Для операций записи нужна отдельная политика с защитой от дублей. Кроме того, если Nginx уже начал отправлять клиенту тело, незаметно заменить его другим ответом обычно нельзя."),
    ("Как узнать, помог ли резерв","Представь, что клиент увидел 200, а дежурный одновременно получил сигнал о сбое primary. Сравни $upstream_status и X-Worker. Цепочка 503, 200 означает, что клиент получил второй ответ. Заголовок X-Worker указывает, кто его сформировал. Для вывода статуса каждой попытки нужен add_header с always, иначе при итоговой ошибке диагностический заголовок может пропасть. При включённом сбое на стенде путь /missing всё равно вернёт 404, потому что сервис обрабатывает его раньше проверки сбоя."),
    ("Что редактировать","В routes.conf пиши только location внутри готового server. Проверка запустит Nginx на 8080. Команда cat nginx.conf покажет, где подключается этот файл через include. Если настроек несколько, проверь путь в каждом location и завершающий слеш в proxy_pass.")
    ],
    ("Почему две попытки не гарантируют успех?", "Обе копии могут зависеть от одной неисправной базы. Повтор займёт время и дополнительно нагрузит её."),
    ("Резерв вернул пустой каталог","Ответ 200 пришёл быстрее обычного, но товаров нет. Что проверить?", "Проверь тело на известном товаре, версию данных резервной копии и её соединение с базой. Одного статуса мало."),
    subject="Сети",env="python",setup=boot)

proxy("fallback","Вернуть витрину через резерв",
      "Настрой /shop/ через группу catalog. Сохрани полный путь и параметры. При 503 основной копии используй резерв. Для 404 верни исходный ответ. Остальные пути должны давать 404.",
      "Проверка делает GET до, во время и после отказа.","Используй proxy_pass без URI и добавь http_503 в proxy_next_upstream.",
      """location /shop/ {
    proxy_pass http://catalog;
    proxy_next_upstream error timeout http_503;
    proxy_next_upstream_tries 2;
}""",
      """from pathlib import Path
flag=Path('/tmp/outage')
try:
    url='/shop/product?sku=41'
    assert read(url).text.strip()=='primary '+url
    assert c.get('/else').status_code==404
    assert c.get('/shop/missing').status_code==404
    flag.touch()
    assert read(url).text.strip()=='backup '+url
finally:
    flag.unlink(missing_ok=True)
assert read('/shop/rice').text.strip()=='primary /shop/rice'""")
proxy("audit","Показать обе попытки",
      "Проксируй /api/ в catalog с удалением префикса /api и сохранением параметров. Повтори при 503. Добавь к ответу заголовок X-Attempts со значением $upstream_status даже при 404. При 404 резерв не нужен.",
      "Заголовок отражает последовательность ответов приложения.","Укажи слеш после имени группы в proxy_pass. Для add_header используй always.",
      """location /api/ {
    proxy_pass http://catalog/;
    proxy_next_upstream error timeout http_503;
    proxy_next_upstream_tries 2;
    add_header X-Attempts $upstream_status always;
}""",
      """from pathlib import Path
flag=Path('/tmp/outage')
try:
    r=read('/api/ready')
    assert r.headers.get('X-Attempts')=='200' and r.text.strip()=='primary /ready'
    r=c.get('/api/missing')
    assert r.status_code==404 and r.headers.get('X-Attempts')=='404'
    flag.touch()
    r=read('/api/order?n=7')
    assert r.text.strip()=='backup /order?n=7'
    assert re.split(r',\\s*',r.headers['X-Attempts'])==['503','200']
finally:
    flag.unlink(missing_ok=True)""")

proxy("entry","Назвать ответившую копию",
    "В routes.conf проксируй /read/ в catalog без префикса /read, с сохранением параметров. В ответ добавь X-Source со значением заголовка X-Worker приложения, включая ответы 404 и 503. В этой задаче запрещены повторные попытки. Вне /read/ оставь 404, путь /read без слеша не проверяется.",
    "Нужна информация от ответившей копии.", "Проверь значение заголовка при ошибке.",
    """location /read/ {
    proxy_pass http://catalog/;
    proxy_next_upstream off;
    add_header X-Source $upstream_http_x_worker always;
}""",
    """from pathlib import Path
flag=Path('/tmp/outage')
try:
    for suffix,status in [('book?lang=ru',200),('missing',404)]:
        r=c.get('/read/'+suffix)
        assert r.status_code==status and r.text.strip()=='primary /'+suffix, 'Проверь путь и статус'
        assert r.headers.get('X-Source')=='primary', 'Нет имени копии'
    flag.touch()
    r=c.get('/read/book')
    assert r.status_code==503 and r.headers.get('X-Source')=='primary', 'Нужен исходный отказ основной копии'
finally:
    flag.unlink(missing_ok=True)
assert c.get('/other').status_code==404""")

proxy("exam","Разные правила для витрины и диагностики",
    "Настрой в routes.conf два префикса через catalog. Убирай /view и /diag из путей /view/… и /diag/…, сохраняя параметры. При 503 разреши для /view/ вторую попытку на резерве. Для /diag/ всегда возвращай исходный ответ основной копии. При 404 повторять нельзя. Для обоих префиксов добавь X-History со статусами всех попыток даже при ошибке. Остальные пути оставь без проксирования.",
    "Проверь поведение обоих путей при одной аварии.", "Одинаковый upstream не требует одинаковой политики.",
    """location /view/ {
    proxy_pass http://catalog/;
    proxy_next_upstream error timeout http_503;
    proxy_next_upstream_tries 2;
    add_header X-History $upstream_status always;
}
location /diag/ {
    proxy_pass http://catalog/;
    proxy_next_upstream off;
    add_header X-History $upstream_status always;
}""",
    """from pathlib import Path
flag=Path('/tmp/outage')
def verify(prefix,path,worker,codes):
    r=c.get(prefix+path)
    assert r.status_code==codes[-1], (prefix,path,r.status_code)
    assert r.text.strip()==worker+' '+path, 'Проверь копию и путь'
    assert r.headers.get('X-History','').replace(' ','')==','.join(map(str,codes)), 'Проверь историю попыток'
try:
    for prefix in ['/view','/diag']:
        verify(prefix,'/item?n=7','primary',[200])
        verify(prefix,'/missing','primary',[404])
    flag.touch()
    verify('/diag','/item?a=2&b=3','primary',[503])
    verify('/view','/item?a=2&b=3','backup',[503,200])
    verify('/view','/busy','backup',[503,503])
finally:
    flag.unlink(missing_ok=True)
verify('/view','/ready','primary',[200])
assert c.get('/else').status_code==404""")


cluster="""docker network create edge
docker network create private
docker run -d --name shop --network edge busybox:1.36 sleep 3600
docker run -d --name blue --network private busybox:1.36 sh -c 'echo v1 > /tmp/index.html; exec httpd -f -p 8080 -h /tmp'
docker run -d --name green --network private busybox:1.36 sh -c 'echo v2 > /tmp/index.html; exec httpd -f -p 8080 -h /tmp'
docker inspect -f '{{.Id}} {{.State.StartedAt}}' shop blue green > /tmp/instances"""
chapter(119,"Как переключить клиента между контейнерами",
    "Сохрани адрес сервиса при переходе с одной версии на другую.",
    ("Клиент ищет catalog, сервер называется blue","Команда готовит новую версию каталога. Клиент shop обращается к catalog:8080. Сегодня там должна отвечать версия v1, а завтра v2. Конфигурацию клиента менять нельзя.",
     "shop  ·  сеть edge\nblue  ·  сеть private  ·  v1\ngreen ·  сеть private  ·  v2",
     "Имя сервиса можно закрепить за подключением к сети. Этим именем воспользуются другие участники той же сети."),
    ("Куда направится запрос к localhost из shop?", "В сам shop", "В соседний blue", "У этих контейнеров отдельные сетевые пространства имён."),
    ("""docker network inspect edge
docker inspect -f '{{json .NetworkSettings.Networks}}' blue
docker exec blue wget -qO- http://127.0.0.1:8080/""",
     "Последняя команда запускает wget внутри blue. Она проверяет только локальный доступ. Чтобы проверить путь покупателя, повтори запрос из shop по имени catalog."),
    [
    ("Где живёт имя","Пользовательская bridge-сеть Docker позволяет контейнерам находить друг друга по именам и дополнительным псевдонимам. В одной сети сервер может называться catalog, а в другой иметь собственное имя. Номер IP может измениться при пересоздании. Поэтому адрес с именем устойчивее, если при запуске снова настроить нужную сеть."),
    ("Как подключить работающий процесс","Читай docker network connect --alias ИМЯ СЕТЬ КОНТЕЙНЕР справа налево. Какой процесс должен стать видимым? В какой сети ждёт его клиент? Какое имя уже записано у клиента? Присоединение к edge сохраняет прежнюю сеть private. Проверь docker exec shop wget -qO- http://catalog:8080/. Успех требует и правильного имени, и слушающего сервера."),
    ("Зачем здесь нет -p","Два контейнера в одной пользовательской сети обращаются к внутреннему порту приложения. Публикация порта делает его доступным через адрес хоста. Для связи shop с каталогом такой вход не требуется. На стенде хостом внутреннего движка служит отдельное окружение Docker, а не твой ноутбук."),
    ("Как сменить версию","Сначала проверь green из private. Если клиент для проверки уже видит v2, можно менять маршрут магазина. Команда docker network disconnect снимает подключение только в указанной сети. После отключения старой копии назначь прежний псевдоним новой. Между командами будет короткий промежуток без адресата. Если дать двум контейнерам одинаковое имя одновременно, нельзя рассчитывать, что клиент выберет новый. Для плавного перехода понадобится прокси с проверками готовности и управлением трафиком."),
    ("Что доказывает проверка","Новый запуск wget создаёт свежее соединение. Долгоживущий клиент может продолжать работать по уже открытому соединению или хранить ответ DNS. Поэтому единичный удачный запрос ещё не доказывает, что все клиенты перешли на новую копию.")
    ],
    ("Почему ответ от blue по адресу 127.0.0.1 не доказывает доступность из shop?", "Этот запрос не проверяет общую сеть, разрешение имени или доступность на сетевом интерфейсе."),
    ("Два ответа под одним именем","На соседних запросах видны разные версии. С чего начать?", "Сравни список участников сети и псевдонимы каждого подключения. Уточни, через какой адрес и соединение ушёл конкретный запрос."),
    subject="Docker",env="docker",setup=cluster)
network_check="""set -eu
docker inspect -f '{{.Id}} {{.State.StartedAt}}' shop blue green | cmp - /tmp/instances
for c in blue green; do
  docker inspect -f '{{with .NetworkSettings.Networks.private}}yes{{end}}' "$c" | grep -qx yes
  test -z "$(docker port "$c")"
done
test "$(docker inspect -f '{{len .NetworkSettings.Networks}}' shop)" = 1
docker inspect -f '{{with .NetworkSettings.Networks.edge}}yes{{end}}' shop | grep -qx yes
"""
def alias_check(active,other,version):
    return network_check+"""
docker inspect -f '{{range .NetworkSettings.Networks.edge.Aliases}}{{println .}}{{end}}' ACTIVE | grep -qx catalog
test "$(docker inspect -f '{{len .NetworkSettings.Networks}}' OTHER)" = 1
test "$(docker exec shop wget -T 3 -qO- http://catalog:8080/)" = VERSION
""".replace("ACTIVE",active).replace("OTHER",other).replace("VERSION",version)

task("alias","Связать магазин с каталогом","Подключи blue к сети edge с именем catalog. Из shop получи http://catalog:8080/ и сохрани тело в /lab/page снаружи shop. Сохрани private, не меняй сети остальных и не перезапускай контейнеры. Порты не публикуй.",
    "Выполняй перенаправление после docker exec, в оболочке лаборатории.","После network connect укажи --alias, псевдоним, сеть и контейнер.",
    "docker network connect --alias catalog edge blue\ndocker exec shop wget -qO- http://catalog:8080/ > page",
    alias_check("blue","green","v1")+'test "$(cat page)" = v1')
task("switch","Переключить магазин на v2","На новом стенде blue уже подключён к edge как catalog. Проверь green из private и сохрани ответ в candidate. Убери blue из edge, сделай green единственным catalog в edge. Из shop запиши новый ответ в after. Сохрани private и все процессы. Не публикуй порты.",
    "Временный контейнер с --rm может проверить кандидата по его собственному имени.","Укажи --network private при запуске клиента для предварительной проверки.",
    """docker run --rm --network private busybox:1.36 wget -qO- http://green:8080/ > candidate
docker network disconnect edge blue
docker network connect --alias catalog edge green
docker exec shop wget -qO- http://catalog:8080/ > after""",
    alias_check("green","blue","v2")+'test "$(cat candidate)" = v2\ntest "$(cat after)" = v2',
    "docker network connect --alias catalog edge blue")

volume="""docker volume create source
docker run --rm -v source:/data busybox:1.36 sh -ec '
mkdir -p /data/orders /data/empty
echo 42 > /data/orders/current
echo 2 > /data/.schema
echo 180 > /data/orders/previous
'
"""
chapter(120,"Как проверить резервную копию Docker-тома",
    "Создай архив и восстанови его в отдельный том, не меняя рабочие данные.",
    ("Зелёный отчёт о пустой копии","Ночной сценарий сохранил файл backup.tar. При восстановлении приложение отказалось читать заказы. В копии не оказалось скрытого файла .schema, в котором записана версия формата.",
     "orders/current  ·  42\norders/previous ·  180\n.schema         ·  2\nempty/          ·  пустой каталог",
     "Наличие архива подтверждает создание файла. Проверка восстановления должна подтвердить, что приложение сможет использовать содержимое."),
    ("Почему перечня обычных файлов недостаточно?", "Можно потерять скрытые файлы и пустые каталоги", "Любой архив автоматически сохраняет их", "Раскрытие маски * в обычной оболочке пропускает имена с начальной точкой."),
    ("""docker run --rm -v source:/data:ro busybox:1.36 ls -la /data
docker run --rm -v source:/data:ro busybox:1.36 tar -C /data -cf - . > preview.tar
tar -tf preview.tar""",
     "Параметр -C задаёт каталог, точка включает всё его содержимое. После -f стоит дефис, поэтому архив идёт в стандартный вывод. Внешняя оболочка пишет в preview.tar. Во втором задании уже лежит backup.tar со вчерашними данными. Не перезаписывай его сегодняшним снимком."),
    [
    ("Кому принадлежит файл","У контейнера есть собственный изменяемый слой. Именованный том живёт отдельно. Если удалить временный контейнер после чтения, том source останется. Здесь он подключён к /data только для чтения через суффикс :ro. Это защищает исходные файлы от случайного изменения командой копирования."),
    ("Две оболочки","Посмотри, где стоит знак перенаправления. После команды docker run он относится к внешней оболочке. Внутри кавычек после sh -c он оказался бы внутри временного контейнера. Для потока архива не добавляй -t. Псевдотерминал предназначен для интерактивного текста и может изменить байты."),
    ("Проверить восстановлением","Распакуй архив в новый пустой том. Если там уже были файлы, они могут замаскировать пропуск в копии. У tar для извлечения вместо c нужен x. Дефис после -f теперь означает чтение со стандартного ввода. Передай файл через < и оставь вход контейнера открытым ключом -i. Затем подключи восстановленный том на чтение к другому контейнеру и сравни содержимое с ожидаемым."),
    ("Как убедиться в независимости","После восстановления исходный том может измениться. Вторая задача специально даёт архив с прежним заказом и рабочий том с новым. Если просто скопировать сегодняшний каталог, потерянный заказ не вернётся. Сверяй версию схемы и содержимое, а не только имена файлов."),
    ("Где заканчивается этот способ","В этом упражнении обычные файлы неподвижны во время копирования. Если приложение одновременно меняет несколько файлов, можно получить несогласованное состояние. Для работающего PostgreSQL нужен поддерживаемый механизм резервного копирования и проверка восстановления базы, а не произвольное архивирование её каталога.")
    ],
    ("Как отличить резервную копию от второй ссылки на рабочие данные?", "Восстанови прошлое состояние в отдельный том и сравни его с текущим. Изменения в одном томе не должны отражаться в другом."),
    ("Архив за прошлую неделю","Восстановление прошло успешно, но отсутствуют вчерашние заказы. Что упустили?", "Помимо технической целостности проверь время последней успешной копии и допустимую потерю данных. Старая исправная копия может быть слишком старой для бизнеса."),
    subject="Docker",env="docker",setup=volume)
archive="docker run --rm -v source:/data:ro busybox:1.36 tar -C /data -cf - . > backup.tar"
verify_copy="""set -eu
test -s backup.tar
check_data='test "$(cat /data/.schema)" = 2 && test "$(cat /data/orders/current)" = 42 && test "$(cat /data/orders/previous)" = 180 && test -d /data/empty'
"""
task("archive","Сохранить полное дерево","Создай /lab/backup.tar из корня тома source. При распаковке в /data файлы должны оказаться прямо в /data. Включи скрытую версию схемы и пустой каталог. Сохрани содержимое source.",
    "Для чтения тома используй временный busybox:1.36 с подключением :ro.","Передай tar точку вместо маски *.",archive,
    verify_copy+"""docker run --rm -v source:/data:ro busybox:1.36 sh -ec "$check_data"
docker run --rm -i busybox:1.36 sh -ec "mkdir /data; tar -C /data -xf -; $check_data" < backup.tar""")
task("restore","Восстановить вчерашний заказ","В /lab уже лежит backup.tar со вчерашними данными. Сегодня в source номер заказа 99. Восстанови архив в отдельный именованный том restored. Не меняй исходные файлы и архив. Сохрани версию схемы и пустой каталог.",
    "Сравни номер заказа в двух томах.","Подключи restored для записи и передай поток в tar через docker run -i.",
    """docker volume create restored
docker run --rm -i -v restored:/data busybox:1.36 tar -C /data -xf - < backup.tar""",
    verify_copy+"""cmp backup.tar /tmp/original.tar
docker volume inspect restored >/dev/null
docker run --rm -v restored:/data:ro busybox:1.36 sh -ec "$check_data"
docker run --rm -v source:/data:ro busybox:1.36 sh -ec 'test "$(cat /data/orders/current)" = 99 && test "$(cat /data/.schema)" = 2 && test "$(cat /data/orders/previous)" = 180 && test -d /data/empty'""",
    archive+"""
cp backup.tar /tmp/original.tar
docker run --rm -v source:/data busybox:1.36 sh -c 'echo 99 > /data/orders/current'""")
