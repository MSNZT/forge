from .spec import module, task

module(
    17,
    "Эксплуатация",
    "Linux для сервисов",
    "Диагностика процесса, лимитов, сигналов и потери логов.",
    """В каталоге /proc/PID/fd содержатся ссылки по номерам открытых дескрипторов. Среди них могут быть файлы, каналы и сетевые сокеты. Начни с PID процесса и проверь назначение дескрипторов 0, 1 и 2. Если журнал переименован, а файловая система продолжает заполняться, посмотри на открытые файлы процесса. Даже после удаления последнего имени ядро сохраняет данные, пока файл открыт. Переоткрытие журнала должно быть предусмотрено приложением.

В пути /proc/321/fd/7 число 321 выбирает процесс, а 7 выбирает запись в его собственной таблице дескрипторов. В другом процессе дескриптор 7 может означать другой файл или вообще отсутствовать. Команда readlink показывает цель ссылки, не читая данные через дескриптор. Если процесс завершится, каталог может исчезнуть между двумя командами. При диагностике сначала проверь, что PID относится к нужной программе.

В /proc/PID/limits строка Max open files задаёт мягкий и жёсткий пределы дескрипторов. Рабочее ограничение задаёт мягкий предел. Подсчёт открытых дескрипторов показывает текущее использование. Сравни наблюдения до нагрузки, во время неё и после завершения запросов. Если число дескрипторов продолжает расти после нескольких одинаковых серий, проверь пути закрытия файлов и сокетов, особенно при ошибках. Увеличение лимита лишь отложит отказ при утечке.

При мягком лимите 128 новые дескрипторы обычно получают номера от 0 до 127. Если уже открыты три стандартных потока, слушающий сокет и два журнала, для остальных нужд остаётся максимум 122 номера в этом диапазоне. Одно соединение может дополнительно требовать обращения к базе или файлу. Сравнение числа клиентов с лимитом без учёта этих расходов даёт завышенную оценку.

Команда timeout ограничивает продолжительность внешнего вызова. В обычном режиме GNU timeout возвращает 124 при превышении срока. Сохрани статус до запуска следующей команды. При штатном завершении сервис должен перестать принимать работу, закончить текущие операции в пределах бюджета и закрыть ресурсы. Если оболочка нужна только для подготовки окружения, последняя команда exec заменяет её процессом сервиса с тем же PID. Это упрощает доставку сигналов.

При вызове bash probe printf '%s' 'a b' сценарий получает три аргумента. Сочетание "$@" разворачивает их в три отдельных слова даже при пробелах. Параметр timeout 1s задаёт срок ожидания. Если программа сама вернула 1 раньше, важно сохранить 1. По истечении времени GNU timeout по умолчанию посылает TERM. Программа может перехватить или проигнорировать сигнал. Жёсткая верхняя граница для такой программы потребует отдельного решения об эскалации.

Для сравнения журналов нескольких сервисов приведи время к UTC и проверь совпадение идентификатора запроса. Одинаковая секунда ещё не связывает две записи при высокой нагрузке. Для измерения длительности внутри одного процесса используй монотонный источник времени. Коррекция системных часов может исказить разность двух календарных отметок. При расследовании сохрани исходные строки вместе с часовым поясом и именем процесса.

В строках 3 r7 queued и 4 r70 done поиск подстроки r7 совпадёт дважды. При сравнении второго поля целиком останется только первая запись. После объединения двух файлов сравнивай номер события численно. При обычном текстовом порядке строка с 12 окажется перед строкой с 3. Сортировать каждый файл отдельно недостаточно, если события из разных источников чередуются.""",
    (
        "exec 7>demo.log\nmv demo.log demo.old\necho hello >&7\nreadlink /proc/$$/fd/7\nexec 7>&-",
        "Ссылка указывает на demo.old. Процесс записал hello в прежний открытый объект. Последняя команда закрывает дескриптор.",
    ),
    "Почему после удаления большого лога df может показывать прежнее заполнение?",
    "У процесса ещё может быть открыт файл. Проверь ссылки в /proc/PID/fd и штатно переоткрой журнал.",
    "linux",
)
task(
    "fd",
    "Потерянный лог",
    "Процесс из pid держит журнал на дескрипторе 7. Запиши текущий абсолютный путь в target.\nПример\nЕсли ссылка для дескриптора 7 указывает на /lab/archive.log, запиши именно /lab/archive.log. Номер дескриптора в ответ не входит.",
    "Приложение не обязано знать, что файл переименовали. Ядро показывает фактический объект через /proc.",
    "Используй readlink без -f.",
    "readlink /proc/$(cat pid)/fd/7 > target",
    'test "$(cat target)" = "$PWD/old.log"',
    """nohup bash -c 'exec 7>current.log; mv current.log old.log; touch current.log; exec sleep 3600' </dev/null >/dev/null 2>&1 & echo $! > pid
sleep .15""",
)
task(
    "limit",
    "Сколько соединений?",
    "В файле pid указан PID процесса. Найди его мягкий лимит открытых файлов. Запиши в soft только десятичное число. Лимит текущей оболочки может отличаться.\nПример\nЕсли в строке Max open files стоят числа 256 и 1024, в soft нужно записать только 256.",
    "У соседнего процесса значение может отличаться от ulimit -n текущей оболочки.",
    "В строке Max open files нужен четвёртый столбец.",
    """awk '/^Max open files/{print $4}' /proc/$(cat pid)/limits > soft""",
    'test "$(cat soft)" = 128',
    """nohup bash -c 'ulimit -Sn 128; exec sleep 3600' </dev/null >/dev/null 2>&1 & echo $! > pid
sleep .15""",
)
task(
    "deadline",
    "Бюджет на запуск",
    "Создай файл probe для bash probe COMMAND [ARGS...]. Передай аргументы без потерь, прерви процесс через секунду с кодом 124. Для быстрого вызова верни исходный код.\nПример\nbash probe printf '%s' \"a b\" → текст a b\nbash probe false → код 1\nbash probe sleep 3 → код 124",
    "GNU timeout возвращает 124 при превышении времени с обычной обработкой TERM. Коды приложения нужны для решений CI.",
    'Передай все параметры как "$@".',
    """echo 'timeout 1s "$@"' > probe""",
    """test "$(bash probe printf '%s' 'a b')" = 'a b' && (bash probe false; test $? = 1) && (bash probe sleep 2; test $? = 124)""",
)
task(
    "rotate",
    "Ротация без потери записей",
    "Перемести access.log в access.log.1. Создай пустой access.log с правами 640 и сохрани содержимое старого файла.\nПример\nВ access.log.1 остаются прежние записи. Новый access.log пуст и имеет режим -rw-r-----.",
    "Работающий процесс после такой операции может нуждаться в отдельном сигнале переоткрытия. Здесь писатель остановлен.",
    "install может создать файл из /dev/null с заданными правами.",
    "mv access.log access.log.1\ninstall -m 640 /dev/null access.log",
    'grep -qx request-9 access.log.1 && test ! -s access.log && test "$(stat -c %a access.log)" = 640',
    "echo request-9 > access.log",
)
task(
    "utc",
    "Время инцидента",
    "В timestamp лежит ISO 8601 со смещением. Запиши в utc время в виде YYYY-MM-DDTHH:MM:SSZ с переводом в UTC.\nПример\n2026-06-02T01:10:00+03:00 → 2026-06-01T22:10:00Z",
    "Дата меняется при переходе через полночь. Ручное вычитание часов часто даёт ошибку на границе месяца.",
    "GNU date принимает -u -d и строку формата.",
    """date -u -d "$(cat timestamp)" +%FT%TZ > utc""",
    "grep -qx 2026-03-31T22:15:00Z utc",
    "echo '2026-04-01T01:15:00+03:00' > timestamp",
)
task(
    "term",
    "Мягкая остановка",
    "Отправь SIGTERM работнику из pid. Дождись сохранения drained в файле status и завершения процесса.\nПример\nПо завершении в status записано drained. Работник больше не выполняет код, его PID может ненадолго остаться в состоянии Z.",
    "Сигнал передаёт просьбу остановиться. Завершение подтверждают отдельно. KILL не запускает обработчик.",
    "kill без опций отправляет TERM.",
    """p=$(cat pid)
kill -TERM "$p"
for i in {1..60}; do
  if grep -qx drained status 2>/dev/null && ! ps -p "$p" -o stat= | grep -q '^[^Z]'; then break; fi
  sleep .05
done
grep -qx drained status && ! ps -p "$p" -o stat= | grep -q '^[^Z]'""",
    """grep -qx drained status && ! ps -p "$(cat pid)" -o stat= | grep -q '^[^Z]' """,
    """cat > worker.py <<'END'
import signal
def finish(*_):
    with open('status','w') as f: f.write('drained')
    raise SystemExit
signal.signal(signal.SIGTERM,finish)
with open('worker.ready','w') as f: f.write('ready')
signal.pause()
END
nohup python3 worker.py </dev/null >/dev/null 2>&1 & echo $! > pid
for i in {1..60}; do test -s worker.ready && break; sleep .05; done
test -s worker.ready""",
)
task(
    "safe",
    "Необычные имена файлов",
    "Создай каталог bundle. Скопируй в него обычные файлы с расширением .log только из самого input. Сохрани имена и содержимое, включая пробелы и переводы строк в именах. Пропусти вложенные каталоги и файлы с другими расширениями.\nПример\ninput/a b.log → bundle/a b.log\nКаталог input/tmp.log и файл input/memo пропускаются. Перевод строки внутри имени сохраняется.",
    "Разбор вывода ls нарушает границы имён. find -exec передаёт их отдельными аргументами.",
    "Используй cp -t bundle с find -exec ... {} +.",
    "mkdir bundle\nfind input -maxdepth 1 -type f -name '*.log' -exec cp -t bundle -- {} +",
    "diff -r expected bundle",
    "mkdir input; touch 'input/a b.log' $'input/a\\nb.log' input/-n.log; cp -a input expected; touch input/memo; mkdir input/tmp.log",
)
task(
    "trace",
    "Одна трасса из двух источников",
    "Из api.log и jobs.log отбери строки по точному совпадению второго поля с r7. Объедини результаты в trace. Запиши полные исходные строки по возрастанию числового номера первого поля, без имён файлов.\nПример\nДля строк 12 r7 done, 1 r70 fail и 3 r7 start результат такой\n3 r7 start\n12 r7 done",
    "Частичное совпадение r7 с r70 исказит картину. Фильтруй точное значение поля.",
    "Используй awk с проверкой $2 и числовой sort.",
    """awk '$2=="r7"' api.log jobs.log | sort -n > trace""",
    r"""diff <(printf '1 r7 accepted\n4 r7 queued\n12 r7 done\n') trace""",
    r"""printf '1 r7 accepted\n2 r70 failed\n4 r7 queued\n' > api.log
printf '12 r7 done\n5 r8 done\n' > jobs.log""",
)

