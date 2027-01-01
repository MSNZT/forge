"""Small work situations using real Git, local HTTP and the Compose parser."""
from .spec import module, task, write

module(80, "Git", "Две ветки, один файл",
       "Разреши конфликт и сохрани намерения обеих сторон.",
       """При слиянии веток Git сопоставляет три снимка. Базой служит общий предок, две остальные версии принадлежат текущей и присоединяемой веткам. Если изменение внесла только одна сторона, Git обычно применит его автоматически. В лаборатории обе стороны изменили одну строку app.conf. Одна правка увеличивает число обработчиков, другая включает журналирование. Для правильного результата нужны оба изменения.

В первых заданиях слияние ещё не началось. Команда git merge-base main feature выдаст идентификатор общего предка. Через git show feature:app.conf можно посмотреть содержимое файла без переключения ветки. Сравнение git diff main feature показывает разницу конечных снимков. В git diff main...feature левая сторона заменяется общим предком. Так можно выделить вклад feature относительно исходной версии.

При остановке обычного merge индекс может содержать три записи для одного пути. git show :1:app.conf читает базу, :2: — нашу версию, :3: — присоединяемую. В рабочем файле границы вариантов обозначены строками из знаков <, = и >. Собери корректное содержимое и убери маркеры. Команда git add app.conf запишет выбранный результат вместо конфликтующих записей. Она не проверяет работоспособность конфигурации.

Убедись через git status, что не осталось неразрешённых путей. Проверь подготовленный снимок через git diff --cached, затем заверши слияние с помощью git commit. Чтобы отказаться от незавершённого слияния, используй git merge --abort. Перед началом работы сохрани собственные незавершённые правки отдельно. Если рабочее дерево уже было изменено до слияния, восстановить его прежнее состояние удаётся не всегда.""",
       ("git log --oneline --graph --all\ngit diff main...feature -- app.conf",
        "Три точки сравнивают общего предка с feature. Так видно, что добавил автор ветки."),
       "Почему нельзя просто взять файл целиком из feature?",
       "В нём нет изменения количества обработчиков из main.", "linux",
       """git init -q -b main
git config user.name Student
git config user.email student@example.test
echo 'workers=1 log=off' > app.conf
git add app.conf && git commit -qm base
git switch -qc feature
echo 'workers=1 log=on' > app.conf && git commit -qam logging
git switch -q main
echo 'workers=4 log=off' > app.conf && git commit -qam capacity
git tag before""")
conflict = "git merge --no-edit feature || test -f .git/MERGE_HEAD"
task("base","Общий предок","Не переключаясь с main, найди ближайшего общего предка main и feature. Запиши в base.id только полный идентификатор этого коммита одной строкой. Историю и app.conf оставь без изменений.\nПример\nОбщая история A, затем независимые B и C → в base.id полный хеш A",
     "Здесь две ветки расходятся после одного коммита.","Посмотри git merge-base.",
     "git merge-base main feature > base.id",'test "$(git branch --show-current)" = main && test "$(git rev-parse HEAD)" = "$(git rev-parse before)" && git diff --quiet HEAD -- app.conf && git diff --cached --quiet && test "$(cat base.id)" = "$(git merge-base before feature)"')
task("review","Изменения коллеги","Сохрани точную копию app.conf из вершины feature в новый файл incoming. Останься на main. Не меняй её app.conf и индекс, не начинай слияние.\nПример\nincoming → workers=1 log=on\napp.conf → workers=4 log=off",
     "Git умеет читать файл в другой ревизии без переключения веток.","Укажи ветку и путь через двоеточие.",
     "git show feature:app.conf > incoming",
     'test "$(git branch --show-current)" = main && test "$(git rev-parse HEAD)" = "$(git rev-parse before)" && git diff --cached --quiet && git diff --quiet before -- app.conf && git show feature:app.conf | cmp - incoming')
