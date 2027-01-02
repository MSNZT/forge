"""Go project exercises run from an empty /lab in the existing SDK image."""
from .spec import module, modules, task, tasks, write

module(88, "Go · проект", "От функции к программе",
       "Организуй пакеты, собери команду и проверь изменение цены собственным тестом.",
       """В прошлых задачах редактор открывал один файл solution.go. Теперь понадобится несколько файлов в разных каталогах. Работа начинается в /lab. Команда pwd печатает текущий каталог, ls показывает его содержимое, cat go.mod выводит текст файла, если он существует. Путь ./cmd/shop отсчитывается от текущего каталога, а /lab/cmd/shop — от корня файловой системы. У каждой задачи своя исходная папка. Предыдущие решения переносить вручную не требуется.

Расширение .go обозначает файл исходного кода. Открой его командой nano и укажи путь, например nano internal/price/price.go. В редактор вводят код на Go, команды оболочки выполняют после выхода. Для сохранения нажми Ctrl+O и подтверди имя через Enter. Для выхода нажми Ctrl+X. Если каталог ещё не существует, сначала создай его командой mkdir -p с нужным путём. Флаг -p позволяет создать и промежуточные каталоги.

Модуль объединяет пакеты Go, у которых общий путь и список зависимостей. В его корне находится go.mod. Строка module задаёт имя модуля, а директива go указывает минимальную версию Go для него. Команда go mod init example.test/cafe создаёт go.mod в текущем каталоге. Адрес example.test/cafe служит именем в путях импорта. Для работы со своим локальным модулем регистрировать сайт не нужно. Если go.mod уже существует, посмотри имя через go list -m вместо повторной инициализации.

Обычные исходные файлы одного пакета лежат в одном каталоге и начинаются с одинакового объявления package. Пусть в каталоге internal/menu находится файл с объявлением package menu. Тогда в модуле example.test/cafe полный путь пакета будет example.test/cafe/internal/menu. Имя файла в этот путь не включается. Каталог internal ограничивает доступ. Импортировать этот пакет разрешено коду внутри дерева родительского каталога internal, здесь это корень проекта cafe.

Директива import указывает путь пакета. В самом коде к функции обращаются через имя пакета и точку. Функция Name доступна другим пакетам, поскольку её имя начинается с заглавной буквы. Функция name была бы доступна только внутри menu. Если компилятор сообщает undefined: menu.Name, проверь имя и регистр. Если он не находит сам пакет, сравни путь импорта с директивой module и каталогом.

Для исполняемой программы нужен пакет main с функцией main без параметров и возвращаемых значений. После инициализации пакетов Go вызывает эту функцию. Пример с menu.Name относится к отдельному модулю example.test/cafe. В задании справа другой проект, example.test/shop, и пакета menu там нет. Чтобы запустить пример, используй команды под ним в терминале. Пакет fmt входит в стандартную библиотеку. Импорт без использования приведёт к ошибке компиляции. Расположение программы в cmd — распространённое соглашение, а роль точки входа задают имена пакета и функции.

В заданиях про магазин сначала проверь наличие go.mod, cmd/shop/main.go и пакета internal/price. В первом задании каталог cmd/shop ещё пуст, поэтому запускать программу рано. Когда эти файлы готовы, из корня /lab команда go run ./cmd/shop собирает программу во временный файл и сразу запускает её. Если нужно сохранить результат сборки, используй go build -o bin/shop ./cmd/shop. После -o указывают выходной файл, последний аргумент выбирает пакет для сборки. Запустить готовую программу из корня проекта можно через ./bin/shop. Для запуска из другой папки укажи абсолютный путь /lab/bin/shop. Рабочий каталог процесса при этом останется тем, из которого ты запустил программу.

Команда go test ./... собирает и выполняет тесты пакетов из текущего каталога и его подкаталогов в модуле. Для проверки конкретного расчёта запускать всю программу не требуется. Создай файл с суффиксом _test.go рядом с кодом и объяви тот же пакет. Функцию с именем TestTotal и параметром t *testing.T вызовет тестовый инструмент. Через t тест сообщает о несовпадении. Метод t.Fatalf останавливает текущий тест и выводит сообщение об ошибке. По нему должно быть видно, какие данные дали неожиданный ответ.

Если доставка бесплатна начиная с 500 рублей, то заказ на 700 не отличит правильную проверку от ошибочного порога 499. Значение 499 выявит слишком раннее начало льготы. Значение 500 выявит строгое сравнение вместо включительного. Значение 501 отличит правило «начиная с 500» от «ровно 500». В каждом случае заранее вычисли ожидаемый результат по условию. Если получить его повторным вызовом проверяемой функции, обе стороны сравнения повторят одну и ту же ошибку.""",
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
        "Начни в /lab. Создай в этом каталоге файл go.mod с путём модуля example.test/shop. Внешние зависимости добавлять не нужно. Программа и исходные файлы пока не требуются.\nПример\nВывод go list -m в /lab → example.test/shop",
        "Модуль объединяет пакеты под общим путём.",
        "Запусти go mod init с именем модуля.",
        "go mod init example.test/shop\ngo list -m",
        'test -f go.mod && test "$(go list -m)" = example.test/shop')

