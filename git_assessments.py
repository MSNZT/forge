"""Git assessments run in disposable repositories. All remotes are container-local."""
from functools import partial
from backend.git_workshop import base, remote
import terminal_assessments

bank = {}
pair = partial(terminal_assessments.pair, bank)
attach = partial(terminal_assessments.attach, bank)

clean = """test -z "$(git status --porcelain)" || { echo 'Проверь рабочую папку и индекс'; exit 1; }
"""
main = """test "$(git branch --show-current)" = main
"""
unchanged = main + clean + """test "$(git rev-parse main)" = "$(git rev-parse stable)"
"""

pair(9, base + """echo 130 > rate
git add rate
echo 145 > rate
echo RUB > currency
""",
    ("Что уйдёт в релиз",
     "Файл rate менялся и до, и после подготовки к коммиту. Сохрани в /tmp/versions три строки в таком порядке — содержимое rate в HEAD, в индексе и в рабочей папке. Оставь репозиторий без изменений.",
     "{ git show HEAD:rate; git show :rate; cat rate; } > /tmp/versions",
     main + """printf '120\\n130\\n145\\n' | cmp - /tmp/versions
test "$(git rev-parse HEAD)" = "$(git rev-parse stable)"
test "$(git show :rate)" = 130
test "$(cat rate)" = 145
test "$(cat currency)" = RUB
test "$(git status --porcelain)" = $'MM rate\\n?? currency'"""),
    ("Выпустить проверенную правку",
     "Зафиксируй в main одним коммитом только уже подготовленный вариант rate. Сохрани более позднюю рабочую правку rate и новый файл currency вне индекса. Других изменений не вноси.",
     "git commit -m 'publish reviewed rate'",
     main + """test "$(git show -s --format=%P HEAD)" = "$(git rev-parse stable)"
test "$(git diff --name-only stable HEAD)" = rate
test "$(git show HEAD:rate)" = 130
test "$(cat rate)" = 145
test "$(cat currency)" = RUB
test "$(git status --porcelain)" = $' M rate\\n?? currency'"""))

conflict = base + """echo 'limit=10 retries=1' > api.conf
git add api.conf && git commit -qm defaults
git switch -qc retry
echo 'limit=10 retries=3' > api.conf
git commit -qam 'retry temporary errors'
git tag incoming
git switch -q main
echo 'limit=25 retries=1' > api.conf
git commit -qam 'increase limit'
git tag capacity
git merge --no-edit retry || test -f .git/MERGE_HEAD
git hash-object api.conf > /tmp/conflict-hash
"""
pair(80, conflict,
    ("Отчёт о конфликте",
     "В main остановилось слияние retry. Сохрани в /tmp/review три строки api.conf без маркеров. Сначала общий предок, затем текущая сторона и входящая. Не редактируй файл и не завершай слияние.",
     "for stage in 1 2 3; do git show :$stage:api.conf; done > /tmp/review",
     main + """test "$(git rev-parse HEAD)" = "$(git rev-parse capacity)"
test "$(git rev-parse MERGE_HEAD)" = "$(git rev-parse incoming)"
test "$(git status --porcelain)" = 'UU api.conf'
git hash-object api.conf | cmp - /tmp/conflict-hash
{ git show capacity^:api.conf; git show capacity:api.conf; git show incoming:api.conf; } | cmp - /tmp/review"""),
    ("Объединить настройки клиента",
     "В main заверши начатое слияние с retry. Выбери больший limit и большее retries из двух сторон. Сохрани формат одной строки и порядок параметров. Оставь ветку retry, тариф и остальные файлы без изменений. Рабочая папка должна быть чистой.",
     """echo 'limit=25 retries=3' > api.conf
git add api.conf
git commit -qm 'combine capacity and retries'""",
     main + clean + """test ! -e .git/MERGE_HEAD
test "$(git rev-parse retry)" = "$(git rev-parse incoming)"
test "$(git show -s --format=%P HEAD)" = "$(git rev-parse capacity) $(git rev-parse incoming)"
test "$(git diff --name-only capacity HEAD)" = api.conf
echo 'limit=25 retries=3' | cmp - api.conf"""))

peer = remote + """git -C /tmp/peer switch -qc discount
echo 99 > /tmp/peer/rate
git -C /tmp/peer commit -qam 'discount'
git -C /tmp/peer push -q origin discount
git -C /tmp/peer rev-parse HEAD > /tmp/proposal
"""
server = """tip=$(cat /tmp/proposal)
test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/discount)" = "$tip"
test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/main)" = "$(git rev-parse stable)"
test "$(git rev-parse main)" = "$(git rev-parse stable)"
"""
pair(146, peer,
    ("Проверить предложение коллеги",
     "В origin появилась ветка discount. Обнови локальную ссылку origin/discount и сохрани её версию rate в /tmp/proposed. Не создавай локальную ветку discount. Останься на чистой main, общий репозиторий не меняй.",
     "git fetch origin\ngit show origin/discount:rate > /tmp/proposed",
     unchanged + server + """test "$(git rev-parse origin/discount)" = "$tip"
test -z "$(git branch --list discount)"
git show "$tip:rate" | cmp - /tmp/proposed
test "$(git --git-dir=/tmp/team.git branch --format='%(refname:short)')" = $'discount\\nmain'"""),
    ("Ответ на предложение",
     "Коллега опубликовал discount в origin. От её вершины создай локальную ветку counter. Одним коммитом измени только rate на 105. Отправь counter в origin и настрой отслеживание origin/counter. Останься в чистой counter. Не меняй main и discount.",
     """git fetch origin
git switch -c counter --no-track origin/discount
echo 105 > rate
git commit -qam 'adjust offer'
git push -u origin counter""",
     clean + server + """test "$(git branch --show-current)" = counter
test "$(git show -s --format=%P HEAD)" = "$tip"
test "$(git rev-parse --abbrev-ref '@{u}')" = origin/counter
test "$(git --git-dir=/tmp/team.git rev-parse refs/heads/counter)" = "$(git rev-parse HEAD)"
test "$(git diff --name-only "$tip" HEAD)" = rate
echo 105 | cmp - rate"""))

