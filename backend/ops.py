from .spec import module, task

module(
    17,
    "Эксплуатация",
    "Linux для сервисов",
    "Диагностика процесса, лимитов, сигналов и потери логов.",
    """
У работающего сервиса есть процесс, дерево потомков и набор открытых дескрипторов. В /proc/PID/fd числа 0, 1, 2 обычно ведут на ввод, вывод и ошибки. Переименование файла не переключает уже открытый дескриптор. Если после ротации журнал пуст, проверь, куда процесс продолжает писать. Даже после удаления последнего имени процесс может продолжать запись. Пока файл открыт, место на диске остаётся занято.

Ограничение на число открытых файлов действует для процесса. В /proc/PID/limits видны мягкая и жёсткая границы. Увеличение лимита способно отсрочить аварию, но при утечке нужно закрывать файлы и соединения, например через with в Python. Для диагностики сравни несколько снимков при одинаковой нагрузке. Память процесса и лимит контейнера тоже разные величины.

Любой внешний вызов может зависнуть. Установи срок ожидания, сохраняй код выхода, разделяй нормальную остановку и аварию. На TERM серверу нужно прекратить приём работы, дождаться текущих запросов в пределах бюджета и закрыть ресурсы. Оболочка-обёртка может мешать доставке сигнала. В конце скрипта запуска exec заменяет оболочку процессом сервиса.

При появлении ошибки проверь время и источник. Для сопоставления журналов используй UTC и идентификатор запроса. Для измерения длительности внутри процесса подходят монотонные часы. В контейнере нет полноценного systemd. Здесь ты исследуешь запущенные процессы напрямую.
""",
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
    "Процесс из pid держит журнал на дескрипторе 7. Запиши текущий абсолютный путь в target.",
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
    "Запиши в soft только мягкий лимит открытых файлов процесса из pid.",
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
    "Создай файл probe для bash probe COMMAND [ARGS...]. Передай аргументы без потерь, прерви процесс через секунду с кодом 124. Для быстрого вызова верни исходный код.",
    "GNU timeout возвращает 124 при превышении времени с обычной обработкой TERM. Коды приложения нужны для решений CI.",
    'Передай все параметры как "$@".',
    """echo 'timeout 1s "$@"' > probe""",
    """test "$(bash probe printf '%s' 'a b')" = 'a b' && (bash probe false; test $? = 1) && (bash probe sleep 2; test $? = 124)""",
)
task(
    "rotate",
    "Ротация без потери записей",
    "Перемести access.log в access.log.1. Создай пустой access.log с правами 640 и сохрани содержимое старого файла.",
    "Работающий процесс после такой операции может нуждаться в отдельном сигнале переоткрытия. Здесь писатель остановлен.",
    "install может создать файл из /dev/null с заданными правами.",
    "mv access.log access.log.1\ninstall -m 640 /dev/null access.log",
    'grep -qx request-9 access.log.1 && test ! -s access.log && test "$(stat -c %a access.log)" = 640',
    "echo request-9 > access.log",
)
task(
    "utc",
    "Время инцидента",
    "В timestamp лежит ISO 8601 со смещением. Запиши в utc время в виде YYYY-MM-DDTHH:MM:SSZ с переводом в UTC.",
    "Дата меняется при переходе через полночь. Ручное вычитание часов часто даёт ошибку на границе месяца.",
    "GNU date принимает -u -d и строку формата.",
    """date -u -d "$(cat timestamp)" +%FT%TZ > utc""",
    "grep -qx 2026-03-31T22:15:00Z utc",
    "echo '2026-04-01T01:15:00+03:00' > timestamp",
)
task(
    "term",
    "Мягкая остановка",
    "Отправь SIGTERM работнику из pid. Дождись сохранения drained в файле status и завершения процесса.",
    "Сигнал передаёт просьбу остановиться. Завершение подтверждают отдельно. KILL не запускает обработчик.",
    "kill без опций отправляет TERM.",
    'kill -TERM "$(cat pid)"\nsleep .2',
    """grep -qx drained status && ! ps -p "$(cat pid)" -o stat= | grep -q '^[^Z]' """,
    """cat > worker.py <<'END'
import signal
def finish(*_):
    with open('status','w') as f: f.write('drained')
    raise SystemExit
signal.signal(signal.SIGTERM,finish)
signal.pause()
END
nohup python3 worker.py </dev/null >/dev/null 2>&1 & echo $! > pid
sleep .25""",
)
task(
    "safe",
    "Необычные имена файлов",
    "Скопируй все обычные файлы .log на верхнем уровне input в bundle. Сохрани имена с пробелами и переводами строк. Не переноси другие типы.",
    "Разбор вывода ls нарушает границы имён. find -exec передаёт их отдельными аргументами.",
    "Используй cp -t bundle с find -exec ... {} +.",
    "mkdir bundle\nfind input -maxdepth 1 -type f -name '*.log' -exec cp -t bundle -- {} +",
    "diff -r expected bundle",
    "mkdir input; touch 'input/a b.log' $'input/a\\nb.log' input/-n.log; cp -a input expected; touch input/memo; mkdir input/tmp.log",
)
task(
    "trace",
    "Одна трасса из двух источников",
    "В api.log и jobs.log каждая строка начинается с номера события и ID запроса. Собери полные строки для ID r7 в trace по возрастанию номера.",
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
    """
При публикации сервиса важны три независимых состояния. Процесс может быть запущен, отвечать на проверку живости и при этом ещё не быть готовым к трафику. Docker HEALTHCHECK запускает команду внутри контейнера. Её статус доступен через docker inspect. Неудачный healthcheck сам по себе не перезапускает контейнер. Политика restart реагирует на завершение процесса.

Задай процессу разумный бюджет памяти и CPU. При ограничении CPU приложение может отвечать медленнее. При нехватке памяти возможна остановка процесса ядром. Код 137 означает завершение через SIGKILL при обычном отображении сигналов, но сам по себе не доказывает OOM. Изучи State.OOMKilled и метрики. Изменяемые временные файлы выделяй явно через tmpfs, основной слой можно оставить только для чтения.

В CI собирай артефакт один раз, тестируй конкретную сборку и сохраняй идентификатор версии. Тег можно переназначить. Метка ревизии помогает связать образ с коммитом. Многоэтапная сборка позволяет скопировать только необходимые результаты и не тащить инструменты сборки в финал.

В этом модуле все примеры работают с локальным busybox:1.36 во вложенном движке. Интернет отключён. Для долгоживущего процесса используй sleep 3600. Время остановки разных служб выбирай с учётом обработки текущих запросов.
""",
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
        goal + " Имя api, образ busybox:1.36, команда sleep 3600.",
        note,
        hint,
        "docker run -d --name api " + flags + " busybox:1.36 sleep 3600",
        f"""docker exec api true && test "$(docker inspect -f '{fmt}' api)" = '{expected}'""",
    )


