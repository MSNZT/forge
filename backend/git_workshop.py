"""Reproducible local Git histories. Local remotes only, without network or host repositories."""
from functools import partial
from .spec import chapter, task

base = """git init -q -b main
git config user.name Student
git config user.email student@example.test
git config core.pager cat
echo 120 > rate
git add rate
git commit -qm base
git tag stable
"""
lesson=partial(chapter,subject="Git",env="linux")
clean="""set -e
test -z "$(git status --porcelain)" || { echo 'Проверь git status. Рабочее дерево должно быть чистым.'; exit 1; }
"""

lesson(112,"Как найти потерянную работу",
    "Восстанови удалённую ветку и извлеки один файл, не меняя историю main.",
    ("Куда исчез вечер работы?","Ты сделал коммит с новым тарифом, перешёл в main и по ошибке удалил ветку. В git log --all правки не видно. Прежде чем писать всё заново, выясни, что именно исчезло.",
     "Вчера  ·  draft  →  новый тариф\nСейчас ·  main   →  базовая цена",
     "Ветка — имя, указывающее на коммит. Удаление имени и уничтожение содержимого коммита происходят в разное время."),
    ("Что безопаснее сделать после обнаружения нужного коммита?", "Привязать к нему новое имя ветки", "Переместить main на него", "Так можно сначала проверить находку, оставив основную ветку на месте."),
    ("""git reflog show HEAD --oneline
git show --stat 'HEAD@{1}'
git show 'HEAD@{1}:rate'""",
     "HEAD@{1} означает предыдущее записанное положение HEAD в этом репозитории. Сначала посмотри журнал. После очередного переключения номер записи может измениться. Для следующих шагов удобно сохранить найденный хеш."),
    [
    ("Два разных журнала","git log идёт по родителям коммитов от выбранной точки. git reflog показывает локальные перемещения ссылки. Представь, что ты закрыл страницу, на которую не осталось ссылок, но её адрес ещё есть в истории браузера. Переключение между ветками тоже оставляет запись в журнале HEAD."),
    ("Проверить найденный снимок","Строка журнала содержит короткий хеш — идентификатор коммита. У git show есть две полезные формы. С параметром --stat увидишь, какие файлы менялись. Запись хеш:путь покажет файл целиком из выбранного снимка. В терминале лаборатории путь rate означает файл с ценой часа."),
    ("Два способа вернуть работу","Команда git branch rescue ХЕШ ставит новое имя на уже существующий коммит. Текущая ветка не переключается. Если нужен только один файл, выполни git restore --source=ХЕШ -- rate. Рабочая копия rate будет заменена. Перед этим убедись через git status, что в файле нет незаписанных правок. Затем изучи git diff и зафиксируй результат отдельно."),
    ("Границы восстановления","Журнал принадлежит конкретной копии репозитория и со временем очищается. После клонирования чужой reflog к тебе не приезжает. Для текста, который ни разу не попал в Git, этот способ не гарантирует восстановления. Чем раньше заметил пропажу, тем полезнее сохранить найденный коммит отдельной веткой.")
    ],
    ("Почему в git log --all нет коммита, а в reflog он есть?", "От текущих ссылок к нему может не быть пути по родителям. В журнале ещё осталось предыдущее положение HEAD."),
    ("Коммит с лишним файлом","Вместе с тарифом нашли черновик письма. Как вернуть только тариф?", "После осмотра коммита возьми rate через restore с указанием источника. Перед фиксацией проверь git diff --cached, чтобы письмо не попало в коммит."),
    setup=base+"""git switch -qc draft
echo 150 > rate
echo note > draft.txt
git add rate draft.txt
git commit -qm 'weekend rate'
git rev-parse HEAD > /tmp/lost
git switch -q main
git branch -D draft""")
find="""git reflog --oneline
lost=$(git rev-parse 'HEAD@{1}')
git show --stat "$lost"
"""
task("rescue","Восстановить ветку","Найди коммит weekend rate в локальном журнале HEAD. Создай ветку rescue на том же коммите. Останься в main, не изменяя её.",
     "В свежем стенде последним действием было переключение из draft в main.","Сверь хеш в git reflog и git show. Для создания ветки без переключения используй git branch.",
     find+'git branch rescue "$lost"',clean+"""test "$(git branch --show-current)" = main
test "$(git rev-parse main)" = "$(git rev-parse stable)"
test "$(git rev-parse refs/heads/rescue)" = "$(cat /tmp/lost)" """)
task("file","Вернуть только тариф","На новом стенде достань rate из потерянного коммита weekend rate. Создай в main один новый коммит только с этим файлом. Черновик draft.txt не включай.",
    "Восстанавливать ветку целиком здесь необязательно.","После git restore --source укажи хеш и путь -- rate.",
    find+"""git restore --source="$lost" -- rate
git add rate
git commit -m 'restore rate'""",clean+"""test "$(git branch --show-current)" = main
test "$(git rev-parse HEAD^)" = "$(git rev-parse stable)"
test "$(git diff --name-only stable HEAD)" = rate
git show "$(cat /tmp/lost):rate" | cmp - rate
test ! -e draft.txt""")