task("abort","Отмена незавершённого слияния","Слияние feature в main остановлено из-за конфликта. Отмени начатое слияние целиком. Верни main к коммиту с меткой before, без новых коммитов и локальных изменений.\nПример\napp.conf → workers=4 log=off\ngit status → чистая main, слияние не выполняется",
     "Не удаляй каталог .git, в нём хранится история.","У merge есть параметр --abort.",
     "git merge --abort",
     'test "$(git branch --show-current)" = main && test ! -f .git/MERGE_HEAD && test "$(git rev-parse HEAD)" = "$(git rev-parse before)" && test -z "$(git status --porcelain)"',conflict)
task("merge","Сохранить обе правки","Заверши уже начатое слияние feature в main. В app.conf объедини число обработчиков из main и включённый журнал из feature в одну строку. Создай коммит слияния и оставь дерево чистым.\nПример\napp.conf → workers=4 log=on\nРодители коммита по порядку → before, feature",
     "У коммита слияния здесь два родителя.","Исправь файл, добавь в индекс, затем создай коммит.",
     "echo 'workers=4 log=on' > app.conf\ngit add app.conf\ngit commit -m combine",
     """test "$(git branch --show-current)" = main && test -z "$(git status --porcelain)" &&
test "$(git show -s --format=%P HEAD)" = "$(git rev-parse before) $(git rev-parse feature)" &&
test "$(git show HEAD:app.conf)" = 'workers=4 log=on'""",conflict)

module(81, "Сети", "Куда попал запрос",
       "Различай адрес, порт, имя сайта и ответ приложения.",
       """Доменное имя позволяет обращаться к сервису по стабильному имени, даже когда его адрес меняется. Чтобы открыть соединение, клиенту нужен IP. Система разрешения имён находит один или несколько адресов, затем клиент выбирает адрес для подключения. Несколько имён могут указывать на один и тот же IP.

После подключения к общему порту серверу нужно определить, какой сайт запросили. В HTTP/1.1 для этого служит заголовок Host. В лаборатории один процесс на 127.0.0.1:8080 выбирает обработчик по паре из имени и пути. Через --resolve имя:порт:адрес можно указать curl адрес подключения и оставить имя сайта в URL. Изменение только заголовка через -H не решает проблему неизвестного имени в URL.

Выполни tail -n 5 http.log. У сервера каждая учебная запись содержит имя сайта, путь и статус. Если видишь 404, проверь оба первых поля. При 503 сервер получил запрос и сообщает о временной недоступности. При закрытом порте у этого процесса вообще не появится новая строка. Запись от проверки готовности могла остаться при запуске, сравнивай именно последние запросы.

Для диагностики важно сохранить и тело, и статус, даже при 503. В этом случае -f помешает прочитать ответ. Для допуска к выпуску требование строже. Сначала убедись, что curl завершил передачу, затем сравни статус с ожидаемым 200. Флаг -f сам по себе пропустит, например, перенаправление 302. В Bash при вызове bash probe.sh URL первый аргумент доступен как "$1". Сохрани кавычки, иначе параметры URL могут исказиться.""",
       ("curl -i --resolve api.test:8080:127.0.0.1 http://api.test:8080/health",
        "Ключ -i показывает заголовки вместе с телом. Сравни с запросом по IP без имени."),
       "У сервиса 503. Есть ли смысл начинать с поиска закрытого порта?",
       "Сервер уже ответил по HTTP. Уточни, кто вернул 503 и какие зависимости ему нужны.", "linux",
       write("sites.py",'''from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        site = self.headers.get("Host", "").split(":")[0]
        code, body = {
          ("api.test","/health"):(200,"ready"),
          ("api.test","/empty"):(204,""),
          ("api.test","/orders"):(503,"busy"),
          ("admin.test","/health"):(200,"admin-ready"),
        }.get((site,self.path),(404,"missing"))
        print(site, self.path, code, flush=True)
        self.send_response(code)
        self.send_header("X-Site", site)
        self.end_headers()
        if code != 204: self.wfile.write((body+"\\n").encode())
HTTPServer(("127.0.0.1",8080), Handler).serve_forever()''')+"""
nohup python3 sites.py </dev/null >http.log 2>&1 &
for n in {1..40}; do curl -sS http://127.0.0.1:8080/startup >/dev/null && break; sleep .1; done
curl -sS http://127.0.0.1:8080/startup >/dev/null""")
for slug,title,site,path,target,opts,expected in [
    ("api","Проверка API","api","health","api.txt","-sS","ready"),
    ("admin","Соседний сайт","admin","health","admin.txt","-sS","admin-ready"),
    ("status","Отказ приложения","api","orders","code","-sS -o /dev/null -w '%{http_code}'","503")]:
    task(slug,title,{
        "api": "Выполни GET http://api.test:8080/health через 127.0.0.1. Сохрани имя сайта в запросе. Запиши только тело ответа в /lab/api.txt.\nПример\nHost: api.test:8080 → ready",
        "admin": "Выполни GET http://admin.test:8080/health через 127.0.0.1. Сохрани только тело в /lab/admin.txt. На этом же порту есть второй сайт, проверь имя в журнале http.log.\nПример\nHost: admin.test:8080 → admin-ready",
        "status": "Выполни GET http://api.test:8080/orders через 127.0.0.1 с именем сайта api.test. В /lab/code сохрани только три цифры статуса HTTP, даже если сервер сообщил об ошибке.\nПример\nHTTP 503 с телом busy → 503",
    }[slug],
         "Имя сайта нужно передать в Host.","Используй --resolve. Код ответа доступен через -w '%{http_code}'.",
         f"curl {opts} --resolve {site}.test:8080:127.0.0.1 http://{site}.test:8080/{path} > {target}",
         f"""test "$(cat {target})" = '{expected}' && grep -Fxq '{site}.test /{path} {200 if path=="health" else 503}' http.log""")
