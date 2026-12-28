"""Independent entry and exit scenarios for Linux. Each runs in a fresh /lab."""
from backend.spec import write

bank = {}


def pair(number, setup, entry, exam):
    key = str(number).zfill(2)
    for phase, (title, goal, answer, check) in zip(("entry", "exam"), (entry, exam)):
        uid = key + "-" + phase
        public = dict(id=uid, assessmentOnly=phase, title=title, goal=goal, engine=False)
        bank[uid] = dict(
            **public, setup=setup, check="set -e\n" + check, answer=answer,
            note="Результат проверяется в /lab.", hint="Сверь результат с условием.",
        )


def attach(modules, tasks):
    lessons = {m["id"]: m for m in modules}
    for uid, task in bank.items():
        if uid in tasks:
            raise ValueError(f"Повтор идентификатора {uid}")
        tasks[uid] = task
        lesson = lessons[uid.split("-")[0]]
        lesson.setdefault("assessments", []).append({
            k: task[k] for k in ("id", "title", "goal", "assessmentOnly", "engine")
        })


pair(1, """mkdir -p 'build notes'
printf 'init\\ncompile\\npackage\\nready\\n' > 'build notes/output'
echo staging > 'build notes/.target'""",
    ("Результат сборки", "В файл result.txt запиши последнюю строку из «build notes/output» с переводом строки.",
     "tail -n 1 'build notes/output' > result.txt",
     "diff -u <(echo ready) result.txt"),
    ("Передача смены", "Запиши в handoff три строки. Сначала содержимое скрытого файла .target из «build notes», затем последние две строки output из той же папки. Сохрани исходные файлы.",
     "cat 'build notes/.target' > handoff\ntail -n 2 'build notes/output' >> handoff",
     """diff -u <(printf 'staging\\npackage\\nready\\n') handoff
test "$(cat 'build notes/.target')" = staging
diff -u <(printf 'init\\ncompile\\npackage\\nready\\n') 'build notes/output'"""))

pair(2, """mkdir -p release/conf release/tmp
echo private > release/.env
echo yes > release/conf/active
echo old > release/tmp/cache.tmp
echo stay > release/conf/cache.tmp.example
echo draft > 'release/conf/test 1.tmp'""",
    ("Снимок перед выпуском", "Скопируй каталог release целиком в before, включая скрытые файлы. Нужен отдельный каталог. Оригинал сохрани.",
     "cp -a release before",
     """test -d before && test ! -L before
test -f release/.env && test -f release/conf/active
diff -qr release before
test ! before/.env -ef release/.env"""),
    ("Сборка без временных файлов", "Создай копию release под именем ship. В ней удали только обычные файлы с окончанием .tmp на любой глубине. Сохрани скрытые файлы, пустые каталоги и весь оригинал.",
     "cp -a release ship\nfind ship -type f -name '*.tmp' -delete",
     """test -d ship/tmp && test ! -L ship
test "$(cat ship/.env)" = private
test "$(cat ship/conf/active)" = yes
test "$(cat ship/conf/cache.tmp.example)" = stay
test -z "$(find ship -type f -name '*.tmp' -print)"
test "$(cat release/tmp/cache.tmp)" = old
test "$(cat 'release/conf/test 1.tmp')" = draft
test "$(find ship -type f | wc -l)" = 3"""))

pair(3, """mkdir vault
echo token > vault/key
chmod 755 vault
chmod 644 vault/key
ln vault/key vault/backup""",
    ("Доступ по группе", "Назначь vault/key права rw-r----- и сохрани связь с vault/backup.",
     "chmod 640 vault/key",
     """test "$(stat -c %a vault/key)" = 640
test vault/key -ef vault/backup"""),
    ("Два имени секрета", "Оставь только владельцу полный доступ к vault. Оба имени key и backup должны указывать на один обычный файл с текстом token. Только владелец может читать и изменять его, исполнение запрещено всем. Символические ссылки не подходят.",
     "chmod 700 vault\nchmod 600 vault/key",
     """test "$(stat -c %a vault)" = 700
test "$(stat -c %a vault/key)" = 600
test ! -L vault/key && test ! -L vault/backup || exit 1
test vault/key -ef vault/backup
test "$(cat vault/key)" = token"""))