lesson(113,"Как перенести исправление между ветками",
    "Сравни cherry-pick и rebase на одном расхождении истории.",
    ("Релиз через десять минут","В main появился новый файл настроек. В feature готовы исправление тарифа и незаконченная выгрузка. Выпуску нужна только правка тарифа.",
     "main     ·  база, настройки\nfeature  ·  база, тариф, выгрузка",
     "У веток общий старт. Дальше работа шла независимо. Выбери, какие изменения должны попасть к получателю."),
    ("Что принесёт обычное слияние feature в main?", "Оба изменения feature", "Только тариф", "Слияние учитывает всю историю от общей базы, включая незавершённую выгрузку."),
    ("""git log --oneline main..feature
git show --stat feature~1
git diff main...feature""",
     "Две точки в git log оставляют коммиты feature, недостижимые из main. Три точки в git diff сравнивают общего предка с концом feature. Знак ~1 ведёт на один шаг по первому родителю."),
    [
    ("Одно исправление","Когда текущая ветка main, команда git cherry-pick ХЕШ применяет изменения выбранного коммита поверх main. Возникает новый коммит. Его родитель — прежняя вершина main. Даже при одинаковом изменении идентификатор обычно другой. Флаг -x добавляет в сообщение ссылку на исходный коммит, что удобно при переносе исправлений между ветками релизов."),
    ("Обновить свою ветку","Теперь представь другую задачу. Нужно продолжать работу в feature с учётом свежей main. Переключись в feature и выполни git rebase main. Git найдёт собственные коммиты ветки и воспроизведёт изменения по очереди поверх main. Исходная main останется на месте. В текущем примере получится последовательность из настроек, тарифа и выгрузки."),
    ("Что делать при конфликте","Остановись на git status. Открой конфликтующий файл, собери правильный вариант и отметь его через git add. Продолжи командой git cherry-pick --continue или git rebase --continue в зависимости от операции. Если выбрана неверная база, используй --abort у той же команды. Перед началом работы сохрани незаписанные правки."),
    ("Цена переписывания истории","Коллега мог уже начать работу от прежней вершины. После rebase у него и у тебя разные цепочки. Для общей опубликованной ветки согласуйте стратегию заранее. На личной ветке полезно перед перестройкой поставить временную метку через git branch backup и сравнить результат с исходным состоянием.")
    ],
    ("Почему у перенесённого изменения другой хеш?", "Коммит включает ссылку на родителя. На новой базе изменился как минимум родитель."),
    ("Исправление зависит от черновика","После cherry-pick сервис не собирается. Git не сообщал о конфликте. Почему?", "Текст применился чисто, но код мог использовать функцию из пропущенного коммита. Сравни зависимости и проверь поведение на целевой ветке."),
    setup=base+"""git switch -qc feature
echo 150 > rate
git commit -qam 'fix rate'
echo draft > export.txt
git add export.txt && git commit -qm 'draft export'
git tag old-feature
git switch -q main
echo active > settings
git add settings && git commit -qm settings
git tag release-base""")
task("pick","Выпустить только тариф","В main перенеси из feature только коммит fix rate. Добавь ссылку на исходный коммит через -x. Не меняй feature и настройки. Останься в main.",
    "Вершина feature содержит черновик. Исправление лежит у её родителя.","Посмотри git show feature~1.",
    "git cherry-pick -x feature~1",clean+"""test "$(git branch --show-current)" = main
test "$(git rev-parse main^)" = "$(git rev-parse release-base)"
test "$(git rev-parse feature)" = "$(git rev-parse old-feature)"
test "$(git diff --name-only release-base main)" = rate
git log -1 --format=%B | grep -F "$(git rev-parse feature~1)"
test "$(cat rate)" = 150""")
task("replay","Обновить личную ветку","В свежем репозитории перенеси оба изменения feature поверх main отдельными коммитами в исходном порядке. Сохрани main и останься в feature. Слияний в новой цепочке быть не должно.",
    "Проверь результат через git log --graph --oneline --all.","Сначала переключись в feature. В качестве новой базы укажи main.",
    "git switch feature\ngit rebase main",clean+"""test "$(git branch --show-current)" = feature
test "$(git rev-parse main)" = "$(git rev-parse release-base)"
test "$(git rev-parse HEAD~2)" = "$(git rev-parse main)"
test -z "$(git rev-list --merges main..HEAD)"
test "$(git diff --name-only main HEAD~1)" = rate
test "$(git diff --name-only HEAD~1 HEAD)" = export.txt
test "$(cat rate)" = 150 && test "$(cat export.txt)" = draft""")

