from .spec import module, task, write

module(
    62,
    "Linux",
    "Выпуск сервиса в Linux",
    "Автоматизируй развёртывание без потери данных и диагностики.",
    """Размести разные версии приложения в отдельных каталогах. Подготовь новую символическую ссылку рядом с current и замени current через mv -Tf. Внутри одной файловой системы операция переименования меняет имя атомарно. Открытый ранее файл останется связан с прежним объектом. Если процесс отдельно открывает два пути через current, между открытиями возможна смена версии. Для согласованного чтения один раз определи каталог выпуска и работай относительно него.

Атомарная замена защищает отдельную операцию, но два процесса всё ещё могут одновременно готовить выпуск. Блокировка flock позволяет согласовать доступ участников, использующих один объект блокировки. Вариант -n немедленно сообщает о занятости. Удерживай блокировку в течение всей критической секции. У контейнеров с разными локальными файлами блокировки нет общего механизма взаимного исключения.

Проверяй ошибки каждого этапа подготовки. При включённом pipefail ошибка чтения не потеряется из-за успешной сортировки. Обрамляй переменные путей двойными кавычками и используй -- перед именами, которые могут начинаться с дефиса. Передавай значения в printf отдельными аргументами при постоянной строке формата. Очищай временные ресурсы через trap. После ошибки должны сохраниться и статус неуспеха, и прежняя рабочая версия.""",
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
    """Для расследования сохрани docker inspect и последние строки docker logs с временными отметками. В State находятся код выхода, время завершения и признак OOMKilled. Config содержит параметры запуска, HostConfig — ограничения, Mounts — фактические подключения. Сопоставь эти данные с исправным экземпляром. После удаления контейнера значительная часть сведений может оказаться недоступной.

Для локальной обработки файлов можно использовать --network none. Внутри останется петлевой интерфейс. Настройки подключай с :ro, а временные данные размещай в tmpfs. После остановки содержимое tmpfs исчезает. При --read-only корневая файловая система защищена от записи, но отдельно подключённые пути могут быть доступны на запись. Проверь и допустимый путь, и ожидаемый отказ в остальных каталогах.

У каждого открытого сокета или файла есть дескриптор процесса. При ошибке too many open files сравни использование с лимитом nofile. В --ulimit nofile=256:512 первое число задаёт действующий мягкий предел, второе — жёсткий. Это не число одновременных запросов. Один запрос может занимать клиентский сокет, соединение с базой и файл одновременно.

Для драйвера json-file параметры --log-opt max-size=2m и --log-opt max-file=4 ограничивают объём и число файлов журнала. Для пяти контейнеров ориентир составляет 5 × 2 × 4, около 40 МиБ. Старые сообщения при ротации исчезают. Если расследование требует более длинной истории, нужен отдельный сбор журналов. Сопоставь время события со сроком хранения до удаления экземпляра.

При запуске через ENTRYPOINT в форме массива приложение получает аргументы напрямую. В скрипте запуска exec может заменить оболочку самим сервисом, чтобы сигнал остановки пришёл нужному процессу. Параметр --stop-timeout задаёт число секунд до принудительной остановки. Если обработчик ждёт базу до 20 секунд, срок в 10 секунд может оборвать уже принятую работу. Сравни этот срок с внутренним дедлайном завершения сервиса.""",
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
        goal,
        note,
        hint,
        "docker run -d --name api " + flags + " busybox:1.36 sleep 3600",
        """test "$(docker inspect -f '{{.State.Running}} {{.Config.Image}} {{join .Config.Cmd " "}}' api)" = 'true busybox:1.36 sleep 3600' && """ + check,
    )


