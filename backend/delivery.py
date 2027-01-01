from .spec import module, task

module(
    31,
    "Доставка и наблюдаемость",
    "CI, релиз и откат",
    "Собери локальный конвейер и откажись от выпуска при ошибках.",
    """Система CI запускает команды в заданном окружении и оценивает их статусы. Строка FAILED, напечатанная программой, сама по себе не меняет код выхода. Если после падения проверок безусловно выполнить echo done, сценарий может завершиться успешно. На стенде запусти bash pipeline.sh и сразу проверь echo $?. Отдельно установи, что произошло с файлом сборки после неудачи.

Артефакт — готовый результат сборки, например архив или бинарный файл. Привяжи его к конкретному коммиту, зафиксируй версии зависимостей и проверь содержимое. После проверки используй именно этот экземпляр на следующих этапах. Повторная сборка из той же ветки может включить новые зависимости или другой коммит. Контрольная сумма позволяет проверить совпадение байтов с доверенным образцом.

При постепенном выпуске новая версия сначала получает часть запросов. До переключения проверь её готовность. Сравни долю ошибок и задержки на сопоставимых запросах за один период. При ухудшении верни трафик на предыдущую версию. Для отката нужна совместимость данных. Если новая версия уже удалила столбец, который читает старая, возвращения старого кода недостаточно. Изменения схемы разбивают на совместимые этапы.

В заготовке pipeline.sh используется set -euo pipefail. Опция -u помогает заметить обращение к незаданной переменной, pipefail передаёт ошибку из конвейера. Опция -e имеет исключения, в том числе для проверок в if и команд слева от ||. Явно укажи, при каком результате разрешена публикация. Все этапы выполняются локально в контейнере. Ни одна учебная команда не публикует сборку во внешнюю инфраструктуру.""",
    (
        'set -o pipefail\nbash tests.sh 2>&1 | tee tests.log',
        "В задании с тестами 2>&1 объединяет сообщения об ошибках и обычный вывод, а tee отправляет их на экран и в файл. С pipefail падение тестов даст ошибку всего конвейера. Здесь это последняя команда скрипта. Если добавить в конец успешный echo без обработки ошибки, он может скрыть сбой.",
    ),
    "Почему повторная сборка после теста может привести к выпуску другого кода?",
    "Мог измениться тег базового образа, набор зависимостей или содержимое контекста. Выпускай проверенный артефакт.",
)


def pipe(slug, title, goal, note, hint, answer, check, setup=""):
    task(
        slug,
        title,
        goal,
        note,
        hint,
        "set -euo pipefail\n" + answer,
        check,
        setup,
        "pipeline.sh",
        "#!/usr/bin/env bash\nset -euo pipefail\n# Шаги конвейера\n",
    )