lesson(114,"Поиск регрессии с git bisect",
    "Найди первый неверный расчёт и исправь его, сохранив последующие изменения.",
    ("Вчерашняя цена не сходится","В стабильной версии два часа стоили 240 рублей. В последней те же два часа стоят 24. Между версиями успели обновить справку и расчёт цены.",
     "stable  ·  проверка проходит\nmain    ·  проверка падает",
     "Регрессия — поломка поведения, которое раньше работало. Воспроизводимая проверка помогает отыскать границу между рабочей и сломанной версиями."),
    ("Что проверить первым, если между версиями 64 изменения?", "Версию примерно посередине", "Каждый коммит по очереди", "На линейной истории с одной границей каждый ответ сокращает число кандидатов примерно вдвое."),
    ('''git bisect start main stable
git bisect run bash /tmp/check-rate
git bisect log
bad=$(git rev-parse refs/bisect/bad)
git bisect reset
git show --stat "$bad"''',
     "Сначала указывают плохую и хорошую версии. Git временно переключает файлы и запускает проверку. Журнал покажет принятые решения. Когда Git назвал первый плохой коммит, сохрани его идентификатор в переменную bad. После reset ты снова в исходной ветке и можешь изучить найденное изменение."),
    [
    ("Сначала воспроизведи сбой","В лаборатории ставка хранится в rate. Прочитай cat /tmp/check-rate и запусти bash /tmp/check-rate. Сразу после этого посмотри echo $?. Команда возвращает код 0 для исправной версии, 1 для воспроизведённой ошибки. Скрипт лежит вне рабочей папки, поэтому переключение коммитов его не заменит."),
    ("Как сокращается поиск","Представь восемь коммитов после исправной версии. Проверили четвёртый — ошибка уже есть. Значит граница среди первых четырёх. На втором ещё всё хорошо. Остаются третий и четвёртый. Одной проверки третьего достаточно, чтобы назвать первый плохой коммит."),
    ("Когда нельзя ответить","Если старая версия не собирается из-за отсутствующей зависимости, результат проверки неизвестен. Для автоматического поиска верни 125. Git пропустит эту точку. Если пропущенные коммиты соседствуют с границей, может остаться несколько кандидатов. Нестабильная проверка или несколько появлений и исчезновений бага тоже требуют ручной перепроверки."),
    ("Что записать в отчёт","В отчёте нужна одна строка с полным идентификатором. Пока ты в той же оболочке, проверь значение переменной через echo $bad и перенаправь вывод в файл отчёта. Команда git show с этим идентификатором покажет, почему сломался расчёт. В общей ветке удобно отменить отдельное ошибочное изменение через git revert --no-edit ХЕШ, сохранив последующую работу.")
    ],
    ("Почему проверку вынесли за пределы репозитория?", "В старой версии её могло ещё не быть. Один и тот же критерий должен работать на всём исследуемом участке."),
    ("Упал тест оформления","Скрипт проверяет цену и цвет кнопки. На старой версии цвет другой. Что найдёт bisect?", "Любую границу, где перестал проходить весь скрипт. Для расследования цены исключи из проверки всё, что не связано с расчётом."),
    setup=base+"""for i in 1 2 3 4 5 6 7 8; do
  if [ "$i" = 5 ]; then echo 12 > rate; else echo "edition $i" >> notes; fi
  git add rate notes
  git commit -qm "update $i"
done
git tag latest
git rev-parse main~3 > /tmp/first-bad
echo 'test "$((2 * $(cat rate)))" = 240' > /tmp/check-rate""")
search="""git bisect start main stable
git bisect run bash /tmp/check-rate
git rev-parse refs/bisect/bad > /tmp/report
git bisect reset"""
back=clean+"""test "$(git branch --show-current)" = main
test ! -e .git/BISECT_START
cmp /tmp/first-bad /tmp/report
"""
task("locate","Найти границу","Найди первую поломку между stable и main с помощью bash /tmp/check-rate. Запиши только полный хеш одной строкой в /tmp/report. Заверши поиск и вернись в main без изменения истории.",
    "Проверь историю и код возврата. В этой задаче исправлять тариф не нужно.","До reset выполни git rev-parse refs/bisect/bad > /tmp/report.",
    search,back+'test "$(git rev-parse main)" = "$(git rev-parse latest)"')
