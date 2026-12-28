"""First DevOps lesson. One executable local release with reversible state."""
from .spec import module, task, write

tool = r'''#!/bin/bash
set -eu
current=$(cat current)
case "${1:-}" in
  status)
    echo "active=$current"
    cat releases/"$current"
    ;;
  history) cat releases.log ;;
  probe)
    target=${2:-$current}
    case "$target" in v1|v2|v3) ;; *) echo "Укажи v1, v2 или v3"; exit 2;; esac
    echo "$target" >> probes.log
    echo "probe ${2:-active} $target" >> actions.log
    # Smoke check for the lesson fixture.
    if grep -qx 'catalog=ready' "releases/$target"; then
      echo "$target /catalog 200"
    else
      echo "$target /catalog 503"
      exit 1
    fi
    ;;
  switch)
    case "${2:-}" in v1|v2|v3) ;; *) echo "Укажи v1, v2 или v3"; exit 2;; esac
    echo "switch $2" >> actions.log
    echo "$2" > current.new
    mv current.new current
    echo "$current -> $2" >> releases.log
    echo "active=$2"
    ;;
  *) echo 'Команды: status, history, probe [версия], switch версия'; exit 2;;
esac'''
setup = "\n".join([write("release",tool),"chmod +x release","mkdir releases",
    write("releases/v1","catalog=ready"), write("releases/v2","catalog=missing"),
    write("releases/v3","catalog=ready"),write("current","v2"),
    write("releases.log","initial -> v1\nv1 -> v2"),"touch probes.log"])

module(104,"DevOps","Зачем команде DevOps",
    "Проследи путь изменения от разработчика до покупателя, найди неудачный выпуск и верни рабочую версию.",
    """В 10:00 магазин выпустил новую версию. В 10:02 поддержка получила первую жалобу. На компьютере разработчика каталог открывается, на сервере процесс работает, а покупатель не видит товары. Кто должен разобраться? Если программист отвечает только за код, а администратор только за процесс, магазин может простоять весь день.

DevOps — подход к совместной работе разработки и эксплуатации. Команда договаривается, как проверять изменение, кто принимает решение о выпуске, по каким признакам заметить сбой и как восстановить работу. DevOps-инженер помогает превратить эти договорённости в повторяемые действия. Например, настраивает автоматические проверки и выдаёт команде один понятный способ развернуть уже проверенную версию.

Путь новой функции начинается с изменения в Git. Автоматическая сборка и проверки после изменения называются непрерывной интеграцией, CI. Результат сборки, например готовый файл программы или образ контейнера, называют артефактом. При непрерывной доставке, CD, этот результат можно предсказуемо довести до работающей среды. Решение о публикации может оставаться за человеком.

Даже успешно собранная версия может оказаться непригодной. В нашем магазине в поставку v2 забыли добавить каталог. Проверка процесса покажет, что программа жива. Короткая проверка основного действия покупателя, или smoke test, обнаружит недоступность каталога. Заранее договоримся о критерии. В этой модели 200 означает, что каталог открылся, 503 — что он недоступен.

Теперь попробуй сам. Справа запусти лабораторию. Введи ./release status и нажми Enter. Начальные символы ./ означают «взять программу из текущей папки». Слово status говорит, что нужно показать активную версию. ./release history выводит историю. Попробуй ./release probe v1, затем ./release probe v2. Эти команды не переключают магазин.

Чтобы вернуть прежнюю версию, сначала проверь её, затем выполни ./release switch v1 и проверь ./release probe уже без номера. Это откат. Если версия успела поменять формат данных, одного переключения может не хватить. На нашей первой смене данные совместимы. В следующем выпуске не допускай переключения, пока проверка кандидата не завершилась успешно.

Здесь команды выполняет настоящий Bash в контейнере. Состояние версий хранится в файлах. Учебная команда probe моделирует HTTP-ответ, поэтому нет риска уронить настоящий магазин. В следующих блоках ты увидишь реальные HTTP-запросы, образы, кластер и журналы. Linux понадобится, чтобы понимать, какой процесс запущен и откуда он читает файлы.""",
    ("./release status\n./release history\n./release probe",
     "В первой лаборатории активна v2. В истории видно переключение с v1 на v2. Последняя команда проверяет каталог именно у активной версии. Код 503 объясняет жалобу покупателя, но пока не доказывает, что нужно менять сервер."),
    "Почему после успешного отката смена ещё не закончена?",
    "Покупатели снова видят каталог. Теперь нужно выяснить, почему проверка пропустила отсутствие данных, и добавить такой сценарий до следующего выпуска.",
    env="linux",setup=setup)

