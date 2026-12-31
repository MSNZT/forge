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

lesson(112,"Восстановление ветки и отдельного файла",
    "Восстанови удалённую ветку и извлеки один файл, не меняя историю main.",
    ("Восстановление ветки",
     "Текущая ветка main указывает на A. В reflog найден коммит B с нужными изменениями. Вместо B в команде укажи реальный идентификатор.",
     "git branch rescue B\ngit branch --show-current",
     "Создание ветки и переключение выполняются отдельными командами."),
    ("Какую ветку напечатает вторая команда после создания rescue?", "main", "rescue", "git branch создала ссылку на найденный коммит. Положение HEAD и файлы main не изменились."),
    ("""git reflog show HEAD --oneline
git show --stat 'HEAD@{1}'
git show 'HEAD@{1}:rate'""",
     "HEAD@{1} означает предыдущее записанное положение HEAD в этом репозитории. Сначала посмотри журнал. После очередного переключения номер записи может измениться. Для следующих шагов удобно сохранить найденный хеш."),
    [
        ("История и локальный журнал ссылок", "Команда git log обходит родителей коммитов от выбранной точки. С флагом --all обход начинается от всех доступных ссылок. После удаления ветки коммит может стать недостижимым из этих точек. В git reflog show HEAD записаны изменения положения HEAD в текущей копии. В журнале может сохраниться идентификатор нужного коммита, даже когда его уже нет в выводе git log --all."),
        ("Идентификация снимка", "Запись HEAD@{1} означает предыдущее записанное положение HEAD. После нового переключения тот же индекс может указывать уже на другой коммит. Найди нужную запись по операции, затем зафиксируй идентификатор через git rev-parse. Проверь список изменений через git show --stat и содержимое конкретного файла через git show ХЕШ:rate. Вместо ХЕШ подставь идентификатор из своего репозитория."),
        ("Ветка или отдельный файл", "Ветка rescue, созданная через git branch rescue ХЕШ, делает коммит достижимым по имени. Текущая ветка и рабочие файлы остаются прежними. Если нужен только один путь, git restore --source=ХЕШ -- rate заменяет этот файл в рабочем дереве. До восстановления сравни свою версию с найденной. Чтобы просто сохранить вторую копию, направь вывод git show ХЕШ:rate в новый файл."),
        ("Пределы восстановления", "Reflog отражает локальные операции. Он не передаётся при клонировании и не хранит произвольные несохранённые правки редактора. Старые записи могут истечь, а недостижимые объекты — исчезнуть при обслуживании репозитория. Поэтому после проверки найденного снимка закрепи его постоянной ссылкой. Не запускай очистку объектов во время поиска."),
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
task("rescue","Восстановить ветку","Ветка draft удалена. Найди её прежнюю вершину с сообщением weekend rate в локальном журнале HEAD. Создай ветку rescue на том же коммите. Не переключайся с main и не меняй её файлы.\nПример\nmain:rate → 120\nrescue:rate → 150, rescue:draft.txt → note",
     "В свежем стенде последним действием было переключение из draft в main.","Сверь хеш в git reflog и git show. Для создания ветки без переключения используй git branch.",
     find+'git branch rescue "$lost"',clean+"""test "$(git branch --show-current)" = main
test "$(git rev-parse main)" = "$(git rev-parse stable)"
test "$(git rev-parse refs/heads/rescue)" = "$(cat /tmp/lost)" """)
task("file","Вернуть только тариф","В этом новом репозитории снова удалена draft. Из коммита weekend rate верни только файл rate. Создай в main один новый коммит поверх stable. Оставь дерево чистым.\nПример\nИзменён только rate → 150\ndraft.txt в main отсутствует",
    "Восстанавливать ветку целиком здесь необязательно.","После git restore --source укажи хеш и путь -- rate.",
    find+"""git restore --source="$lost" -- rate
git add rate
git commit -m 'restore rate'""",clean+"""test "$(git branch --show-current)" = main
test "$(git rev-parse HEAD^)" = "$(git rev-parse stable)"
test "$(git diff --name-only stable HEAD)" = rate
git show "$(cat /tmp/lost):rate" | cmp - rate
test ! -e draft.txt""")

lesson(113,"Перенос изменений через cherry-pick и rebase",
    "Сравни cherry-pick и rebase на одном расхождении истории.",
    ("Перенос коммита",
     "От общего предка ветка feature получила последовательно два коммита. Первая правка меняет rate, вторая — независимый файл export.txt.",
     "git switch main\ngit cherry-pick feature",
     "Ветка feature указывает на второй коммит. Операция прошла без конфликта."),
    ("Какие изменения перенесены в main этой командой cherry-pick?", "Только export.txt", "И rate, и export.txt", "Выбрана вершина feature. Применяется её изменение относительно родителя, а не все изменения с момента отделения ветки."),
    ("""git log --oneline main..feature
git show --stat feature~1
git diff main...feature""",
     "Две точки в git log оставляют коммиты feature, недостижимые из main. Три точки в git diff сравнивают общего предка с концом feature. Знак ~1 ведёт на один шаг по первому родителю."),
    [
        ("Перенос отдельного изменения", "Команда git cherry-pick ХЕШ вычисляет изменение выбранного коммита относительно его родителя и применяет его поверх текущей ветки. При обычном переносе получается новый коммит. До переноса посмотри git show ХЕШ. Проверь зависимости изменения. Если исправление использует функцию, которую добавили предыдущим коммитом, отдельное применение может пройти без конфликта и оставить неработающую программу."),
        ("Перенос последовательности", "Если нужно продолжить работу над своей веткой от новой версии main, переключись на рабочую ветку и выполни git rebase main. Git определит изменения, которых ещё нет в новой базе, и применит их последовательно. У переписанных коммитов другие родители и идентификаторы. В отличие от слияния, прежняя линия коммитов больше не является историей этой ветки."),
        ("Продолжение после конфликта", "Статус репозитория указывает, какая операция приостановлена. Разреши конфликт, добавь исправленные файлы в индекс и продолжи через git cherry-pick --continue либо git rebase --continue. В ходе rebase текущая сторона конфликта уже содержит новую базу и перенесённые изменения, а вторая сторона относится к очередному применяемому коммиту. Перед выбором версии прочитай обе. Для отмены используй --abort у той же команды."),
        ("Проверка результата", "Открой граф через git log --oneline --graph --all. Проверь состав изменения и выполни проверки приложения. Для неопубликованной ветки rebase позволяет обновить базу перед ревью. Если на прежних коммитах уже основана чужая работа, переписывание изменит общие ориентиры. Для совместной ветки обычно удобнее сохранить историю через merge."),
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
task("pick","Выпустить только тариф","В main нужен только коммит fix rate из feature. Перенеси его с параметром -x для записи исходного хеша в сообщение. Сохрани settings, оставь feature на месте и заверши на чистой main.\nПример\nВ main → rate = 150, settings = active\nФайла export.txt в main нет",
    "Вершина feature содержит черновик. Исправление лежит у её родителя.","Посмотри git show feature~1.",
    "git cherry-pick -x feature~1",clean+"""test "$(git branch --show-current)" = main
test "$(git rev-parse main^)" = "$(git rev-parse release-base)"
test "$(git rev-parse feature)" = "$(git rev-parse old-feature)"
test "$(git diff --name-only release-base main)" = rate
git log -1 --format=%B | grep -F "$(git rev-parse feature~1)"
test "$(cat rate)" = 150""")
task("replay","Обновить личную ветку","Обнови личную feature поверх текущей main. Сохрани оба изменения feature отдельными коммитами в исходном порядке без слияния. Оставь main на release-base, закончи в чистой feature.\nПример\nПоверх main → сначала rate = 150, затем export.txt = draft\nsettings = active остаётся доступен",
    "Проверь результат через git log --graph --oneline --all.","Сначала переключись в feature. В качестве новой базы укажи main.",
    "git switch feature\ngit rebase main",clean+"""test "$(git branch --show-current)" = feature
test "$(git rev-parse main)" = "$(git rev-parse release-base)"
test "$(git rev-parse HEAD~2)" = "$(git rev-parse main)"
test -z "$(git rev-list --merges main..HEAD)"
test "$(git show HEAD~1:rate)" = 150
test "$(git diff --name-only main HEAD~1)" = rate
test "$(git diff --name-only HEAD~1 HEAD)" = export.txt
test "$(cat rate)" = 150 && test "$(cat export.txt)" = draft""")

lesson(114,"Поиск регрессии с git bisect",
    "Найди первый неверный расчёт и исправь его, сохранив последующие изменения.",
    ("Пропуск версии",
     "При автоматическом поиске регрессии проверка не может запуститься на одной старой ревизии из-за отсутствия зависимости.",
     "git bisect run bash /tmp/check-rate",
     "Другие ревизии можно оценить обычным способом."),
    ("Какой код должен вернуть сценарий на непроверяемой ревизии?", "125", "1", "Код 125 сообщает, что версия пропущена. Код 1 отнёс бы ревизию к неисправным, хотя сам дефект проверить не удалось."),
    ('''git bisect start main stable
git bisect run bash /tmp/check-rate
git bisect log
bad=$(git rev-parse refs/bisect/bad)
git bisect reset
git show --stat "$bad"''',
     "Сначала указывают плохую и хорошую версии. Git временно переключает файлы и запускает проверку. Журнал покажет принятые решения. Когда Git назвал первый плохой коммит, сохрани его идентификатор в переменную bad. После reset ты снова в исходной ветке и можешь изучить найденное изменение."),
    [
        ("Критерий регрессии", "Регрессия — нарушение поведения, которое раньше работало. Для поиска нужен воспроизводимый признак ошибки. На стенде значение хранится в rate. Изучи /tmp/check-rate и запусти проверку на известной исправной и известной неисправной версиях. Убедись, что код выхода меняется из-за исследуемого дефекта. Положи сам проверяющий сценарий вне рабочего дерева, чтобы переключение на старый коммит не удалило его."),
        ("Деление диапазона", "Команда git bisect start main stable помечает main как неисправную, а stable как исправную границу. Git выберет промежуточный снимок. Если он проходит проверку, раннюю часть истории можно исключить. Если нет, верхняя граница смещается к нему. Для восьми кандидатов в линейной истории с единственным переходом от успеха к ошибке достаточно трёх делений пополам. При слияниях число шагов может отличаться."),
        ("Автоматическая классификация", "При git bisect run bash /tmp/check-rate статус 0 означает исправную версию. Статусы от 1 до 127, кроме 125, означают дефект. Код 125 пропускает версию, которую нельзя оценить. Например, если зависимость недоступна, ошибка сборки ещё не доказывает наличие регрессии. Несколько пропущенных коммитов у границы могут оставить более одного кандидата. Случайно падающая проверка способна направить поиск по неверной части истории."),
        ("Фиксация результата", "После однозначного результата сохрани полный идентификатор через git rev-parse refs/bisect/bad до выхода из режима поиска. Команда git bisect reset возвращает исходную позицию. Изучи diff найденного коммита и воспроизведи сбой на нём и на исправном предшественнике. Первый неуспешный снимок показывает границу наблюдаемого поведения. Причину устанавливают по изменению и проверке гипотезы."),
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
task("locate","Найти границу","В stable проверка bash /tmp/check-rate проходит, в main падает. Найди первый коммит с ошибкой. Запиши только его полный хеш с переводом строки в /tmp/report. Заверши поиск и вернись в чистую main без изменений.\nПример\nЕсли A и B проходят, а C и D падают → в отчёте хеш C",
    "Проверь историю и код возврата. В этой задаче исправлять тариф не нужно.","До reset выполни git rev-parse refs/bisect/bad > /tmp/report.",
    search,back+'test "$(git rev-parse main)" = "$(git rev-parse latest)"')
task("repair","Исправить опубликованную версию","На свежем стенде найди первый коммит между stable и main, на котором падает bash /tmp/check-rate. Запиши его полный хеш одной строкой в /tmp/report. Заверши поиск и в main отдельным коммитом отмени только это изменение. Сохрани последующие правки notes.\nПример\nrate → 120, проверка проходит\nРодитель нового коммита → latest",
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

lesson(146, "Удалённые ветки и расхождение истории",
    "Посмотри, что принёс коллега, обнови свою копию и опубликуй правку без потери чужой работы.",
    ("Локальные и удалённые ссылки",
     "В чистой локальной main значение rate равно 120. Коллега уже отправил на сервер коммит со значением 150.",
     "git fetch origin\ngit show origin/main:rate\ncat rate",
     "Получение прошло успешно. Слияние не выполнялось."),
    ("Какие значения будут напечатаны сначала из origin/main, затем с диска?", "150 и 120", "150 и 150", "Полученная ссылка указывает на новый снимок. Рабочий файл остаётся в состоянии локальной main до применения изменений."),
    ("""git remote -v
git fetch origin
git log --oneline HEAD..origin/main
git diff HEAD origin/main -- rate""",
     "Сначала проверь адрес. Затем получи новые объекты и посмотри коммиты, которые достижимы из origin/main, но пока отсутствуют в истории HEAD. Последняя команда сравнивает содержимое файла в двух снимках. При независимых правках с обеих сторон сюда попадут различия обеих линий."),
    [
        ("Локальная ветка и состояние сервера", "В /lab находится рабочая копия. Условный коллега работает в /tmp/peer. Обе копии обмениваются коммитами через общий репозиторий /tmp/team.git. Имя origin — локальная настройка адреса. Ссылка origin/main в /lab отражает последнее известное этой копии состояние серверной ветки. Команда git status не запрашивает сервер заново."),
        ("Получение изменений", "Проверь адрес через git remote -v и выполни git fetch origin. При обычной настройке fetch загружает объекты и обновляет ссылки origin/*. Рабочее дерево, индекс и текущая main остаются прежними. Сравни cat rate, git show HEAD:rate и git show origin/main:rate. Эти команды читают соответственно файл на диске, последний локальный снимок и полученный снимок сервера."),
        ("Обновление без расхождения", "Если HEAD является предком origin/main, обновление сводится к перемещению указателя ветки вперёд. Команда git merge --ff-only origin/main выполнит такое обновление на текущей ветке. Если на обеих сторонах есть собственные коммиты, команда откажется создавать слияние. Посмотри git log --oneline HEAD..origin/main и обратный диапазон origin/main..HEAD, чтобы увидеть изменения каждой стороны."),
        ("Отслеживаемая ветка", "Для продолжения работы над удалённой веткой создай локальную ветку от полученной ссылки. Например, git switch --track origin/feature создаёт feature и настраивает связь с origin/feature, если локальной feature ещё нет. Имя ветки возьми из git branch -r. Связь с upstream задаёт базу сравнения для git status. Она сама по себе не синхронизирует изменения."),
        ("Первая публикация", "Перед отправкой проверь имя текущей ветки, состав коммитов и подготовленные изменения. Команда git push -u origin feature публикует локальную ветку feature и при успехе настраивает upstream. В отправку попадают коммиты. Файл, который ты только отредактировал или добавил в индекс, ещё не входит в историю. Для проверки серверной ссылки можно использовать git ls-remote --heads origin."),
        ("Причина отказа push", "Если коллега успел опубликовать коммит, которого нет в твоей истории, обычный push может быть отклонён как non-fast-forward. Принудительное перемещение общей ссылки способно убрать изменения коллеги из истории ветки. Сначала выполни fetch и определи точку расхождения. Повтор push без изменения истории оставит ту же проблему."),
        ("Локальные неопубликованные коммиты", "Когда собственные коммиты ещё не используются другими разработчиками, их можно перенести поверх обновлённой origin/main через git rebase origin/main. После переноса проверь файлы, тесты и граф. Если серверная ветка за это время не изменилась, новый локальный снимок продолжает её историю и допускает обычный push."),
        ("Общая опубликованная история", "При необходимости сохранить обе линии разработки выполни git merge origin/main из своей ветки. Разреши возможные конфликты и проверь результат. Коммит слияния содержит ссылки на обе истории. После отправки сравни локальный идентификатор с серверной ссылкой. Если сервер снова продвинулся, получи новые изменения перед следующим решением."),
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
     "Коллега обновил main в общем репозитории. Получи его коммит и обнови локальную ссылку origin/main. Останься на чистой main без применения изменений. На сервер ничего не отправляй.\nПример\norigin/main:rate → 150\nmain:rate и рабочий rate → 120",
     "Сравни две локальные ссылки до и после получения данных.",
     "После fetch прочитай git show origin/main:rate и cat rate.",
     "git fetch origin",
     unchanged + """test "$(git rev-parse HEAD)" = "$(git rev-parse stable)" && test "$(cat rate)" = 120""", peer_update)

task("advance","Забрать тариф без дополнительного коммита",
     "Твоя main отстаёт от общей на один коммит. Обнови её до того же коммита и останься на чистой main. Сохрани историю сервера, дополнительный коммит не нужен.\nПример\nmain и origin/main указывают на один коммит\nНа диске rate = 150",
     "Твоя история полностью входит в историю коллеги.",
     "Получи origin/main и разреши только fast-forward.",
     "git fetch origin\ngit merge --ff-only origin/main",
     unchanged + """test "$(git rev-parse HEAD)" = "$peer" && test "$(cat rate)" = 150""", peer_update)

task("publish","Отправить ветку на ревью",
     "Ты уже в локальной ветке receipt. Опубликуй её текущий коммит в origin под именем receipt. Настрой отслеживание origin/receipt, останься на чистой receipt. Обе main сохрани без изменений.\nПример\nВетка receipt → currency = RUB\nЕё upstream → origin/receipt",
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
     "В твоей main один неопубликованный коммит добавляет currency. Коллега уже отправил изменение rate в общую main. Перенеси свой коммит поверх его версии и опубликуй обычным push. Оставь чистую main без коммита слияния.\nПример\nВ обеих main → rate = 150, currency = RUB\nЕдинственный родитель вершины → коммит коллеги",
     "Сначала изучи расходящиеся истории. Изменения затрагивают разные файлы.",
     "После fetch используй rebase на полученную ветку, проверь журнал и отправь результат обычным push.",
     "git fetch origin\ngit rebase origin/main\ngit push origin main",
     published + """test "$(git show -s --format=%P HEAD)" = "$peer" """,local_change+peer_update)

task("track","Продолжить работу коллеги",
     "Коллега создал в origin ветку discount. Получи её и создай одноимённую локальную ветку на том же коммите. Перейди в неё и настрой отслеживание. Сохрани обе main без изменений.\nПример\nТекущая ветка → discount\nUpstream → origin/discount\nФайл discount → 10",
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
     "Твой коммит с валютой уже опубликован под именем reviewed. Коллега обновил общую main. В локальной main создай коммит слияния и отправь его в origin/main. Не переписывай ни одну линию истории. Оставь reviewed на старом месте и рабочее дерево чистым.\nПример\nПервый родитель → твой исходный коммит, второй → коммит коллеги\nИтог → rate = 150, currency = RUB",
     "Код-ревью ссылается на прежний идентификатор твоего коммита. Проверь родителей через git show -s --format=%P HEAD.",
     "Получи изменения, оставайся в main и объедини её с origin/main через merge.",
     "git fetch origin\ngit merge --no-edit origin/main\ngit push origin main",
     published + """test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/reviewed)" = "$(cat /tmp/local-id)"
test "$(git show -s --format=%P HEAD)" = "$(cat /tmp/local-id) $peer" """,
     local_change+"git push -q origin HEAD:refs/heads/reviewed\n"+peer_update)
