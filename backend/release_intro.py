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
    """В 10:00 команда обновила магазин. Через две минуты в поддержку написали первые покупатели. На странице нет товаров. Разработчик запускает программу у себя и видит каталог. Дежурный проверяет сервер и видит работающий процесс. Оба наблюдения верны. Какую проверку они упустили?

DevOps — подход к совместной работе разработки и эксплуатации. Команда отвечает за весь путь изменения до результата у пользователя. В магазине разработчик знает, какой ответ подтверждает наличие товаров. Дежурный знает, как безопасно сменить версию. Вместе они превращают эти знания в автоматическую проверку и способ восстановить магазин. DevOps-инженер помогает встроить это в повседневный выпуск.

Разработчик отправляет изменение в Git. При непрерывной интеграции (CI) команда часто объединяет изменения и автоматически проверяет сборку и поведение программы. Результат сборки называют артефактом. Это может быть исполняемый файл или образ контейнера. При непрерывной доставке (CD) проверенный артефакт можно повторяемым способом перенести в рабочую среду. Последнее решение о выпуске может принимать человек.

Здесь есть три версии. Команда ./release status показывает активную, а ./release history — предыдущие переключения. Начальные символы ./ указывают на программу в текущей папке. Короткую проверку главного действия покупателя называют smoke test. Выполни ./release probe v3. Так можно проверить кандидата, сохранив текущую версию для пользователей. Без номера probe проверяет именно активный каталог.

Сравни две вещи. Строка v2 /catalog 503 предназначена для человека, код завершения 1 — для следующей команды. Напечатай echo $? сразу после probe. Код 0 означает успех проверки. Знак > записывает вывод в новый файл или заменяет его содержимое, >> добавляет строки. Даже если проверка вернула ошибку, напечатанная строка останется в файле.

Восстановление прежней рабочей версии называют откатом. Проверь кандидата, переключи версию через ./release switch с её номером, затем проверь активный каталог. Для автоматизации передай номер первым аргументом скрипта. Внутри Bash его значение доступно как "$1". Оператор && запускает следующий шаг только после успеха предыдущего. Если плохой кандидат остановил сценарий до переключения, защита сработала.

На этом стенде настоящий Bash меняет файлы, а probe моделирует HTTP по состоянию каталога. Здесь версии используют совместимые данные. Если бы v2 удалила колонку, которую читает v1, простого переключения могло бы не хватить. Поэтому команда планирует и проверяет возврат до публикации.""",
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
    "В каталоге /lab выполни ./release status и ./release history. Сохрани их полный стандартный вывод в разные файлы status.txt и history.txt без дополнительных подписей. Активную версию оставь прежней.\nПример\nВ status.txt две строки\nactive=v2\ncatalog=missing\nПоследняя строка history.txt → v1 -> v2",
    "Знак > направляет вывод в файл. Посмотреть его можно через cat status.txt.",
    "После команды напиши > и имя файла.",
    "./release status > status.txt\n./release history > history.txt",
    'test "$(cat current)" = v2\ndiff <(./release status) status.txt\ndiff <(./release history) history.txt')
lab("compare","Что увидит покупатель",
    "С помощью ./release probe ВЕРСИЯ проверь сначала v1, затем v2. Запиши обе строки вывода в report в этом порядке. Не переключай магазин. Отказ второй проверки ожидаем, сохрани и её вывод.\nПример\nСодержимое report\nv1 /catalog 200\nv2 /catalog 503",
    "Один знак > создаёт файл заново. Два знака >> дописывают следующую строку.",
    "Сначала ./release probe v1 > report, затем добавь результат для v2.",
    "./release probe v1 > report\n./release probe v2 >> report || true",
    """test "$(cat current)" = v2
grep -qx v1 probes.log
grep -qx v2 probes.log
diff <(printf 'v1 /catalog 200\\nv2 /catalog 503\\n') report""")
lab("restore","Вернуть каталог",
    "Верни доступ к каталогу через ./release. Сначала проверь кандидата v1, затем переключи активную версию на него. После переключения вызови probe без номера версии, запиши вывод в after.txt. Сохрани историю, файлы версий и программу.\nПример\nВ истории появился переход v2 -> v1\nВ after.txt одна строка → v1 /catalog 200",
    "Проверка выбранной версии до отката и проверка активного адреса после него отвечают на разные вопросы.",
    "У switch должен быть номер, а у заключительного probe номера быть не должно.",
    "./release probe v1\n./release switch v1\n./release probe > after.txt",
    """test "$(cat current)" = v1
grep -qx 'v2 -> v1' releases.log
awk '/^probe v1 v1$/ {seen=1} /^switch v1$/ && seen {switched=1} /^probe active v1$/ && switched {ok=1} END {exit !ok}' actions.log
grep -qx 'v1 /catalog 200' after.txt""")
lab("gate","Не повторить аварию",
    "Создай файл deploy для запуска bash deploy ВЕРСИЯ. Через ./release проверь кандидата из первого аргумента. При отказе верни ненулевой код без переключения. При успехе переключись, проверь активную версию без явного номера и верни результат этой проверки. Скрипт проверяется на отдельной копии.\nПример\nАктивна v1, bash deploy v2 → ошибка, остаётся v1\nbash deploy v3 → проверка v3, переключение, проверка активной версии",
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

lab(
    "entry",
    "Проверка кандидата",
    "Проверь кандидата v3 командой ./release probe v3 и запиши её строку вывода в result. Не переключай активную версию, оставь current равным v2. Сохрани файлы релизов и журнал probe.\\nПример\\nВ result строка v3 /catalog 200, в current по-прежнему v2.",
    "Проверка кандидата не обязана менять активную версию.",
    "Используй ./release probe v3 и перенаправление в result.",
    "./release probe v3 > result",
    """test "$(cat current)" = v2
grep -qx v3 probes.log
grep -qx 'v3 /catalog 200' result""",
)
lab(
    "exam",
    "Выпуск исправной версии",
    "Активна сломанная версия v2. Проверь кандидата v3, переключи активную версию на v3, затем проверь активный каталог без номера версии и сохрани его строку в after.txt. Сохрани историю выпуска.\\nПример\\ncurrent=v3, releases.log содержит v2 -> v3, after.txt содержит v3 /catalog 200.",
    "Сначала проверка кандидата, затем переключение и проверка активного адреса.",
    "Последовательно выполни probe v3, switch v3 и probe > after.txt.",
    "./release probe v3\n./release switch v3\n./release probe > after.txt",
    """test "$(cat current)" = v3
grep -qx 'v2 -> v3' releases.log
grep -qx 'v3 /catalog 200' after.txt""",
)