lost = base + """git switch -qc pricing
echo 160 > rate
git commit -qam 'approved rate'
git rev-parse HEAD > /tmp/approved-id
echo 170 > rate
echo Monday > memo
git add rate memo
git commit -qm 'next experiment'
git rev-parse HEAD > /tmp/experiment-id
git switch -q main
git branch -D pricing
"""
pair(112, lost,
    ("Сохранить согласованную версию",
     "До удаления ветки pricing в ней были коммиты approved rate и next experiment. Создай ветку approved на исходном коммите approved rate. Не переноси изменения в main. Останься в чистой main.",
     "git reflog --oneline\ngit branch approved 'HEAD@{2}'",
     unchanged + 'git rev-parse refs/heads/approved | cmp - /tmp/approved-id'),
    ("Восстановить два разных снимка",
     "Ветка pricing удалена. Восстанови её на исходной вершине next experiment. В main добавь один коммит с файлом rate из более раннего approved rate и файлом memo из next experiment. Останься в чистой main.",
     """git reflog --oneline
git branch pricing 'HEAD@{1}'
git restore --source=pricing^ -- rate
git restore --source=pricing -- memo
git add rate memo
git commit -qm 'restore approved rate with memo'""",
     main + clean + """git rev-parse refs/heads/pricing | cmp - /tmp/experiment-id
test "$(git show -s --format=%P HEAD)" = "$(git rev-parse stable)"
test "$(git ls-tree --name-only HEAD)" = $'memo\\nrate'
git show "$(cat /tmp/approved-id):rate" | cmp - rate
git show pricing:memo | cmp - memo"""))

patches = base + """git switch -qc billing
echo RUB > currency
git add currency && git commit -qm 'currency support'
echo WIP > report
git add report && git commit -qm 'draft report'
echo 135 > rate
git commit -qam 'update rate'
git tag proposal
git switch -q main
echo live > mode
git add mode && git commit -qm 'production mode'
git tag release
"""
pair(113, patches,
    ("Разница для ревью",
     "В /tmp/files запиши по одному пути на строку в алфавитном порядке. Нужны только файлы, изменённые в billing с момента расхождения с main. Сохрани обе ветки и чистую main.",
     "git diff --name-only main...billing | sort > /tmp/files",
     main + clean + """test "$(git rev-parse billing)" = "$(git rev-parse proposal)"
test "$(git rev-parse main)" = "$(git rev-parse release)"
printf 'currency\\nrate\\nreport\\n' | cmp - /tmp/files"""),
    ("Два исправления без черновика",
     "В main перенеси из billing изменения currency support и update rate именно в этом порядке двумя отдельными коммитами. Не включай draft report. Сохрани исходную billing и локальный mode, оставь main чистой.",
     "git cherry-pick billing~2 billing",
     main + clean + """test "$(git rev-parse billing)" = "$(git rev-parse proposal)"
test "$(git show -s --format=%P HEAD^)" = "$(git rev-parse release)"
test "$(git show -s --format=%P HEAD)" = "$(git rev-parse HEAD^)"
test "$(git diff --name-only release HEAD^)" = currency
test "$(git diff --name-only HEAD^ HEAD)" = rate
git show proposal:rate | cmp - rate
git show proposal:currency | cmp - currency"""))

def history(first_bad):
    return base + f"""for i in 1 2 3 4 5 6 7 8; do
    echo "$i" >> notes
    if test "$i" = {first_bad}; then echo 175 > rate; fi
    git add notes rate && git commit -qm "batch $i"
done
git tag published
echo 'test "$(cat rate)" = 120' > /tmp/check-price
"""
bisect = """git bisect start main stable
git bisect run bash /tmp/check-price
"""
preserved = clean + """test ! -e .git/BISECT_START
test "$(git rev-parse main)" = "$(git rev-parse published)"
"""
pair(114, history(3),
    ("Две стороны регрессии",
     "Между stable и main изменилась цена. Проверка bash /tmp/check-price отличает исправную версию от сломанной. В /tmp/bounds запиши два полных хеша на отдельных строках — последний хороший, затем первый плохой. Заверши поиск и вернись в чистую main без новых коммитов.",
     bisect + """git rev-parse refs/bisect/bad^ refs/bisect/bad > /tmp/bounds
git bisect reset""",
     main + preserved + 'git rev-parse published~6 published~5 | cmp - /tmp/bounds'),
    ("Подготовить исправление без потери записей",
     "Команда bash /tmp/check-price показывает регрессию между stable и main. Сохрани полный хеш первого плохого коммита одной строкой в /tmp/bad-id. От текущей вершины main создай fix-price. Одним коммитом верни исправный rate и сохрани все записи notes, включая строку из плохого коммита. Заверши поиск. Оставь чистую fix-price, не меняй main.",
     bisect + """git rev-parse refs/bisect/bad > /tmp/bad-id
git bisect reset
git switch -c fix-price
git restore --source="$(cat /tmp/bad-id)^" -- rate
git add rate
git commit -qm 'restore rate and keep notes'""",
     preserved + """git rev-parse published~1 | cmp - /tmp/bad-id
test "$(git branch --show-current)" = fix-price
test "$(git show -s --format=%P HEAD)" = "$(git rev-parse published)"
test "$(git diff --name-only main HEAD)" = rate
git show stable:rate | cmp - rate"""),
    exam_setup=history(7))