pipe(
    "lint",
    "Синтаксис до выпуска",
    "В pipeline.sh проверь синтаксис app.sh без запуска приложения. При успехе создай marker с одной строкой ok и заверши с кодом 0. При синтаксической ошибке верни ненулевой код и не создавай marker.\nПример\na=1 → ok в marker\nif true → ошибка, marker отсутствует",
    "Синтаксическая проверка не выполняет бизнес-логику. Она позволяет быстро отсеять повреждённый код.",
    "Используй bash -n.",
    "bash -n app.sh\necho ok > marker",
    """d=$(mktemp -d); cp pipeline.sh "$d"; cd "$d"
echo 'touch unexpected' > app.sh
bash pipeline.sh && test ! -e unexpected && grep -qx ok marker || exit 1
rm marker; echo 'if true' > app.sh
! bash pipeline.sh && test ! -f marker""",
    "echo 'a=1' > app.sh",
)
pipe(
    "pytest",  # Stable ID for saved progress and links.
    "Не потерять ошибку",
    "В pipeline.sh запускай готовый сценарий bash tests.sh из текущего каталога. Стандартный вывод тестов одновременно передай в stdout и запиши в tests.log текущего запуска. Падение теста должно завершать сценарий с ошибкой, даже если запись лога удалась.\nПример\nВсе тесты прошли → passed на экране и в файле, код 0\nТест упал → failed в обоих местах, код не равен 0",
    "tee обычно успешно завершается даже при ошибке процесса слева.",
    "Включи pipefail до канала.",
    "bash tests.sh | tee tests.log",
    """d=$(mktemp -d); cp pipeline.sh "$d"; cd "$d"
echo 'echo passed' > tests.sh
bash pipeline.sh > out && grep -q passed tests.log && grep -q passed out || exit 1
echo 'echo failed; exit 1' > tests.sh
! bash pipeline.sh > out && grep -qx failed out && cmp out tests.log && ! grep -q passed tests.log""",
    "echo 'echo passed' > tests.sh",
)
pipe(
    "artifact",
    "Белый список сборки",
    "В pipeline.sh собери gzip-архив release.tgz с двумя файлами. Сохрани их относительные пути и содержимое. Не изменяй исходное дерево и не включай дополнительные записи каталогов.\nПример\nСписок архива в любом порядке → VERSION и src/app.sh\n.env и src/tmp остаются только на диске",
    "Разрешённый список содержимого удобнее растущего списка исключений.",
    "Перечисли нужные файлы после -czf.",
    "tar -czf release.tgz src/app.sh VERSION",
    r"""bash pipeline.sh && diff <(printf 'VERSION\nsrc/app.sh\n') <(tar -tzf release.tgz|sort) && tar -dzf release.tgz && test -f .env""",
    "mkdir src; echo ok > src/app.sh; touch src/tmp .env; echo v7 > VERSION",
)
pipe(
    "checksum",
    "Проверка артефакта",
    "В pipeline.sh сверь release.bin с доверенным файлом SUMS. При совпадении скопируй точные байты в deployed.bin. При несовпадении сохрани предыдущий deployed.bin и верни ненулевой код. Не перезаписывай SUMS.\nПример\nСначала проверен v2 → опубликован v2\nЗатем release.bin испорчен → ошибка, по-прежнему опубликован v2",
    "Не вычисляй новый эталон из доставленного артефакта. SUMS уже получен из доверенного источника.",
    "Запусти sha256sum -c до копирования.",
    "sha256sum -c SUMS\ncp release.bin deployed.bin",
    """d=$(mktemp -d); cp pipeline.sh "$d"; cd "$d"
echo v2 > release.bin; sha256sum release.bin > SUMS
bash pipeline.sh && grep -qx v2 deployed.bin || exit 1
echo corrupt > release.bin
! bash pipeline.sh && grep -qx v2 deployed.bin""",
    "echo v2 > release.bin; sha256sum release.bin > SUMS",
)
pipe(
    "switch",
    "Переключение выпуска",
    "Первый аргумент pipeline.sh задаёт имя каталога релиза. Если в его файле status есть отдельная строка ready, замени current относительной символической ссылкой на этот каталог. Подготовь новую ссылку до замены. При отсутствии готовности верни ошибку и сохрани прежнюю цель.\nПример\ncurrent указывает на v1\nbash pipeline.sh v2 при fail → остаётся v1\nbash pipeline.sh v3 при ready → теперь v3",
    "Подготовка новой ссылки отдельно и rename в том же каталоге сокращают окно отсутствия current.",
    "Используй временную ссылку и GNU mv -T.",
    """grep -qx ready "$1/status"
ln -s -- "$1" ".next-$$"
mv -Tf ".next-$$" current""",
    """d=$(mktemp -d); cp pipeline.sh "$d"; cd "$d"; mkdir v1 v2 v3; ln -s v1 current
echo fail > v2/status; echo ready > v3/status
! bash pipeline.sh v2 && test "$(readlink current)" = v1 && ! bash pipeline.sh absent && test "$(readlink current)" = v1 && bash pipeline.sh v3 && test "$(readlink current)" = v3""",
    "mkdir v1 v2; ln -s v1 current; echo ready > v2/status",
)
pipe(
    "canary",
    "Решение о раскатке",
    "В pipeline.sh прочитай три целых неотрицательных аргумента n, errors и p95 из $1, $2 и $3. Выведи одно слово с переводом строки. Здесь n — число запросов, errors — число ошибок, p95 — задержка в миллисекундах. Сначала при n меньше 1000 верни строку wait. При достаточной выборке верни rollback, если доля ошибок строго выше 1% или p95 строго выше 300 мс. Иначе верни promote.\nПример\nbash pipeline.sh 999 20 350 → wait\nbash pipeline.sh 1000 10 300 → promote\nbash pipeline.sh 1000 11 300 → rollback",
    "Порог определён для лабораторного сервиса. В рабочей системе выбирают ограничения на основе SLO, контрольной группы и окна наблюдения.",
    "Сравни errors*100 и n без округления.",
    """n=$1
errors=$2
p95=$3
if (( n < 1000 )); then
  echo wait
elif (( errors * 100 > n || p95 > 300 )); then
  echo rollback
else
  echo promote
fi""",
    r"""set -e
while read -r n errors p95 expected; do
  bash pipeline.sh "$n" "$errors" "$p95" </dev/null > result
  printf '%s\n' "$expected" | cmp - result
done <<'CASES'
999 20 350 wait
1000 11 300 rollback
1000 10 300 promote
1200 13 100 rollback
5000 0 301 rollback
2000 19 299 promote
0 0 0 wait
CASES""",
)

