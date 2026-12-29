from .spec import module, task, write

module(
    62,
    "Linux",
    "Выпуск сервиса в Linux",
    "Автоматизируй развёртывание без потери данных и диагностики.",
    """Представь выпуск в каталог, из которого работающий процесс читает настройки. Если писать прямо в рабочий файл, читатель может увидеть половину JSON. Подготовь временный файл рядом, проверь и замени имя через rename. В пределах одной файловой системы читатель увидит старую или новую версию. Уже открытый дескриптор продолжает указывать на прежний файл. Это же объясняет, почему после удаления большого журнала место не всегда освобождается.

Один путь не означает один процесс. Два запуска планировщика могут одновременно начать импорт. Для локального взаимодействия используй согласованную блокировку flock. Она защищает только от участников, которые тоже её берут. В контейнерах с отдельными файловыми системами такой файл не координирует разные реплики.

В Bash результат конвейера обычно задаёт последняя команда. Если чтение исходника упало, сортировка пустого потока может успешно завершиться. Включай pipefail и проверяй ожидаемые отказы отдельно. Не доверяй именам файлов, содержащим пробелы, переносы или начальный дефис. Передавай аргументы в кавычках и используй -- там, где он предусмотрен.""",
    (
        "set -e\npending=$(mktemp ./pending.XXXXXX)\ntrap 'rm -f -- \"$pending\"' EXIT\ncp -- next \"$pending\"\njq -e '(.port | type) == \"number\" and .port >= 1 and .port <= 65535 and (.port | floor) == .port' \"$pending\" >/dev/null\nmv -T -- \"$pending\" active.json",
        "Это пример для более строгого правила, где port — целое от 1 до 65535. В задании достаточно положительного числа, а файл назначения называется live. Проверяй именно временную копию. С jq -e ложный результат даёт ненулевой код, set -e останавливает сценарий до замены, а trap убирает временный файл. Для параллельных публикаций всё равно нужна координация.",
    ),
    "Гарантирует ли rename сохранность после отключения питания?",
    "Атомарная видимость и устойчивость к сбою различаются. Для требований к записи на диск учитывай fsync файла и каталога.",
    "linux",
)


def script(slug, name, goal, note, hint, answer, check, seed=":"):
    task(
        slug,
        name,
        goal + " Создай job.sh для запуска через bash job.sh из /lab.",
        note,
        hint,
        write("job.sh", answer),
        "test -f job.sh || exit 1\n" + check,
        seed,
    )