module(
    18,
    "Эксплуатация",
    "Docker в эксплуатации",
    "Отладь ограничения, метаданные, проверки здоровья и восстановление.",
    """В состоянии running основной процесс существует, но приложение ещё может загружать данные или ждать зависимость. HEALTHCHECK добавляет независимую проверку. В docker inspect сравни State.Status и State.Health.Status. У работающего контейнера проверка может показывать starting, healthy или unhealthy. Без настроенной проверки секция Health может отсутствовать.

Команда проверки запускается внутри контейнера. Для неё требуются программы из этого образа. Код 0 означает успех, 1 — неуспех. Интервал определяет частоту повторения, таймаут ограничивает длительность попытки, а число последовательных неудач влияет на смену состояния. Обычная политика перезапуска Docker реагирует на завершение процесса. Один статус unhealthy у продолжающего работать процесса не запускает restart. Политика on-failure:3 ограничивает число повторных запусков при ненулевом коде выхода.

Параметр --memory задаёт верхнюю границу использования оперативной памяти контейнером, а --pids-limit ограничивает число задач, учитываемых контроллером, в том числе потоков. Ограничение CPU способно увеличить задержку без завершения процесса. Сопоставь настройки HostConfig с фактическим потреблением. Код 137 совместим с принудительной остановкой через KILL. Для вывода о нехватке памяти нужны дополнительные данные, например State.OOMKilled и события хоста.

Тег можно переназначить другому образу. Уже созданный контейнер продолжит использовать исходную сборку. В docker inspect поле Config.Image показывает использованное при создании имя, Image — фактический идентификатор. Метки labels помогают сохранить номер выпуска или ревизию. При многоэтапной сборке проверь, что в финальный образ перенесён результат, а необходимые файлы доступны рабочему пользователю.

Для переноса содержимого между томами временно подключи исходный том только для чтения и новый для записи. Копируй всё дерево, включая скрытые файлы. Сверь набор путей и контрольные значения через отдельный контейнер с новым томом. До окончания проверки сохраняй исходный том. При активной записи в источник сначала определи способ получения согласованного снимка.""",
    (
        "docker run -d --name sample --read-only --tmpfs /tmp busybox:1.36 sleep 3600\ndocker exec sample touch /tmp/ok\ndocker inspect -f '{{.HostConfig.ReadonlyRootfs}}' sample\ndocker rm -f sample",
        "Слой доступен только на чтение, временный каталог остаётся доступен для записи. Удаляется только созданный пример.",
    ),
    "Исправит ли restart: always ситуацию, когда сервер завис, но процесс ещё работает?",
    "Нет. Для зависания нужен наблюдатель за состоянием и политика действий при потере живости.",
    "docker",
)


