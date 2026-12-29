"""Small work situations using real Git, local HTTP and the Compose parser."""
from .spec import module, task, write

module(80, "Git", "Две ветки, один файл",
       "Разреши конфликт и сохрани намерения обеих сторон.",
       """В main увеличили число обработчиков. Ветка feature меняет ту же строку, чтобы включить журналирование. Git видит два разных текста. Какой результат нужен сервису, знаешь только ты.

В первых двух заданиях слияние ещё не началось. Команда git show feature:app.conf читает файл прямо из снимка feature, не переключая ветку. В git diff после -- идут пути, до него — версии для сравнения. В двух последних заданиях слияние уже остановилось на конфликте. Теперь git status покажет оба изменения, а в индексе временно появятся три версии файла.

В рабочем файле Git отделяет два варианта строками с <<<<<<<, ======= и >>>>>>>. Собери одну строку с обеими нужными настройками и убери маркеры. После git add app.conf в индексе снова останется одна версия. Проверь git diff --cached и заверши слияние командой git commit с сообщением через -m.

Если сомневаешься в решении, git merge --abort отменит незавершённое слияние. Начинай с чистым рабочим деревом, чтобы не рисковать своими незаписанными правками.""",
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
task("base","Общий предок","Запиши полный хеш общего предка main и feature в файл base.id.",
     "Здесь две ветки расходятся после одного коммита.","Посмотри git merge-base.",
     "git merge-base main feature > base.id",'test "$(cat base.id)" = "$(git merge-base before feature)"')
task("review","Изменения коллеги","Запиши в incoming только содержимое app.conf из feature. Останься в main и не меняй рабочий файл.",
     "Git умеет читать файл в другой ревизии без переключения веток.","Укажи ветку и путь через двоеточие.",
     "git show feature:app.conf > incoming",
     'test "$(git branch --show-current)" = main && git diff --quiet before -- app.conf && git show feature:app.conf | cmp - incoming')
task("abort","Отмена незавершённого слияния","В репозитории конфликт. Отмени слияние и верни чистую main без нового коммита.",
     "Не удаляй каталог .git, в нём хранится история.","У merge есть параметр --abort.",
     "git merge --abort",
     'test "$(git branch --show-current)" = main && test ! -f .git/MERGE_HEAD && test "$(git rev-parse HEAD)" = "$(git rev-parse before)" && test -z "$(git status --porcelain)"',conflict)
task("merge","Сохранить обе правки","Заверши начатое слияние feature в main. В app.conf должна остаться одна строка workers=4 log=on. Создай коммит слияния и оставь чистое дерево.",
     "У коммита слияния здесь два родителя.","Исправь файл, добавь в индекс, затем создай коммит.",
     "echo 'workers=4 log=on' > app.conf\ngit add app.conf\ngit commit -m combine",
     """test "$(git branch --show-current)" = main && test -z "$(git status --porcelain)" &&
test "$(git show -s --format=%P HEAD)" = "$(git rev-parse before) $(git rev-parse feature)" &&
test "$(git show HEAD:app.conf)" = 'workers=4 log=on'""",conflict)

module(81, "Сети", "Куда попал запрос",
       "Различай адрес, порт, имя сайта и ответ приложения.",
       """Один клиент видит страницу готовности, второй на том же IP и порту получает missing. Сравни, что каждый написал в адресной строке. На стенде один процесс на 127.0.0.1:8080 обслуживает два имени. После установки соединения он читает заголовок Host и путь запроса. Для адреса http://api.test:8080/health имя сайта — api.test, а путь — /health. Тот же путь на admin.test обслуживает другой раздел.

Обычно адрес для имени ищет система. Для эксперимента можно указать curl точную тройку имя:порт:адрес через --resolve. Подмена действует только в этом запуске и для этого порта. При этом имя остаётся в URL, поэтому curl сам сформирует нужный Host. Ключ -H позволяет задать заголовок вручную, но сам по себе не помогает найти IP для неизвестного имени в URL.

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
          ("api.test","/orders"):(503,"busy"),
          ("admin.test","/health"):(200,"admin-ready"),
        }.get((site,self.path),(404,"missing"))
        print(site, self.path, code, flush=True)
        self.send_response(code)
        self.send_header("X-Site", site)
        self.end_headers()
        self.wfile.write((body+"\\n").encode())
HTTPServer(("127.0.0.1",8080), Handler).serve_forever()''')+"""
nohup python3 sites.py </dev/null >http.log 2>&1 &
for n in {1..40}; do curl -sS http://127.0.0.1:8080/startup >/dev/null && break; sleep .1; done
curl -sS http://127.0.0.1:8080/startup >/dev/null""")
for slug,title,site,path,target,opts,expected in [
    ("api","Проверка API","api","health","api.txt","-sS","ready"),
    ("admin","Соседний сайт","admin","health","admin.txt","-sS","admin-ready"),
    ("status","Отказ приложения","api","orders","code","-sS -o /dev/null -w '%{http_code}'","503")]:
    goal="только код HTTP" if slug=="status" else "только тело ответа"
    task(slug,title,f"Запроси http://{site}.test:8080/{path}. Запиши {goal} в {target}. Адрес стенда — 127.0.0.1.",
         "Имя сайта нужно передать в Host.","Используй --resolve. Код ответа доступен через -w '%{http_code}'.",
         f"curl {opts} --resolve {site}.test:8080:127.0.0.1 http://{site}.test:8080/{path} > {target}",
         f"""test "$(cat {target})" = '{expected}' && grep -Fxq '{site}.test /{path} {200 if path=="health" else 503}' http.log""")
task("probe","Проверка перед выпуском","Создай probe.sh для запуска bash probe.sh URL. Возвращай 0 только при HTTP 200, включая проверку обоих сайтов. При 404, 503 и невозможности подключения верни ненулевой код. Имена разрешай локально в 127.0.0.1.",
     "Скрипт будет вызван с разными адресами.","curl принимает несколько --resolve. Сравни код из -w с 200.",
     write("probe.sh", '''status=$(curl -sS --max-time 2 --resolve api.test:8080:127.0.0.1 --resolve admin.test:8080:127.0.0.1 -o /dev/null -w '%{http_code}' "$1") || exit 1
test "$status" = 200'''),
     """test -s probe.sh && bash probe.sh http://api.test:8080/health &&
bash probe.sh http://admin.test:8080/health && ! bash probe.sh http://api.test:8080/orders &&
! bash probe.sh http://admin.test:8080/missing && ! bash probe.sh http://127.0.0.1:8081/health""")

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
       """Ты получил compose.yaml. Чтобы понять, что запустится, найди services и посмотри на ключи прямо под ним. Каждый такой ключ даёт имя сервису. Следующий отступ открывает его настройки. Двоеточие отделяет ключ от значения. Для отступов используй пробелы. Вложенность важнее порядка строк.

Список ["sleep", "60"] содержит два отдельных аргумента команды. Словарь environment сопоставляет имена переменных строкам. Для приложения "false" — пять символов, которые оно само интерпретирует. У Compose есть и собственные логические параметры. Например, read_only: true в описании сервиса меняет режим корневой файловой системы контейнера.

Поля с одинаковым отступом принадлежат одному уровню только внутри своего родителя. Если добавить profiles: [debug] под worker, по умолчанию он не войдёт в обычный запуск. Сравни docker compose config --services с docker compose --profile debug config --services. Для запуска с профилем оставь --profile debug перед up. Основной api при этом должен остаться доступным без профиля. Его команда sleep завершается через 60 секунд. Если потратил больше минуты на изучение вывода, снова выполни up -d с нужным профилем перед проверкой.

Допустим, образ записан как busybox:${VER:-1.36}. При пустом или отсутствующем VER получим 1.36. Команда VER=1.35 docker compose config --images покажет другую версию без загрузки. Если нужен обязательный параметр, используй ${VER:?задай VER}. Проверка config -q умеет находить ошибки модели до запуска, но существование образа и готовность процесса она не подтверждает. Вывод полной конфигурации может содержать секреты.""",
       ('services:\n  api:\n    image: busybox:1.36\n    command: ["sleep", "60"]\n    environment:\n      REGION: "west"',
        "REGION относится к api. Если сдвинуть environment на уровень api, Compose воспримет его как имя второго сервиса."),
       "Гарантирует ли корректный YAML запуск приложения?",
       "Нет. Нужно проверить схему Compose, доступность образа и фактическую работу процесса.",
       "docker", write("compose.yaml","services:\n  api:\n    image: busybox:1.36\n    command: [sleep, '60']"))
for slug,title,goal,extra,check in [
    ("env","Строка или флаг","Передай api строковую переменную DEBUG со значением false.",'    environment:\n      DEBUG: "false"',"""docker compose config --format json | tr -d '[:space:]' | grep -Fq '"DEBUG":"false"' """),
    ("service","Профиль отладки","Добавь worker с образом busybox:1.36 и командой sleep 120 только в профиль debug. Запусти оба сервиса.",'  worker:\n    profiles: [debug]\n    image: busybox:1.36\n    command: ["sleep", "120"]',"""test "$(docker compose config --services)" = api && docker compose --profile debug config --services | grep -qx worker && test "$(docker inspect -f '{{.Config.Image}} {{.Path}} {{join .Args " "}}' "$(docker compose --profile debug ps -q worker)")" = 'busybox:1.36 sleep 120' && test -n "$(docker compose ps -q api)" """),
    ("readonly","Файлы образа","Сделай корневую файловую систему api доступной только для чтения. Запусти сервис.",'    read_only: true',"""test "$(docker inspect -f '{{.HostConfig.ReadonlyRootfs}}' "$(docker compose ps -q api)")" = true"""),
    ("verify","Версия по умолчанию","Вынеси тег образа api в переменную TAG. При отсутствии TAG используй 1.36. Не запускай контейнер.",'    image: busybox:${TAG:-1.36}',"""test "$(TAG=1.35 docker compose config --images)" = busybox:1.35 && test "$(TAG= docker compose config --images)" = busybox:1.36""")]:
    config = "services:\n  api:\n" + ("" if slug=="verify" else "    image: busybox:1.36\n") + '    command: ["sleep", "60"]\n' + extra
    task(slug,title,goal+" Измени compose.yaml и сохрани команду api.",
         "Для отступов используй только пробелы.",
         {"env":"Добавь environment под api.","service":"У worker укажи profiles: [debug]. Активируй профиль через --profile debug.","readonly":"Параметр read_only принимает логическое значение.","verify":"Синтаксис значения по умолчанию — ${TAG:-1.36}."}[slug],
         write("compose.yaml",config)+("\ndocker compose up -d" if slug=="readonly" else "\ndocker compose --profile debug up -d" if slug=="service" else ""),
         "docker compose config -q && docker compose config --services | grep -qx api && docker compose config --format json | tr -d '[:space:]' | grep -Fq '\"command\":[\"sleep\",\"60\"]' && "+check)