script(
    "publish",
    "Неудачный выпуск",
    "При валидном JSON с ненулевым положительным числовым port скопируй next в новый файл и атомарно замени live. Иначе верни ненулевой статус и сохрани live.",
    "Запись поверх файла изменит его и через жёсткую ссылку.",
    "jq -e и временная копия рядом.",
    """set -e
jq -e '(.port|type)=="number" and .port>0' next >/dev/null
cp next pending
mv -T pending live""",
    """set -e
echo old > live; rm -f previous; ln live previous
echo '{"port":0}' >next
if bash job.sh; then exit 1;fi
grep -qx old live
echo '{"port":80}' >next; bash job.sh; cmp next live; grep -qx old previous""",
)
script(
    "umask",
    "Закрытый файл",
    "Создай новый credentials с правами 600 и содержимым переменной TOKEN. Не выводи значение на экран.",
    "umask действует при создании.",
    "Используй umask 077 и printf.",
    'umask 077\nprintf "%s" "$TOKEN" > credentials',
    """rm -f credentials; TOKEN="a b" bash job.sh > screen 2>&1 && test ! -s screen && test "$(cat credentials)" = "a b" && test "$(stat -c %a credentials)" = 600""",
)
script(
    "pipe",
    "Ложный успех",
    "Отсортируй строки из имени файла в первом аргументе через cat и sort. При отсутствии файла заверши с ошибкой.",
    "Проверка охватывает как результат, так и статус конвейера.",
    "set -o pipefail",
    'set -o pipefail\ncat -- "$1" | sort',
    """printf "b\\na\\n" > "sample data"; ! bash job.sh missing && bash job.sh "sample data" | diff - <(printf "a\\nb\\n")""",
)
script(
    "lock",
    "Один импорт",
    "Добавляй строку run в events только при свободной блокировке guard. Если блокировка занята, немедленно выйди с кодом 9.",
    "Блокировка удерживается открытым дескриптором.",
    "flock -n -E 9 guard команда",
    """flock -n -E 9 guard sh -c 'echo run >> events' """,
    """rm -f events; rc=0; flock guard bash job.sh || rc=$?; test $rc = 9 && test ! -s events && bash job.sh && grep -qx run events""",
)
script(
    "names",
    "Необычные имена",
    "Скопируй все обычные файлы *.log из in в out без подкаталогов. Сохрани имена, в том числе скрытые.",
    "Разделение по пробелам ломает имена.",
    "find с -exec и cp -t.",
    """find in -maxdepth 1 -type f -name '*.log' -exec cp -t out -- {} +""",
    """rm -rf out; mkdir out; bash job.sh && cmp "in/a b.log" "out/a b.log" && cmp in/.x.log out/.x.log && test ! -e out/c.log && test ! -e out/tmp""",
    'mkdir -p in/sub out; touch "in/a b.log" in/.x.log in/sub/c.log in/tmp',
)
script(
    "trap",
    "Уборка после сбоя",
    "Создай work.tmp, вызови bash worker.sh, сохрани его код выхода и удали work.tmp при завершении.",
    "Сигнал SIGKILL обработать невозможно.",
    "trap на EXIT.",
    """trap 'rm -f work.tmp' EXIT
touch work.tmp
bash worker.sh""",
    """echo 'test -f work.tmp || exit 4; exit "$RC"' >worker.sh
for n in 0 7;do rc=0; RC=$n bash job.sh || rc=$?; test $rc = "$n" && test ! -e work.tmp || exit 1;done""",
)
script(
    "hash",
    "Целостность артефакта",
    "Проверь manifest формата sha256sum. Только при успехе скопируй build в release, иначе выйди с ошибкой.",
    "Сам manifest должен поступать из доверенного источника.",
    "sha256sum -c manifest.",
    "sha256sum -c manifest && cp build release",
    """rm -f release; echo v3 >build; sha256sum build >manifest; echo failed >build; ! bash job.sh && test ! -e release && echo v3 >build && bash job.sh && cmp build release""",
)
script(
    "env",
    "Обязательный параметр",
    "Если переменная REGION отсутствует или пустая, верни ненулевой статус. Иначе напечатай значение одной строкой, сохраняя пробелы.",
    "Дефолт для региона может направить данные в неверную среду.",
    "Проверь длину строки через test -n.",
    'test -n "$REGION" || exit 1\nprintf "%s\\n" "$REGION"',
    '''! env -u REGION bash job.sh && ! REGION="" bash job.sh && test "$(REGION="west  zone" bash job.sh)" = "west  zone"''',
)
module(
    63,
    "Docker",
    "Docker • выпуск и диагностика",
    "Проверь поведение образа, конфигурацию и доступность файлов внутри контейнера.",
    """Вчера контейнер api остановился. Сегодня его запускают вручную, и всё работает. Прежде чем пересоздавать экземпляр, сохрани его следы. В docker inspect раздел State описывает завершение, Config содержит команду и аргументы, HostConfig показывает ограничения запуска, Mounts перечисляет фактические подключения. Сопоставь время выхода с последними строками журнала. После удаления эти сведения уже могут быть недоступны.

Для статической обработки файлов иногда достаточно --network none. Внутри останется loopback, а внешний адрес станет недоступен. Настройки подключай отдельным томом в режиме :ro. Временный каталог можно разместить в tmpfs. После остановки его содержимое исчезнет. Это подходящее место для промежуточной распаковки, но плохое место для единственной копии отчёта.

Каждый открытый сокет или файл занимает дескриптор процесса. При ошибке too many open files сравни число открытых дескрипторов с лимитом nofile. В --ulimit nofile=256:512 первое число задаёт действующий мягкий предел, второе — жёсткий. Это не число одновременных клиентов. Если один запрос открывает ещё и соединение с базой, он может занять несколько дескрипторов.

Журнал stdout и stderr тоже занимает место. Драйвер json-file позволяет ограничить размер файла через --log-opt max-size=2m и число файлов через --log-opt max-file=4. Для пяти одинаковых копий ориентир составит 5 × 2 × 4, около 40 МиБ. Старые строки при ротации исчезнут. Если процесс уже остановился, exec не поможет. Его код и вывод всё ещё доступны через inspect и logs.

Проверь, что стартует первым. При ENTRYPOINT в форме JSON программа получает аргументы напрямую. Если её запускает скрипт, exec в последней строке может заменить оболочку самой программой. Тогда сигнал остановки получает приложение. Параметр --stop-timeout задаёт число секунд до принудительной остановки. Если обработчик ждёт базу до 20 секунд, срок в 10 секунд может оборвать уже принятую работу.""",
    (
        "docker run --name limit-demo --ulimit nofile=256:512 busybox:1.36 sh -c 'ulimit -Sn && ulimit -Hn'\ndocker logs limit-demo\ndocker rm limit-demo",
        "Оболочка напечатает 256 и 512. Когда она завершится, logs покажет те же числа. Так можно проверить настройки изнутри процесса и сохранить наблюдение после его остановки.",
    ),
    "Почему файл из образа исчез после подключения тома?",
    "Проверь точку монтирования. Просмотри образ в отдельном контейнере без подключения.",
    "docker",
)