def lab(slug,title,goal,note,hint,answer,check,extra=""):
    guard="\n".join(["set -e",write("/tmp/expected-release",tool),
        "cmp release /tmp/expected-release","grep -qx catalog=missing releases/v2",
        "grep -qx catalog=ready releases/v1","grep -qx catalog=ready releases/v3"])
    task(slug,title,goal,note,hint,answer,guard+"\n"+check,extra)

lab("inspect","Какая версия сломалась",
    "Выполни ./release status и ./release history. Сохрани полный вывод status в файл status.txt, а history в history.txt. Версии не переключай.",
    "Знак > направляет вывод в файл. Посмотреть его можно через cat status.txt.",
    "После команды напиши > и имя файла.",
    "./release status > status.txt\n./release history > history.txt",
    'test "$(cat current)" = v2\ndiff <(./release status) status.txt\ndiff <(./release history) history.txt')
lab("compare","Что увидит покупатель",
    "Проверь v1 и v2 командой probe. Сохрани обе строки в report в этом порядке. Ничего не переключай. Ошибка второй проверки ожидаема.",
    "Один знак > создаёт файл заново. Два знака >> дописывают следующую строку.",
    "Сначала ./release probe v1 > report, затем добавь результат для v2.",
    "./release probe v1 > report\n./release probe v2 >> report || true",
    """test "$(cat current)" = v2
grep -qx v1 probes.log
grep -qx v2 probes.log
diff <(printf 'v1 /catalog 200\\nv2 /catalog 503\\n') report""")
lab("restore","Вернуть каталог",
    "На v2 клиенты видят 503. Проверь v1, переключи магазин обратно на v1 и выполни ./release probe > after.txt. Сохрани историю. Не редактируй файлы версий и саму программу.",
    "Проверка выбранной версии до отката и проверка активного адреса после него отвечают на разные вопросы.",
    "У switch должен быть номер, а у заключительного probe номера быть не должно.",
    "./release probe v1\n./release switch v1\n./release probe > after.txt",
    """test "$(cat current)" = v1
grep -qx 'v2 -> v1' releases.log
awk '/^probe v1 v1$/ {seen=1} /^switch v1$/ && seen {switched=1} /^probe active v1$/ && switched {ok=1} END {exit !ok}' actions.log
grep -qx 'v1 /catalog 200' after.txt""")
lab("gate","Не повторить аварию",
    "Напиши файл deploy. При запуске bash deploy v2 он должен проверить v2 и завершиться с ошибкой без переключения. Для исправной версии проверь её, переключи и проверь активную версию. Номер кандидата передаётся как первый аргумент. Проверка работает в отдельной копии.",
    "Открой nano deploy. Для сохранения нажми Ctrl+O и Enter, для выхода Ctrl+X. В Bash первый аргумент обозначают $1. Оператор && запускает следующую команду только после успеха предыдущей.",
    "Используй ./release probe \"$1\" && ./release switch \"$1\" && ./release probe.",
    """echo './release probe "$1" && ./release switch "$1" && ./release probe' > deploy""",
    """test -s deploy
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r deploy release releases "$dir"
cd "$dir"
echo v1 > current
touch probes.log releases.log
if bash deploy v2; then echo 'Неисправная версия прошла'; exit 1; fi
test ! -s releases.log
grep -qx v2 probes.log
for target in v3 v1; do
    : > probes.log
    : > actions.log
    bash deploy "$target"
    test "$(cat current)" = "$target"
    awk -v t="$target" '$0=="probe " t " " t {seen=1} $0=="switch " t && seen {switched=1} $0=="probe active " t && switched {ok=1} END {exit !ok}' actions.log
done""","echo v1 > current; echo 'v2 -> v1' >> releases.log")