def dock(slug, name, goal, note, hint, flags, fmt, expected):
    task(
        slug,
        name,
        goal,
        note,
        hint,
        "docker run -d --name api " + flags + " busybox:1.36 sleep 3600",
        f"""set -eu
state=$(docker inspect --type container -f '{{{{.State.Status}}}}' api)
if [ "$state" != running ]; then
    docker inspect --type container -f 'api: {{{{.State.Status}}}}, код {{{{.State.ExitCode}}}}, OOM={{{{.State.OOMKilled}}}}, {{{{.State.Error}}}}' api
    exit 1
fi
test "$(docker inspect --type container -f '{{{{.Config.Image}}}} {{{{join .Config.Cmd " "}}}}' api)" = 'busybox:1.36 sleep 3600'
actual=$(docker inspect --type container -f '{fmt}' api)
if [ "$actual" != '{expected}' ]; then
    echo "api: ожидалось {expected}, получено $actual"
    exit 1
fi
docker exec api true""",
    )


dock(
    "limit",
    "Граница памяти",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Задай верхнюю границу памяти 64 МиБ. Ограничение относится к памяти контейнера. Значение swap отдельно не задаётся условием.\nПример\nВ HostConfig.Memory число байтов равно 64 × 1024 × 1024 = 67108864.",
    "В конфигурации лимит выражен в байтах. Сверяй фактическое значение после запуска.",
    "Используй --memory.",
    "--memory=64m",
    "{{.HostConfig.Memory}}",
    "67108864",
)
dock(
    "pids",
    "Лимит процессов",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Задай лимит в 40 задач ядра для группы процессов контейнера. Он включает потоки. Не подменяй его ограничением числа открытых файлов.\nПример\nПоле HostConfig.PidsLimit должно содержать 40.",
    "Этот лимит учитывает и потоки процессов. Для многопоточного приложения нужен запас.",
    "Ищи --pids-limit.",
    "--pids-limit=40",
    "{{.HostConfig.PidsLimit}}",
    "40",
)
dock(
    "readonly",
    "Запрет записи",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Включи режим только для чтения у всей корневой файловой системы контейнера. Не ограничивайся правами одного каталога.\nПример\nВ HostConfig.ReadonlyRootfs ожидается true.",
    "Запись в корневую файловую систему запрещена. Отдельно подключённые тома могут оставаться доступными для записи. Логи можно выводить в stdout.",
    "Используй --read-only.",
    "--read-only",
    "{{.HostConfig.ReadonlyRootfs}}",
    "true",
)
dock(
    "retry",
    "Повтор после сбоя",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Настрой автоматический перезапуск после выхода с ненулевым кодом. Разреши не больше трёх повторных попыток. При штатном выходе повтор не нужен.\nПример\nВ политике RestartPolicy ожидаются Name = on-failure и MaximumRetryCount = 3.",
    "Ограничение предотвращает бесконечный цикл повторов при неисправимой ошибке конфигурации.",
    "У on-failure число указывают после двоеточия.",
    "--restart=on-failure:3",
    "{{.HostConfig.RestartPolicy.Name}} {{.HostConfig.RestartPolicy.MaximumRetryCount}}",
    "on-failure 3",
)
dock(
    "label",
    "Метка выпуска",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. При создании контейнера добавь метку revision со значением build-47. Она должна быть видна в метаданных Docker без запуска команд внутри контейнера.\nПример\nВ Config.Labels по ключу revision читается build-47. Переменная окружения с тем же именем не заменяет метку.",
    "Метки доступны без открытия оболочки. Не помещай туда секреты.",
    "Передай --label ключ=значение.",
    "--label revision=build-47",
    '{{index .Config.Labels "revision"}}',
    "build-47",
)
task(
    "health",
    "Готовность по файлу",
    "Запусти api на busybox:1.36. Создай внутри него файл /tmp/ready и оставь процесс запущенным. Настрой HEALTHCHECK на существование этого файла каждую секунду. Дождись состояния healthy.\nПример\nСразу после запуска возможен starting. После успешной проверки State.Health.Status равен healthy, а интервал Config.Healthcheck.Interval равен 1s.",
    "Один и тот же маршрут может возвращать успешный ответ до готовности зависимостей. В этом примере готовность сигнализирует файл.",
    "Используй --health-cmd и --health-interval.",
    """docker run -d --name api --health-cmd='test -f /tmp/ready' --health-interval=1s busybox:1.36 sh -c 'touch /tmp/ready; exec sleep 3600'
sleep 3""",
    """docker exec api test -f /tmp/ready && test "$(docker inspect -f '{{.State.Health.Status}} {{.Config.Healthcheck.Interval}}' api)" = 'healthy 1s' && docker inspect -f '{{json .Config.Healthcheck.Test}}' api | grep -q /tmp/ready""",
)
task(
    "multi",
    "Два этапа сборки",
    "Собери release:1 из двух этапов busybox:1.36. На первом создай файлы /tool и /out, в /out запиши строку v3. Во второй этап перенеси только /out через COPY --from. Сохрани /lab/Dockerfile.\nПример\nВ контейнере из release:1 файл /out содержит v3. Путь /tool отсутствует.",
    "Каждый FROM начинает новый этап. Именованный этап упрощает перенос результата независимо от порядка.",
    "Применяй COPY --from=build.",
    """cat > Dockerfile <<'EOF'
FROM busybox:1.36 AS build
RUN touch /tool && echo v3 >/out
FROM busybox:1.36
COPY --from=build /out /out
EOF
docker build -t release:1 .""",
    """test "$(grep -ic '^FROM ' Dockerfile)" = 2 && grep -iq 'COPY --from=' Dockerfile && docker run --rm release:1 sh -c 'test ! -e /tool && grep -qx v3 /out'""",
)
task(
    "backup",
    "Миграция тома",
    "Через одноразовый контейнер скопируй всё содержимое тома old в корень нового тома restored. Сохрани как обычный файл data, так и скрытый .revision. Исходный том должен остаться без изменений.\nПример\nВ обоих томах data содержит ok, а .revision содержит v2. Дополнительной папки old внутри restored быть не должно.",
    "Перед копированием рабочих данных останови запись или используй согласованный снимок. В стенде том статичен.",
    "Подключи источник с :ro и скопируй /src/. в /dst/.",
    "docker run --rm -v old:/src:ro -v restored:/dst busybox:1.36 cp -a /src/. /dst/",
    """docker volume inspect restored >/dev/null && docker run --rm -v old:/a:ro -v restored:/b:ro busybox:1.36 sh -c 'grep -qx v2 /b/.revision && grep -qx ok /b/data && cmp /a/data /b/data && cmp /a/.revision /b/.revision'""",
    """docker run --rm -v old:/src busybox:1.36 sh -c 'echo ok > /src/data; echo v2 > /src/.revision'""",
)