task("repair","Исправить опубликованную версию","На новом стенде найди первую поломку и сохрани хеш в /tmp/report. Заверши поиск. В main отмени только плохое изменение одним новым коммитом. Сохрани все обновления notes.",
    "Перед отменой сравни найденный коммит с родителем. Цена должна вернуться к 120.","После git bisect reset передай хеш из отчёта в git revert --no-edit.",
    search+'\ngit revert --no-edit "$(cat /tmp/report)"',back+"""test "$(git rev-parse main^)" = "$(git rev-parse latest)"
test "$(git diff --name-only latest main)" = rate
bash /tmp/check-rate""")

# A bare remote and a second working copy live only inside this exercise.
remote = base + """git init -q --bare -b main /tmp/team.git
git remote add origin /tmp/team.git
git push -qu origin main
git clone -q /tmp/team.git /tmp/peer
git -C /tmp/peer config user.name Peer
git -C /tmp/peer config user.email peer@example.test
"""
peer_update = """echo 150 > /tmp/peer/rate
git -C /tmp/peer commit -qam 'update rate'
git -C /tmp/peer push -q origin main
git -C /tmp/peer rev-parse HEAD > /tmp/peer-id
"""
local_change = """echo RUB > currency
git add currency
git commit -qm 'add currency'
git rev-parse HEAD > /tmp/local-id
"""