pipe(
    "entry",
    "Проверка файлов до сборки",
    "В pipeline.sh проверь синтаксис app.sh через bash -n и наличие непустого файла VERSION. Только если обе проверки прошли, создай marker с единственной строкой checked. При любой ошибке верни ненулевой код и не создавай marker.\nПример\napp.sh с корректным синтаксисом и VERSION → checked\nСинтаксическая ошибка или пустой VERSION → ошибка без marker",
    "Проверяй оба условия до создания отметки.",
    "Используй bash -n, test -s и set -e.",
    "bash -n app.sh\ntest -s VERSION\necho checked > marker",
    """d=$(mktemp -d); cp pipeline.sh "$d"; cd "$d"
echo 'echo ok' > app.sh; echo v1 > VERSION
bash pipeline.sh && grep -qx checked marker || exit 1
rm -f marker; echo 'if true' > app.sh
! bash pipeline.sh >/dev/null && test ! -e marker || exit 1
echo 'echo ok' > app.sh; : > VERSION
! bash pipeline.sh >/dev/null && test ! -e marker""",
    "echo 'echo ok' > app.sh; echo v1 > VERSION",
)

pipe(
    "exam",
    "Сверка артефакта перед выпуском",
    "В pipeline.sh сравни байты build.bin с доверенным эталоном expected.bin через cmp. При совпадении атомарно скопируй build.bin в deployed.bin через временный файл в текущем каталоге. При несовпадении верни ненулевой код и не меняй существующий deployed.bin. Временный файл удали в любом исходе.\nПример\nbuild.bin совпал → deployed.bin обновлён\nbuild.bin отличается → ошибка, старый deployed.bin сохранён",
    "Проверяй копию до переименования; ошибка cmp должна остановить выпуск.",
    "Скопируй build.bin во временный файл, затем cmp с expected.bin и mv -T.",
    """set -e
tmp=$(mktemp ./deployed.XXXXXX)
trap 'rm -f -- "$tmp"' EXIT
cp -- build.bin "$tmp"
cmp -s "$tmp" expected.bin
mv -T -- "$tmp" deployed.bin""",
    """d=$(mktemp -d); cp pipeline.sh "$d"; cd "$d"
echo old > deployed.bin
echo good > expected.bin; cp expected.bin build.bin
bash pipeline.sh && cmp build.bin deployed.bin && test -z "$(ls deployed.?????? 2>/dev/null)" || exit 1
echo bad > build.bin
! bash pipeline.sh >/dev/null && test "$(cat deployed.bin)" = good || exit 1""",
    "printf 'good\\n' > expected.bin; printf 'old\\n' > deployed.bin; printf 'good\\n' > build.bin",
)