pair(4, """printf 'api 200 75\\napi 503 23\\nweb 500 100\\napi 502 93\\napi 404 90\\nweb 200 4\\n' > access.log""",
    ("Неуспешные запросы API", "В access.log три поля через пробел — сервис, код, время. Запиши в failed целиком строки api с кодом от 400 включительно в исходном порядке.",
     """awk '$1=="api" && $2>=400' access.log > failed""",
     """diff -u <(printf 'api 503 23\\napi 502 93\\napi 404 90\\n') failed"""),
    ("Самые долгие отказы", "Из access.log (сервис, код, миллисекунды) выбери два самых медленных ответа с кодом 500–599. Запиши целые строки в top.log по убыванию времени.",
     """awk '$2>=500 && $2<600' access.log | sort -k3,3nr | head -n 2 > top.log""",
     """diff -u <(printf 'web 500 100\\napi 502 93\\n') top.log"""))

pair(5, write("pool.json",'''{"nodes":[{"id":"a","up":true,"free":2},{"id":"b","up":false,"free":50},{"id":"c","up":true,"free":6}]}'''),
    ("Адреса живых узлов","Из pool.json выгрузи в ready идентификаторы всех узлов с up=true, каждый на новой строке без кавычек, в порядке массива.",
     "jq -r '.nodes[] | select(.up) | .id' pool.json > ready",
     """diff -u <(printf 'a\\nc\\n') ready"""),
    ("Ёмкость работающих узлов","По данным pool.json создай report.json с двумя полями. node — строка с id работающего узла с максимальным free. total — сумма free всех работающих узлов. Работающий означает up=true.",
     """jq '[.nodes[] | select(.up)] | {node: max_by(.free).id, total: (map(.free) | add)}' pool.json > report.json""",
     """jq -es '. == [{"node":"c","total":8}]' report.json >/dev/null"""))

pair(6, """mkdir -p site/conf site/run
echo 8088 > site/conf/port
echo api > site/conf/name
echo 345 > site/run/pid
tar -czf site.tgz site""",
    ("Восстановление конфигурации","Восстанови только каталог site/conf из site.tgz под restore/site/conf. Не переноси site/run. Исходный архив оставь на месте.",
     "mkdir -p restore\ntar -xzf site.tgz -C restore site/conf",
     """test -f site.tgz
test ! -e restore/site/run
diff -qr site/conf restore/site/conf"""),
    ("Архив для переезда","Создай переносимый gzip-архив transfer.tgz с каталогом site и его конфигурацией, без site/run. Создай файл SUMS для проверки transfer.tgz через sha256sum -c. Исходный site не трогай.",
     "tar -czf transfer.tgz --exclude=site/run site\nsha256sum transfer.tgz > SUMS",
     """test -f site/run/pid
diff -u <(sha256sum transfer.tgz) SUMS
tar -tzf transfer.tgz > /tmp/transfer.list
! grep -Eq '^([.]/)?site/run(/|$)' /tmp/transfer.list || exit 1
test "$(tar -xOzf transfer.tgz site/conf/port)" = 8088
test "$(tar -xOzf transfer.tgz site/conf/name)" = api"""))

pair(7, """nohup sleep 2700 </dev/null >/dev/null 2>&1 & echo $! > batch.pid
nohup sleep 2800 </dev/null >/dev/null 2>&1 & echo $! > api.pid""",
    ("Имя исполняемой команды","В api.pid лежит PID процесса. Сохрани в name только имя запущенной команды без аргументов и заголовка.",
     '''ps -p "$(cat api.pid)" -o comm= > name''',
     """diff -u <(echo sleep) name"""),
    ("Приостановить только пакетную обработку","Приостанови процесс из batch.pid, не завершая его. Оставь процесс из api.pid работающим. Оба PID должны остаться прежними.",
     '''kill -STOP "$(cat batch.pid)"''',
     """test "$(ps -p "$(cat batch.pid)" -o stat= | cut -c1)" = T
ps -p "$(cat api.pid)" -o stat= | grep -Eq '^[RS]'"""))

pair(8, ":",
    ("Имена с пробелами","Напиши сценарий jobs для запуска через bash jobs. Для каждого аргумента выведи строку «run:» и сразу значение без дополнительного пробела. При отсутствии аргументов вывод пустой.",
     write("jobs",'''for job in "$@"; do printf 'run:%s\\n' "$job"; done'''),
     """bash jobs 'full build' '' '*' > /tmp/got
diff -u <(printf 'run:full build\\nrun:\\nrun:*\\n') /tmp/got
bash jobs > /tmp/got
test ! -s /tmp/got"""),
    ("Проверить все входные файлы","Создай сценарий preflight для запуска через bash. Если аргументов нет, заверши его с кодом 2. Если хотя бы один путь не является обычным файлом, верни 3. Иначе напечатай количество файлов и верни 0. При ошибках stdout пуст. Поддержи пробелы в путях.",
     write("preflight",'''if [[ $# -eq 0 ]]; then exit 2; fi
for f in "$@"; do
  [[ -f "$f" ]] || exit 3
done
echo "$#"'''),
     """touch '/tmp/in 1' /tmp/in2
rc=0
bash preflight >/tmp/out || rc=$?
test "$rc" = 2
test ! -s /tmp/out
for bad in /tmp/missing /tmp; do
  rc=0
  bash preflight '/tmp/in 1' "$bad" /tmp/in2 >/tmp/out || rc=$?
  test "$rc" = 3
  test ! -s /tmp/out
done
bash preflight '/tmp/in 1' /tmp/in2 >/tmp/out
diff -u <(echo 2) /tmp/out
bash preflight /tmp/in2 >/tmp/out
diff -u <(echo 1) /tmp/out"""))

