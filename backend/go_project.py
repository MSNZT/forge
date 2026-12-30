"""Go project exercises run from an empty /lab in the existing SDK image."""
from .spec import module, modules, task, tasks, write

module(88, "Go · проект", "От функции к программе",
       "Организуй пакеты, собери команду и проверь изменение цены собственным тестом.",
       """До этого функции пакета lab вызывались из тестов. Теперь у программы есть собственная точка входа. Отдели вычисления от запуска. Пакет с расчётами можно проверить без терминала. Команда получает вход, вызывает пакет и выводит результат. В начале каждого задания проверь через ls и cat, какие файлы уже существуют. Для редактирования в терминале используй nano, для сохранения Ctrl+O и Enter, для выхода Ctrl+X.

Файл go.mod находится в корне модуля. Его директива module задаёт начало путей импорта. Если файл ещё не создан, команда go mod init example.test/shop создаст его в текущем каталоге. Проверь выбранный путь через go list -m. Для каталога internal/price путь пакета будет example.test/shop/internal/price. Пакет из internal доступен только коду из дерева каталогов, корнем которого служит родитель internal.

В каталоге команды объяви package main и функцию main без параметров и результатов. Импорт делает доступными экспортируемые имена другого пакета. В примере модуль example.test/cafe предоставляет функцию menu.Name из internal/menu. Имя начинается с заглавной буквы, поэтому к нему можно обращаться из main. Для своего проекта возьми путь из go.mod и проверь имя функции в исходном файле пакета. Удали импорты, которые не используются.

Из корня модуля go run ./cmd/shop соберёт и сразу запустит команду. Если нужен исполняемый файл, используй go build -o shop ./cmd/shop, затем ./shop. Команда go test ./... запускает тесты пакетов в текущем дереве модуля. Файл price_test.go содержит функции с именами вида TestTotal и параметром t *testing.T. Успешная сборка подтверждает корректность программы с точки зрения компилятора. Ошибку в расчёте выявит тест, если в нём задан ожидаемый результат.""",
       ('''package main

import (
    "fmt"
    "example.test/cafe/internal/menu"
)

func main() {
    dish := menu.Name(7)
    fmt.Println(dish)
}''', "Если Name(7) вернёт «Суп», fmt.Println выведет Суп и перевод строки. Пакет fmt входит в стандартную библиотеку. Второй импорт указывает на каталог внутри проекта. Если заменить вызов на строку «Суп», при изменении меню программа продолжит печатать старое название."),
       "Что изменится, если переименовать Total в total?",
       "Внутри price функция останется доступной. Из пакета main обратиться к ней уже нельзя.",
       env="linux", setup="mkdir -p cmd/shop internal/price")

mod = write("go.mod", "module example.test/shop\n\ngo 1.24")
price = write("internal/price/price.go", """package price

func Total(unit, qty int) int {
    return unit * qty
}""")
main = write("cmd/shop/main.go", '''package main

import (
    "fmt"
    "example.test/shop/internal/price"
)

func main() {
    fmt.Println(price.Total(80, 3))
}''')

def project(slug, title, goal, note, hint, answer, check, setup=""):
    task(slug, title, goal, note, hint, answer, check, setup)
    entry = modules[-1]["items"][-1]
    for row in (entry, tasks[entry["id"]]):
        row.update(sdk=True, stack="Go · терминал · /lab")


project("init", "Адрес модуля",
        "В /lab создай модуль example.test/shop. Проверь имя через go list -m. Внешние зависимости не нужны.",
        "Модуль объединяет пакеты под общим путём.",
        "Запусти go mod init с именем модуля.",
        "go mod init example.test/shop\ngo list -m",
        'test -f go.mod && test "$(go list -m)" = example.test/shop')