task("probe","Проверка перед выпуском","Создай /lab/probe.sh. Вызов bash probe.sh URL должен обращаться к URL из первого аргумента. Для api.test и admin.test на порту 8080 используй адрес 127.0.0.1. Заверши скрипт с кодом 0 только при полной передаче с HTTP 200. Другие статусы и недоступный порт означают ненулевой код.\nПример\nhttp://admin.test:8080/health → 200 → успех\nhttp://api.test:8080/empty → 204 → отказ\nhttp://api.test:8080/orders → 503 → отказ",
     "Скрипт будет вызван с разными адресами.","curl принимает несколько --resolve. Сравни код из -w с 200.",
     write("probe.sh", '''status=$(curl -sS --max-time 2 --resolve api.test:8080:127.0.0.1 --resolve admin.test:8080:127.0.0.1 -o /dev/null -w '%{http_code}' "$1") || exit 1
test "$status" = 200'''),
     """test -s probe.sh && bash probe.sh http://api.test:8080/health &&
bash probe.sh http://admin.test:8080/health && ! bash probe.sh http://api.test:8080/orders &&
! bash probe.sh http://api.test:8080/empty && ! bash probe.sh http://admin.test:8080/missing && ! bash probe.sh http://127.0.0.1:8081/health""")

task("entry", "Один путь на двух сайтах",
     "На 127.0.0.1:8080 запроси GET /orders для api.test и admin.test. В orders.codes запиши по одному HTTP-коду на строку. Сначала API, затем административный сайт. Тело не сохраняй.",
     "Сравни виртуальные узлы.", "Один порт может обслуживать разные сайты.",
     r"""for host in api.test admin.test; do
  curl -sS --resolve "$host:8080:127.0.0.1" -o /dev/null -w '%{http_code}\n' "http://$host:8080/orders"
done > orders.codes""",
     r"""set -eu
printf '503\n404\n' | cmp - orders.codes
grep -Fxq 'api.test /orders 503' http.log
grep -Fxq 'admin.test /orders 404' http.log""")
task("exam", "Кто ответил на запрос",
     "В файле identify.sh реализуй вызов bash identify.sh ИМЯ ПУТЬ. Отправь GET на указанный сайт через 127.0.0.1:8080. В ответе напечатай HTTP-код, пробел и тело одной строкой. Даже при 404 и 503 заверши с нулём. Путь начинается с /, например /health.",
     "Проверка меняет и имя, и путь.", "Сохрани тело отдельно от кода.",
     write("identify.sh", """tmp=$(mktemp) || exit 1
trap 'rm -f "$tmp"' EXIT
code=$(curl -sS --max-time 2 --resolve "$1:8080:127.0.0.1" -o "$tmp" -w '%{http_code}' "http://$1:8080$2") || exit 1
printf '%s ' "$code"
cat "$tmp" """),
     """set -eu
check_site(){
  bash identify.sh "$1" "$2" >/tmp/identity
  test "$(cat /tmp/identity)" = "$3 $4"
  grep -Fxq "$1 $2 $3" http.log
}
check_site admin.test /health 200 admin-ready
check_site api.test /health 200 ready
check_site api.test /orders 503 busy
check_site admin.test /orders 404 missing
check_site api.test /other 404 missing""")