lesson(146, "Почему Git отклонил push",
    "Посмотри, что принёс коллега, обнови свою копию и опубликуй правку без потери чужой работы.",
    ("У кого сейчас последняя версия?",
     "В пятницу вы с коллегой получили тариф 120. Сегодня коллега отправил в общую ветку тариф 150. Ты открываешь терминал. Git говорит, что ветка актуальна. Как это возможно?",
     "Общий репозиторий · main = B (150)\nТвой компьютер · origin/main = A (120)\nТвой компьютер · main = A (120)",
     "Git сравнил две местные ссылки. При обычном git status он не связывается с сервером. Ветка origin/main помнит последнее состояние, о котором знает твоя копия."),
    ("Что покажет cat rate сразу после git fetch origin, если файл до этого содержал 120?",
     "120", "150", "Загрузка обновила сведения о сервере. Текущая ветка и рабочий файл остались на A."),
    ("""git remote -v
git fetch origin
git log --oneline HEAD..origin/main
git diff HEAD origin/main -- rate""",
     "Сначала проверь адрес. Затем получи новые объекты и посмотри коммиты, которые достижимы из origin/main, но пока отсутствуют в истории HEAD. Последняя команда сравнивает содержимое файла в двух снимках. При независимых правках с обеих сторон сюда попадут различия обеих линий."),
    [
    ("Три репозитория в одной лаборатории",
     "Ты работаешь в /lab. Коллега работает в отдельной копии /tmp/peer. Оба отправляют коммиты в /tmp/team.git. Там Git хранит историю и ссылки без рабочей папки. Такой репозиторий называют bare. Команда git clone создаёт рабочую копию из существующего репозитория. По умолчанию она даёт источнику короткое имя origin. Его можно задать и вручную через git remote add. В этой лаборатории связь уже настроена. Роль сервера здесь выполняет каталог в том же контейнере. Все операции Git настоящие. Авторизация и сеть в этом опыте не участвуют."),
    ("Как посмотреть версию, не меняя файлы",
     "Выполни пример в первом задании. Сравни cat rate, git show HEAD:rate и git show origin/main:rate. Первый читает диск, второй — твой коммит, третий — последний полученный снимок общей ветки. Это три разных вопроса. Если первый ответ отличается от второго, сначала проверь свою незавершённую работу."),
    ("Когда достаточно передвинуть ветку",
     "Если история твоей main заканчивается на A, а общая продолжается коммитом B, команда git merge --ff-only origin/main на ветке main просто передвинет локальную ссылку к B. В чистой папке обновится и файл. Команда git pull --ff-only origin main объединяет получение и такую попытку обновления текущей ветки. Перед pull проверь git branch --show-current. Запуск из другой ветки не переключит тебя в main."),
    ("Как взять новую ветку коллеги",
     "В задании «Продолжить работу коллеги» появилась новая ветка discount. После git fetch origin команда git branch -r покажет origin/discount. Для работы нужна своя ветка. Команда git switch --track origin/discount создаст discount и запомнит, с чем её сравнивать. Если же открыть саму origin/discount через switch --detach, новые коммиты не будут автоматически двигать локальную ветку."),
    ("Как отправить правку на проверку",
     "В задании «Отправить ветку на ревью» ты уже в ветке receipt, коммит о валюте подготовлен. Посмотри git log -1 и выполни git push -u origin receipt. В общей копии появится ветка receipt. Флаг -u запоминает, с какой веткой сравнивать текущую. Увидеть связь можно через git branch -vv. Изменения в main попадут только после отдельного слияния. На GitHub его часто обсуждают в pull request."),
    ("Почему повтор команды не помогает",
     "Допустим, от A у тебя появился C, а у коллеги B. Если сервер заменит B на C, из main больше нельзя будет дойти до B. Поэтому обычный push останавливается с non-fast-forward. Загрузив изменения, выполни git log --graph --oneline --decorate --all. Проверь, какие коммиты принадлежат каждой стороне, и выбери, какую историю надо сохранить."),
    ("Если твой коммит ещё никто не получил",
     "На чистой ветке git rebase origin/main берёт изменение C и пробует применить его поверх B. Получится C′ с другим родителем и идентификатором. В случае конфликта исправь файл, выполни git add для исправленного пути и git rebase --continue. Вернуться к исходному состоянию незавершённого переноса можно через git rebase --abort. Перед публикацией проверь и содержание, и историю."),
    ("Если на твой коммит уже ссылаются",
     "Когда важны оба исходных коммита, на своей ветке выполни git merge --no-edit origin/main. При расхождении историй появится коммит слияния с двумя родителями. В одном варианте история линейная, в другом сохранено разветвление. В обоих случаях обычный push возможен, если общая ветка не успела снова уйти вперёд и правила сервера допускают запись."),
    ],
    ("Как доказать, что после публикации сохранилась работа коллеги?",
     "Получить актуальное состояние сервера, проверить наличие коммита коллеги в истории общей ветки и прочитать результат в новом снимке. Даже если коммит остался предком, его эффект могли случайно затереть при разрешении конфликта."),
    ("После push на сайте старая версия", "Коллега видит твой новый коммит в receipt, но в main тариф остался прежним. Нужно ли повторить push?",
     "Сначала сравни ветки. Успешная публикация receipt обновляет именно receipt. Если изменение должно попасть в main, проверь статус слияния. Если main уже обновилась, а сервис всё ещё показывает старую цену, выясни, какую ревизию развернули."),
    setup=remote)

main_clean = clean + """test "$(git branch --show-current)" = main
peer=$(cat /tmp/peer-id)
server=$(git --git-dir=/tmp/team.git rev-parse refs/heads/main)
"""
unchanged = main_clean + """test "$server" = "$peer"
test "$(git rev-parse origin/main)" = "$peer"
"""

task("fetch","Получить изменения без слияния",
     "Коллега обновил общую main. Обнови origin/main. Оставь свою main, рабочую папку и общий репозиторий без изменений.",
     "Сравни две локальные ссылки до и после получения данных.",
     "После fetch прочитай git show origin/main:rate и cat rate.",
     "git fetch origin",
     unchanged + """test "$(git rev-parse HEAD)" = "$(git rev-parse stable)" && test "$(cat rate)" = 120""", peer_update)