opt(
    "offline",
    "Без сети",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Выбери сетевой режим none, чтобы внутри остался только интерфейс loopback.\nПример\nВ HostConfig.NetworkMode ожидается none. Отключение публикации портов само по себе сеть не отключает.",
    "Статической обработке сеть может не требоваться.",
    "Выбери --network.",
    "--network none",
    "docker inspect -f '{{.HostConfig.NetworkMode}}' api | grep -qx none",
)
opt(
    "tmp",
    "Временные файлы",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Подключи к /scratch временную файловую систему tmpfs. Данные не должны сохраняться после остановки.\nПример\nВнутри контейнера в /proc/mounts напротив /scratch указан тип tmpfs.",
    "После остановки эти данные пропадут.",
    "Используй --tmpfs.",
    "--tmpfs /scratch",
    "docker exec api grep -q ' /scratch tmpfs ' /proc/mounts",
)
opt(
    "log",
    "Ротация вывода",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Выбери драйвер журнала json-file. Установи порог ротации max-size равным 5m и максимальное число файлов max-file равным 3.\nПример\nВ HostConfig.LogConfig видны драйвер json-file и обе настройки. Текущий файл входит в число трёх.",
    "Оцени верхнюю границу расхода места для всех реплик.",
    "Укажи --log-opt дважды.",
    "--log-driver json-file --log-opt max-size=5m --log-opt max-file=3",
    """docker inspect -f '{{.HostConfig.LogConfig.Type}} {{index .HostConfig.LogConfig.Config "max-size"}} {{index .HostConfig.LogConfig.Config "max-file"}}' api | grep -qx 'json-file 5m 3' """,
)
opt(
    "limit",
    "Дескрипторы",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Установи для открытых файлов процесса оба лимита nofile, мягкий и жёсткий, равными 512.\nПример\nВнутри api команды ulimit -Sn и ulimit -Hn должны обе вывести 512.",
    "Лимит учитывает также сокеты и журналы.",
    "Передай --ulimit.",
    "--ulimit nofile=512:512",
    """docker exec api sh -c 'test "$(ulimit -Sn)" = 512 && test "$(ulimit -Hn)" = 512' """,
)
opt(
    "grace",
    "Время на завершение",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. При создании задай время ожидания штатного завершения контейнера в 25 секунд. Оставь api работающим.\nПример\nВ Config.StopTimeout записано 25. Разовое указание таймаута при остановке не меняет эту настройку создания.",
    "Согласуй его со сроком завершения запросов.",
    "Используй --stop-timeout.",
    "--stop-timeout 25",
    "docker inspect -f '{{.Config.StopTimeout}}' api | grep -qx 25",
)
opt(
    "mount",
    "Неизменяемый том",
    "Запусти api в фоне из busybox:1.36 с командой sleep 3600. Подключи именованный том settings к /cfg только для чтения. Остальная корневая файловая система может оставаться доступной для записи.\nПример\nВ Mounts у тома settings ожидаются Destination = /cfg и RW = false.",
    "Права проверяются на границе подключения.",
    "Укажи :ro в -v.",
    "-v settings:/cfg:ro",
    """docker inspect -f '{{range .Mounts}}{{.Name}} {{.Destination}} {{.RW}}{{end}}' api | grep -qx 'settings /cfg false' """,
)
task(
    "exit",
    "След завершения",
    "Для завершённого api создай в /lab/report ровно две строки. В первой запиши числовой код завершения, во второй единственную строку журнала. Не удаляй контейнер.\nПример\nПри коде 3 и сообщении invalid port файл выглядел бы так\n3\ninvalid port",
    "Осмотри остановленный контейнер до удаления.",
    "Сопоставь inspect и logs.",
    "docker inspect -f '{{.State.ExitCode}}' api > report\ndocker logs api >> report",
    '''docker inspect api >/dev/null && test "$(cat report)" = "$(printf '42\\nbad config')"''',
    """docker run --name api busybox:1.36 sh -c 'echo bad config; exit 42' || test $? = 42""",
)
task(
    "args",
    "Контракт образа",
    "Собери local:1 из busybox:1.36. В Dockerfile укажи ENTRYPOINT в форме массива с единственным элементом echo. В CMD задай аргумент default. Переданный при запуске аргумент должен его заменить.\nПример\ndocker run --rm local:1 → default\ndocker run --rm local:1 custom → custom",
    "Аргументы run заменяют CMD.",
    "Отдели исполняемый файл от дефолта.",
    write("Dockerfile", 'FROM busybox:1.36\nENTRYPOINT ["echo"]\nCMD ["default"]')
    + "\ndocker build -t local:1 .",
    """test "$(docker run --rm local:1)" = default && test "$(docker run --rm local:1 custom)" = custom && docker image inspect -f '{{json .Config.Entrypoint}}' local:1 | grep -Fxq '["echo"]' """,
)