module(82,"Docker","YAML для Compose","Прочитай конфигурацию сервиса и проверь её до запуска.",
       """YAML описывает вложенные значения с помощью отступов. В Compose ключ services содержит словарь сервисов. Под ним располагаются имена, например api и worker. Внутри конкретного сервиса указывают image, command и другие параметры. Для отступов используй пробелы. Если сместить environment влево на уровень api, изменится структура документа и Compose попытается прочитать это имя как ещё один сервис.

В записи command: ["sleep", "60"] два элемента списка образуют имя программы и один аргумент. Поле environment можно представить как словарь имён и значений. Значения переменных окружения передаются процессу как строки. Если флаг должен содержать текст "false", поставь кавычки, чтобы YAML не разобрал его как логическое значение. Параметр read_only, напротив, ожидает логическое значение.

У каждого сервиса собственная конфигурация. Если у api указано read_only: true, это не изменит поведение worker. Профиль позволяет включать необязательные компоненты. При обычном запуске сервис без profiles активен, а для профиля debug можно передать docker compose --profile debug up -d. Просмотри список сервисов с тем же набором параметров, который будешь использовать для запуска.

В выражении busybox:${VER:-1.36} Compose выбирает 1.36, если VER отсутствует или пуста. Форма ${VER:?задай VER} требует непустое значение. Команда VER=1.35 docker compose config --images покажет результат подстановки без скачивания образа. Подстановка в YAML и передача переменной в окружение контейнера — две отдельные операции. С помощью docker compose config -q можно проверить модель до запуска. Вывод полной конфигурации может содержать секреты.""",
       ('services:\n  api:\n    image: busybox:1.36\n    command: ["sleep", "60"]\n    environment:\n      REGION: "west"',
        "REGION относится к api. Если сдвинуть environment на уровень api, Compose воспримет его как имя второго сервиса."),
       "Гарантирует ли корректный YAML запуск приложения?",
       "Нет. Нужно проверить схему Compose, доступность образа и фактическую работу процесса.",
       "docker", write("compose.yaml","services:\n  api:\n    image: busybox:1.36\n    command: [sleep, '60']"))