dock(
    "limit",
    "Граница памяти",
    "Запусти контейнер с лимитом 64 МиБ.",
    "В конфигурации лимит выражен в байтах. Сверяй фактическое значение после запуска.",
    "Используй --memory.",
    "--memory=64m",
    "{{.HostConfig.Memory}}",
    "67108864",
)
dock(
    "pids",
    "Лимит процессов",
    "Ограничь число процессов значением 40.",
    "Этот лимит учитывает и потоки процессов. Для многопоточного приложения нужен запас.",
    "Ищи --pids-limit.",
    "--pids-limit=40",
    "{{.HostConfig.PidsLimit}}",
    "40",
)
dock(
    "readonly",
    "Запрет записи",
    "Запусти с файловой системой только для чтения.",
    "При таком запуске запись файлов в слой образа завершится ошибкой. Логи можно выводить в stdout.",
    "Используй --read-only.",
    "--read-only",
    "{{.HostConfig.ReadonlyRootfs}}",
    "true",
)
dock(
    "retry",
    "Повтор после сбоя",
    "Настрой рестарт при ошибке с максимум тремя повторами.",
    "Ограничение предотвращает бесконечный цикл повторов при неисправимой ошибке конфигурации.",
    "У on-failure число указывают после двоеточия.",
    "--restart=on-failure:3",
    "{{.HostConfig.RestartPolicy.Name}} {{.HostConfig.RestartPolicy.MaximumRetryCount}}",
    "on-failure 3",
)
dock(
    "label",
    "Метка выпуска",
    "Укажи метку revision со значением build-47.",
    "Метки доступны без открытия оболочки. Не помещай туда секреты.",
    "Передай --label ключ=значение.",
    "--label revision=build-47",
    '{{index .Config.Labels "revision"}}',
    "build-47",
)
task(
    "health",
    "Живость приложения",
    "Подними api на busybox:1.36, создай /tmp/ready внутри него и настрой healthcheck на существование файла с интервалом 1 с. Дождись healthy.",
    "Один и тот же маршрут может возвращать успешный ответ до готовности зависимостей. В этом примере готовность сигнализирует файл.",
    "Используй --health-cmd и --health-interval.",
    """docker run -d --name api --health-cmd='test -f /tmp/ready' --health-interval=1s busybox:1.36 sh -c 'touch /tmp/ready; exec sleep 3600'
sleep 3""",
    """docker exec api test -f /tmp/ready && test "$(docker inspect -f '{{.State.Health.Status}} {{.Config.Healthcheck.Interval}}' api)" = 'healthy 1s' && docker inspect -f '{{json .Config.Healthcheck.Test}}' api | grep -q /tmp/ready""",
)
task(
    "multi",
    "Два этапа сборки",
    "Собери release:1 в два этапа из busybox:1.36. На первом создай /out и /tool, в финал перенеси только /out с текстом v3. Оставь Dockerfile.",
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
    "Перенеси /data из тома old в новый именованный том restored через одноразовый контейнер. Сохрани скрытые файлы и исходный том.",
    "Перед копированием рабочих данных останови запись или используй согласованный снимок. В стенде том статичен.",
    "Подключи источник с :ro и скопируй /src/. в /dst/.",
    "docker run --rm -v old:/src:ro -v restored:/dst busybox:1.36 cp -a /src/. /dst/",
    """docker volume inspect restored >/dev/null && docker run --rm -v old:/a:ro -v restored:/b:ro busybox:1.36 sh -c 'grep -qx v2 /b/.revision && grep -qx ok /b/data && cmp /a/data /b/data && cmp /a/.revision /b/.revision'""",
    """docker run --rm -v old:/src busybox:1.36 sh -c 'echo ok > /src/data; echo v2 > /src/.revision'""",
)