project("package", "Пакет расчётов",
        "В internal/price/price.go создай пакет price и функцию Total(unit, qty int) int. Верни произведение. Модуль уже создан.",
        "Из другого пакета можно вызвать экспортированную функцию.",
        "Начни с package price и объяви func Total с большой буквы.", price,
        """set -e
test -f internal/price/price.go
test "$(go list -f '{{.Name}}' ./internal/price)" = price
"""+write("internal/price/forge_test.go", '''package price_test
import (
    "testing"
    "example.test/shop/internal/price"
)
func TestTotal(t *testing.T) {
    for _, v := range [][3]int{{80,3,240},{99,0,0},{7,11,77}} {
        if got:=price.Total(v[0],v[1]); got!=v[2] { t.Fatalf("Total(%d,%d) = %d, want %d",v[0],v[1],got,v[2]) }
    }
}''')+"\ngo test -count=1 ./internal/price", mod)

project("import", "Связать два пакета",
        "В cmd/shop/main.go вызови готовую функцию price.Total(80, 3) и выведи результат одной строкой. Путь модуля узнай из go.mod. Программа должна использовать результат функции, даже если изменится правило расчёта.",
        "Проверка подменит расчёт во временной копии. Константа 240 не пройдёт.",
        "Используй fmt.Println и импорт пакета internal/price через полный путь.", main,
        """set -e
test -f cmd/shop/main.go
test "$(go run ./cmd/shop)" = 240
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R cmd internal go.mod "$tmp/"
cd "$tmp"
"""+write("internal/price/price.go","package price\nfunc Total(unit,qty int) int { return unit*qty+17 }")+
        '\ntest "$(go run ./cmd/shop)" = 257', mod+"\n"+price)

project("build", "Доставка программы",
        "Собери готовую cmd/shop в исполняемый файл bin/shop. Убедись, что программа печатает 240 при запуске из другой папки.",
        "Бинарный файл можно запускать без go run и исходников.",
        "Создай каталог bin и укажи выходной файл через -o.",
        "mkdir -p bin\ngo build -o bin/shop ./cmd/shop\n(cd /tmp && /lab/bin/shop)",
        '''set -e
test -x bin/shop
go version -m bin/shop | grep -Fq 'example.test/shop/cmd/shop'
cd /tmp
test "$(/lab/bin/shop)" = 240''', mod+"\n"+price+"\n"+main)

correct = """package price
func Due(total int) int {
    if total >= 1000 { return total-100 }
    return total
}"""
project("boundary", "Поймать ошибку скидки",
        "Цена от 1000 рублей включительно уменьшается на 100. В internal/price/price_test.go напиши тесты Due для сумм ниже порога, ровно на пороге и выше. Проверка запустит их на правильной функции и трёх испорченных версиях.",
        "Важны входы, на которых правильное и ошибочное правила дают разные результаты.",
        "Возьми 999, 1000 и 1001. Вычисли ожидаемые суммы заранее.",
        write("internal/price/price_test.go",'''package price

import "testing"

func TestDue(t *testing.T) {
    for _, tc := range [][2]int{{999,999},{1000,900},{1001,901}} {
        if got := Due(tc[0]); got != tc[1] {
            t.Fatalf("Due(%d) = %d, want %d",tc[0],got,tc[1])
        }
    }
}'''),
        '''set -e
test -s internal/price/price_test.go
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/internal/price"
cp go.mod "$tmp/"
cp internal/price/price_test.go "$tmp/internal/price/"
cd "$tmp/internal/price"
'''+write("price.go",correct)+'''
go test -count=1 .
for condition in 'total > 1000' 'total >= 999' 'total == 1000'; do
    echo "package price
func Due(total int) int { if $condition {return total-100}; return total }" > price.go
    if go test -count=1 . > report 2>&1; then
        echo "Не обнаружена ошибка при условии $condition"; exit 1
    fi
    grep -q -- '--- FAIL: Test' report || { cat report; exit 1; }
done''', mod+"\n"+write("internal/price/price.go",correct))