task("advance","Забрать тариф без дополнительного коммита",
     "Обнови локальную main точно до версии коллеги. Файл rate должен содержать 150. Не создавай своих коммитов и оставь чистую рабочую папку.",
     "Твоя история полностью входит в историю коллеги.",
     "Получи origin/main и разреши только fast-forward.",
     "git fetch origin\ngit merge --ff-only origin/main",
     unchanged + """test "$(git rev-parse HEAD)" = "$peer" && test "$(cat rate)" = 150""", peer_update)

task("publish","Отправить ветку на ревью",
     "Ветка receipt уже содержит коммит о валюте. Опубликуй её под тем же именем в origin, настрой отслеживание и останься на receipt. Не меняй main.",
     "Серверная ветка и настройка отслеживания проверяются отдельно.",
     "Флаг -u при первом push устанавливает upstream.",
     "git push -u origin receipt",
     clean + """test "$(git branch --show-current)" = receipt
test "$(git rev-parse HEAD)" = "$(cat /tmp/local-id)"
test "$(git rev-parse --abbrev-ref '@{u}')" = origin/receipt
test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/receipt)" = "$(git rev-parse HEAD)"
test "$(git rev-parse main)" = "$(git rev-parse stable)"
test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/main)" = "$(git rev-parse stable)" """,
     "git switch -qc receipt\n" + local_change)

published = main_clean + """test "$server" = "$(git rev-parse HEAD)"
test "$(git show HEAD:rate)" = 150
test "$(git show HEAD:currency)" = RUB
test "$(git ls-tree --name-only HEAD)" = $'currency\\nrate'
"""
task("rebase","Доставить локальную правку после отказа push",
     "В твоей main появился ещё не опубликованный коммит с currency. Коллега уже обновил rate. Перенеси правку поверх версии коллеги и отправь main. Нужна линейная история с одним новым коммитом после тарифа, rate = 150 и currency = RUB.",
     "Сначала изучи расходящиеся истории. Изменения затрагивают разные файлы.",
     "После fetch используй rebase на полученную ветку, проверь журнал и отправь результат обычным push.",
     "git fetch origin\ngit rebase origin/main\ngit push origin main",
     published + """test "$(git show -s --format=%P HEAD)" = "$peer" """,local_change+peer_update)

task("track","Продолжить работу коллеги",
     "На сервере появилась ветка discount. Создай локальную discount из неё, перейди в неё и настрой отслеживание origin/discount. Обе main должны остаться в исходном состоянии.",
     "Имя новой ветки известно, а её снимка локально ещё нет.",
     "Сначала получи ссылки с сервера. Для создания ветки можно передать git switch параметр --track.",
     "git fetch origin\ngit switch --track origin/discount",
     clean + """test "$(git branch --show-current)" = discount
test "$(git rev-parse --abbrev-ref '@{u}')" = origin/discount
test "$(git rev-parse HEAD)" = "$(cat /tmp/peer-id)"
test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/discount)" = "$(git rev-parse HEAD)"
test "$(git rev-parse main)" = "$(git rev-parse stable)"
test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/main)" = "$(git rev-parse stable)" """,
     """git -C /tmp/peer switch -qc discount
echo 10 > /tmp/peer/discount
git -C /tmp/peer add discount
git -C /tmp/peer commit -qm discount
git -C /tmp/peer push -q origin discount
git -C /tmp/peer rev-parse HEAD > /tmp/peer-id""")

task("integrate","Сохранить обе линии истории",
     "Твой коммит о валюте уже опубликован как reviewed. В общей main изменился тариф. В локальной main создай коммит слияния, сохранив свой коммит первым родителем, а версию коллеги вторым. Опубликуй main с rate = 150 и currency = RUB. Не меняй reviewed.",
     "Код-ревью ссылается на прежний идентификатор твоего коммита. Проверь родителей через git show -s --format=%P HEAD.",
     "Получи изменения, оставайся в main и объедини её с origin/main через merge.",
     "git fetch origin\ngit merge --no-edit origin/main\ngit push origin main",
     published + """test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/reviewed)" = "$(cat /tmp/local-id)"
test "$(git show -s --format=%P HEAD)" = "$(cat /tmp/local-id) $peer" """,
     local_change+"git push -q origin HEAD:refs/heads/reviewed\n"+peer_update)