project("package", "Пакет расчётов",
        "В /lab уже есть go.mod и каталог internal/price. Создай файл internal/price/price.go с пакетом price. Объяви доступную другим пакетам функцию Total(unit, qty int) int. Параметр unit задаёт цену единицы товара, qty — количество. Верни общую стоимость без печати в терминал.\nПример\nprice.Total(80, 3) → 240\nprice.Total(99, 0) → 0",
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
        "В модуле уже есть пакет internal/price. Создай исполняемую программу в cmd/shop/main.go. Вызови price.Total с аргументами 80 и 3. Напечатай только возвращённое число и перевод строки. При изменении реализации Total программа должна выводить новый результат без изменения main.go.\nПример\nС исходной функцией go run ./cmd/shop выводит 240",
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
        "Исходники магазина и go.mod уже готовы. Собери пакет ./cmd/shop в исполняемый файл /lab/bin/shop. Проверка запустит именно этот файл из /tmp. Он должен вывести число 240 без дополнительного текста. Требуется результат сборки Go с путём пакета example.test/shop/cmd/shop.\nПример\nИз /tmp запуск /lab/bin/shop выводит 240",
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
        "В пакете price уже есть функция Due(total int) int. Для покупки от 1000 рублей включительно из суммы вычитают 100 рублей один раз. Для меньшей суммы цена не меняется. Создай только internal/price/price_test.go. Проверь 999, 1000 и 1001 рубль. Тесты должны пройти на правильной функции и обнаружить три ошибки — скидку с 999, скидку только после 1000 и скидку только ровно на 1000.\nПример\nПо правилу Due(850) → 850, Due(1200) → 1100\nЭти два примера не заменяют проверки на границе.",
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

from .authoring import flag as _flag


def assessment(slug, title, goal, note, hint, answer, check, setup=""):
    task(slug, title, goal, note, hint, answer, check, setup)
    _flag("88-" + slug, sdk=True, stack="Go · терминал · /lab")


_module = write("go.mod", "module example.test/calc\n\ngo 1.24")
_pkg = """package tax

func WithTax(sum int) int {
    return sum + sum/10
}"""

assessment(
    "entry",
    "Пакет налога",
    "В /lab есть go.mod модуля example.test/calc и каталог internal/tax. Создай файл internal/tax/tax.go с пакетом tax и экспортируемой функцией WithTax(sum int) int. Функция возвращает сумму с целочисленным налогом 10%: sum + sum/10. Для отрицательных значений результат может быть отрицательным по той же формуле. Не печатай результат в терминал.\nПример\nWithTax(100) → 110\nWithTax(15) → 16",
    "Налог считается целочисленным делением, остаток отбрасывается.",
    "Создай файл через nano или перенаправление cat > internal/tax/tax.go. Объяви package tax и func WithTax.",
    "mkdir -p internal/tax\n" + write("internal/tax/tax.go", _pkg),
    """set -e
test -f internal/tax/tax.go
test "$(go list -f '{{.Name}}' ./internal/tax)" = tax
"""+write("internal/tax/forge_test.go", '''package tax_test

import (
    "testing"
    "example.test/calc/internal/tax"
)

func TestWithTax(t *testing.T) {
    for _, c := range [][2]int{{100,110},{15,16},{0,0},{-20,-22},{9,9}} {
        if got := tax.WithTax(c[0]); got != c[1] { t.Fatalf("WithTax(%d)=%d, нужно %d", c[0], got, c[1]) }
    }
}''')+"\ngo test -count=1 ./internal/tax",
    _module + "\nmkdir -p internal/tax",
)

_bulk = """package price

func Bulk(qty, unit int) int {
    if qty <= 0 || unit <= 0 { return 0 }
    total := qty * unit
    if qty >= 10 { return total - total/10 }
    return total
}"""
assessment(
    "exam",
    "Пакет оптовой цены",
    "В /lab есть go.mod модуля example.test/shop и каталог internal/price. Создай internal/price/price.go с пакетом price и функцией Bulk(qty, unit int) int. Для qty < 10 верни qty*unit. Для qty >= 10 верни стоимость со скидкой 10%: total - total/10. Если qty <= 0 или unit <= 0, верни 0. Не используй print.\nПример\nBulk(3, 50) → 150\nBulk(10, 50) → 450\nBulk(0, 50) → 0",
    "Скидка применяется один раз ко всей стоимости, а не к каждой единице.",
    "Сначала проверь неположительные аргументы, затем посчитай total и вычти десятую часть при qty >= 10.",
    "mkdir -p internal/price\n" + write("internal/price/price.go", _bulk),
    """set -e
test -f internal/price/price.go
test "$(go list -f '{{.Name}}' ./internal/price)" = price
"""+write("internal/price/forge_test.go", '''package price_test

import (
    "testing"
    "example.test/shop/internal/price"
)

func TestBulk(t *testing.T) {
    for _, c := range []struct{q,u,w int}{
        {3,50,150},{10,50,450},{11,10,99},{0,50,0},{-2,10,0},{1,-5,0},{9,10,90},
    } {
        if got := price.Bulk(c.q,c.u); got != c.w { t.Fatalf("Bulk(%d,%d)=%d, нужно %d",c.q,c.u,got,c.w) }
    }
}''')+"\ngo test -count=1 ./internal/price",
    write("go.mod", "module example.test/shop\n\ngo 1.24") + "\nmkdir -p internal/price",
)