def opt(slug, title, goal, note, hint, flags, check):
    task(
        slug,
        title,
        "Запусти фоновый api из busybox:1.36 с командой sleep 3600. " + goal,
        note,
        hint,
        "docker run -d --name api " + flags + " busybox:1.36 sleep 3600",
        "test \"$(docker inspect -f '{{.State.Running}}' api)\" = true && " + check,
    )


opt(
    "offline",
    "Без сети",
    "Оставь только loopback через режим none.",
    "Статической обработке сеть может не требоваться.",
    "Выбери --network.",
    "--network none",
    "docker inspect -f '{{.HostConfig.NetworkMode}}' api | grep -qx none",
)
opt(
    "tmp",
    "Временные файлы",
    "Смонтируй tmpfs на /scratch.",
    "После остановки эти данные пропадут.",
    "Используй --tmpfs.",
    "--tmpfs /scratch",
    "docker exec api grep -q ' /scratch tmpfs ' /proc/mounts",
)
opt(
    "log",
    "Ротация вывода",
    "Используй json-file с max-size=5m и max-file=3.",
    "Оцени верхнюю границу расхода места для всех реплик.",
    "Укажи --log-opt дважды.",
    "--log-driver json-file --log-opt max-size=5m --log-opt max-file=3",
    """docker inspect -f '{{.HostConfig.LogConfig.Type}} {{index .HostConfig.LogConfig.Config "max-size"}} {{index .HostConfig.LogConfig.Config "max-file"}}' api | grep -qx 'json-file 5m 3' """,
)
opt(
    "limit",
    "Дескрипторы",
    "Установи soft и hard nofile равными 512.",
    "Лимит учитывает также сокеты и журналы.",
    "Передай --ulimit.",
    "--ulimit nofile=512:512",
    """docker exec api sh -c 'test "$(ulimit -Sn)" = 512 && test "$(ulimit -Hn)" = 512' """,
)
opt(
    "grace",
    "Время на завершение",
    "Задай таймаут остановки 25 секунд.",
    "Согласуй его со сроком завершения запросов.",
    "Используй --stop-timeout.",
    "--stop-timeout 25",
    "docker inspect -f '{{.Config.StopTimeout}}' api | grep -qx 25",
)
opt(
    "mount",
    "Неизменяемый том",
    "Подключи именованный том settings к /cfg только для чтения.",
    "Права проверяются на границе подключения.",
    "Укажи :ro в -v.",
    "-v settings:/cfg:ro",
    """docker inspect -f '{{range .Mounts}}{{.Name}} {{.Destination}} {{.RW}}{{end}}' api | grep -qx 'settings /cfg false' """,
)
task(
    "exit",
    "След завершения",
    "Сохрани в report сначала код выхода завершённого api, затем его единственную строку вывода. Контейнер сохрани.",
    "Осмотри остановленный контейнер до удаления.",
    "Сопоставь inspect и logs.",
    "docker inspect -f '{{.State.ExitCode}}' api > report\ndocker logs api >> report",
    '''docker inspect api >/dev/null && test "$(cat report)" = "$(printf '42\\nbad config')"''',
    """docker run --name api busybox:1.36 sh -c 'echo bad config; exit 42' || test $? = 42""",
)
task(
    "args",
    "Контракт образа",
    "Собери local:1 из busybox:1.36 с ENTRYPOINT в JSON для echo и аргументом CMD default. При передаче аргумента custom должен выводиться только custom.",
    "Аргументы run заменяют CMD.",
    "Отдели исполняемый файл от дефолта.",
    write("Dockerfile", 'FROM busybox:1.36\nENTRYPOINT ["echo"]\nCMD ["default"]')
    + "\ndocker build -t local:1 .",
    """test "$(docker run --rm local:1)" = default && test "$(docker run --rm local:1 custom)" = custom && docker image inspect -f '{{json .Config.Entrypoint}}' local:1 | grep -Fxq '["echo"]' """,
)