task("entry","Изолированный контейнер",
    "Запусти контейнер locked из busybox:1.36 с командой sleep 3600. Отключи сеть через --network none, сделай корневую файловую систему только для чтения и подключи tmpfs в /tmp. Проверь, что внутри можно создать /tmp/ok, но нельзя создать /etc/blocked.\nПример\nHostConfig.NetworkMode = none, ReadonlyRootfs = true, запись в /tmp работает.",
    "tmpfs остаётся доступным для записи при read-only корне.",
    "Собери флаги --network none --read-only --tmpfs /tmp в docker run -d.",
    "docker run -d --name locked --network none --read-only --tmpfs /tmp busybox:1.36 sleep 3600",
    """set -eu
docker inspect locked | jq -e '.[0] | .Config.Image=="busybox:1.36" and .Path=="sleep" and .Args==["3600"]' || { echo 'Ожидается busybox:1.36 с командой sleep 3600'; exit 1; }
docker exec locked grep -q ' /tmp tmpfs ' /proc/mounts || { echo 'Проверь тип монтирования /tmp. Нужен tmpfs.'; exit 1; }
test "$(docker inspect -f '{{.HostConfig.NetworkMode}} {{.HostConfig.ReadonlyRootfs}} {{.State.Running}}' locked)" = 'none true true'
docker exec locked sh -c 'echo ok > /tmp/ok && test "$(cat /tmp/ok)" = ok'
if docker exec locked sh -c 'echo bad > /etc/blocked' 2>/dev/null; then echo 'Запись в /etc должна быть запрещена'; exit 1; fi""")