for slug,title,goal,extra,check in [
    ("env","Строка или флаг","В compose.yaml сохрани команду api и добавь в окружение сервиса DEBUG со строковым значением false. Проверь итоговую модель Compose. Контейнер запускать не требуется.\nПример\nВ нормализованном JSON в environment нужна пара \"DEBUG\":\"false\".",'    environment:\n      DEBUG: "false"',"""docker compose config --format json | tr -d '[:space:]' | grep -Fq '"DEBUG":"false"' """),
    ("service","Профиль отладки","Сохрани api с его исходной командой в compose.yaml. Добавь сервис worker на busybox:1.36 с командой sleep 120 только в профиль debug. Запусти оба сервиса с включённым профилем.\nПример\nБез профиля список сервисов содержит только api. С профилем debug видны api и worker.",'  worker:\n    profiles: [debug]\n    image: busybox:1.36\n    command: ["sleep", "120"]',"""test "$(docker compose config --services)" = api && docker compose --profile debug config --services | grep -qx worker && test "$(docker inspect -f '{{.Config.Image}} {{.Path}} {{join .Args " "}}' "$(docker compose --profile debug ps -q worker)")" = 'busybox:1.36 sleep 120' && test -n "$(docker compose ps -q api)" """),
    ("readonly","Файлы образа","В compose.yaml сохрани команду api и включи для него корневую файловую систему только для чтения. Запусти сервис с новой конфигурацией.\nПример\nУ контейнера api значение HostConfig.ReadonlyRootfs должно быть true.",'    read_only: true',"""test "$(docker inspect -f '{{.HostConfig.ReadonlyRootfs}}' "$(docker compose ps -q api)")" = true"""),
    ("verify","Версия по умолчанию","В compose.yaml сохрани команду api. Подставляй тег busybox из переменной TAG. Если она не задана или пуста, используй 1.36. Не запускай контейнеры, проверь только модель Compose.\nПример\nTAG=1.35 → busybox:1.35\nTAG без значения → busybox:1.36",'    image: busybox:${TAG:-1.36}',
     'test "$(TAG=1.35 docker compose config --images)" = busybox:1.35 && '
     'test "$(TAG= docker compose config --images)" = busybox:1.36 && '
     'test -z "$(docker compose ps -aq)"')]:
    config = "services:\n  api:\n" + ("" if slug=="verify" else "    image: busybox:1.36\n") + '    command: ["sleep", "60"]\n' + extra
    task(slug,title,goal,
         "Для отступов используй только пробелы.",
         {"env":"Добавь environment под api.","service":"У worker укажи profiles: [debug]. Активируй профиль через --profile debug.","readonly":"Параметр read_only принимает логическое значение.","verify":"Синтаксис значения по умолчанию — ${TAG:-1.36}."}[slug],
         write("compose.yaml",config)+("\ndocker compose up -d" if slug=="readonly" else "\ndocker compose --profile debug up -d" if slug=="service" else ""),
         "docker compose config -q && docker compose config --services | grep -qx api && docker compose config --format json | tr -d '[:space:]' | grep -Fq '\"command\":[\"sleep\",\"60\"]' && "+check)

task("entry","Отладка и только чтение",
    "В compose.yaml опиши сервис api на busybox:1.36 с командой sleep 60, переменной DEBUG со значением false, окружением MODE=prod и корневой файловой системой только для чтения. Контейнеры не запускай, проверь конфигурацию через docker compose config.\nПример\nВ нормализованной конфигурации есть DEBUG=\"false\", MODE=prod и read_only=true.",
    "Для строкового false нужны кавычки; read_only принимает логическое значение.",
    "Запиши compose.yaml и выполни docker compose config --format json.",
    write("compose.yaml", "services:\n  api:\n    image: busybox:1.36\n    command: [\"sleep\", \"60\"]\n    read_only: true\n    environment:\n      DEBUG: \"false\"\n      MODE: prod\n"),
    """set -eu
docker compose config -q
test "$(docker compose config --services)" = api
docker compose config --format json | tr -d '[:space:]' | grep -Fq '"DEBUG":"false"'
docker compose config --format json | tr -d '[:space:]' | grep -Fq '"MODE":"prod"'
docker compose config --format json | tr -d '[:space:]' | grep -Fq '"read_only":true'""")

task("exam","Профиль задач",
    "В compose.yaml сохрани сервис api на busybox:1.36 с командой sleep 60. Добавь сервис worker на busybox:1.36 с командой sleep 90, доступный только в профиле jobs. Запускать контейнеры не требуется.\nПример\ndocker compose config --services содержит только api. С --profile jobs видны api и worker.",
    "Профиль задаётся списком внутри сервиса worker.",
    "Добавь profiles: [jobs] и проверь с docker compose --profile jobs config --services.",
    write("compose.yaml", "services:\n  api:\n    image: busybox:1.36\n    command: [\"sleep\", \"60\"]\n  worker:\n    profiles: [jobs]\n    image: busybox:1.36\n    command: [\"sleep\", \"90\"]\n"),
    """set -eu
docker compose config -q
test "$(docker compose config --services)" = api
docker compose --profile jobs config --services | grep -qx worker
test "$(docker compose --profile jobs config --images | sort | tr '\n' ' ')" = 'busybox:1.36 busybox:1.36 '
docker compose --profile jobs config --format json | tr -d '[:space:]' | grep -Fq '"command":["sleep","60"]'""")