pair(17, """printf 'ok\\n' > records
mkdir -p 'spool/cold'
printf 'abc' > 'spool/cold/a file'
printf '12345' > spool/b""",
    ("Лимит открытых файлов","Сохрани в maxfd только мягкий лимит открытых файлов процесса PID 1 из /proc/1/limits.",
     """awk '/^Max open files/ {print $4}' /proc/1/limits > maxfd""",
     """diff -u <(awk '/^Max open files/ {print $4}' /proc/1/limits) maxfd"""),
    ("Защитить смену от зависания","Напиши сценарий bounded. Запуск bash bounded КОМАНДА АРГУМЕНТЫ должен выполнить команду, передав все аргументы без потерь, и ограничить время одной секундой. Сохрани stdout и код завершения команды. При превышении срока ожидается 124. Проверяем команды, завершающиеся по TERM.",
     write("bounded",'exec timeout 1 "$@"'),
     """bash bounded cat 'spool/cold/a file' >/tmp/out
test "$(cat /tmp/out)" = abc
rc=0
bash bounded bash -c 'exit 7' || rc=$?
test "$rc" = 7
rc=0
timeout 4 bash bounded sleep 2 || rc=$?
test "$rc" = 124"""))

pair(115, """echo init > worker.log
nohup bash -c 'exec 8>>worker.log; mv worker.log worker.log.1; touch worker.log; exec sleep 2700' </dev/null >/dev/null 2>&1 & echo $! > pid
for i in {1..50}; do
  if [[ -e worker.log.1 && -e worker.log ]]; then break; fi
  sleep .05
done
test -e worker.log.1""",
    ("Куда ведёт дескриптор","Процесс из pid держит журнал на дескрипторе 8. Сохрани в target абсолютный путь к открытому файлу.",
     'readlink "/proc/$(cat pid)/fd/8" > target',
     """diff -u <(echo /lab/worker.log.1) target"""),
    ("Снимок после ротации","Процесс из pid держит открытым дескриптор 8. Запиши в opened номер inode открытого файла, а в current — inode нынешнего worker.log. По одному числу без подписей. Оставь процесс и оба файла на месте.",
     'stat -Lc %i "/proc/$(cat pid)/fd/8" > opened\nstat -c %i worker.log > current',
     """diff -u <(stat -c %i worker.log.1) opened
diff -u <(stat -c %i worker.log) current
test "$(cat opened)" != "$(cat current)"
test "/proc/$(cat pid)/fd/8" -ef worker.log.1"""))

pair(116, """printf 'a\\nb\\n' > source""",
    ("Статус конвейера","Сценарий size должен напечатать число байтов указанного файла через конвейер с wc и вернуть ненулевой статус при ошибке чтения. Запуск через bash size ПУТЬ.",
     write("size",'set -o pipefail\ncat -- "$1" | wc -c'),
     """test "$(bash size source)" = 4
rc=0
bash size absent >/dev/null 2>&1 || rc=$?
test "$rc" -ne 0"""),
    ("Публикация результата команды","Напиши publish. При вызове bash publish КОМАНДА АРГУМЕНТЫ сохрани stdout команды в latest только при успехе. До завершения команды прежний latest должен оставаться доступен. При ошибке сохрани старый файл, верни исходный код ошибки. Удали временные файлы.",
     write("publish",'''tmp=$(mktemp ./report.XXXXXX) || exit 1
trap 'rm -f -- "$tmp"' EXIT
"$@" > "$tmp" || exit $?
mv -f -- "$tmp" latest'''),
     """echo original > latest
find . -maxdepth 1 -type f | sort > /tmp/files.before
rc=0
bash publish bash -c 'echo partial; exit 9' || rc=$?
test "$rc" = 9
test "$(cat latest)" = original
bash publish bash -c 'echo first; test "$(cat latest)" = original || exit 6; echo second'
diff -u <(printf 'first\\nsecond\\n') latest
find . -maxdepth 1 -type f | sort > /tmp/files.after
diff -u /tmp/files.before /tmp/files.after"""))