task("exam","Ограничения и метка",
    "Запусти контейнер worker из busybox:1.36 с командой sleep 3600. Установи политику перезапуска on-failure с максимумом 2 попытки, лимит памяти 64 МиБ, лимит pids 64 и метку release=7. Оставь контейнер работающим.\nПример\nRestartPolicy.Name = on-failure, MaximumRetryCount = 2, Memory = 67108864, PidsLimit = 64, Labels release = 7.",
    "Параметры задаются при создании контейнера.",
    "Используй --restart on-failure:2, --memory 64m, --pids-limit 64, --label release=7.",
    "docker run -d --name worker --restart on-failure:2 --memory 64m --pids-limit 64 --label release=7 busybox:1.36 sleep 3600",
    """set -eu
docker inspect worker | jq -e '.[0] | .Config.Image=="busybox:1.36" and .Path=="sleep" and .Args==["3600"]' || { echo 'Ожидается busybox:1.36 с командой sleep 3600'; exit 1; }
test "$(docker inspect -f '{{.State.Running}} {{.HostConfig.RestartPolicy.Name}} {{.HostConfig.RestartPolicy.MaximumRetryCount}}' worker)" = 'true on-failure 2'
test "$(docker inspect -f '{{.HostConfig.Memory}}' worker)" = 67108864
test "$(docker inspect -f '{{.HostConfig.PidsLimit}}' worker)" = 64
test "$(docker inspect -f '{{index .Config.Labels "release"}}' worker)" = 7""")
