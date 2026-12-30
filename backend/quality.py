from .spec import module, task, write

module(
    73,
    "Go · качество",
    "Проверяй тесты на ошибках",
    "Пиши тесты на Go. Проверка запускает их на правильной функции и на нескольких её испорченных версиях.",
    """До сих пор тесты вызывали твою функцию. Здесь готовая функция лежит в subject.go, а ты пишешь проверяющий код в candidate_test.go. После запуска среды прочитай исходник командой cat subject.go. По условию определи, какие результаты допустимы. Не копируй реализацию в свой файл. При проверке твой тест будет вызывать несколько разных реализаций с одним и тем же интерфейсом.

Сначала стенд запускает твой тест на корректной реализации. Затем по одному вносит заранее подготовленные изменения. Такую версию называют мутантом. Например, вместо проверки «не больше» подставляют «строго меньше». Хороший тест проходит на исходной функции и падает именно на проверке нарушенного правила. Ошибка компиляции, зависание или безусловный вызов t.Fatal не доказывают, что правило проверено.

Раздели входы на группы по ожидаемому поведению. Для продажи билетов при остатке 5 отдельно проверь 1, 5, 6 и 0. Значение 5 отличает разрешённое равенство от строгого неравенства. Значение 1 выявляет реализацию, принимающую только точное совпадение. Значение 6 проверяет нехватку. Ноль проверяет нижнюю границу независимо от верхней. Похожие проверки далеко от границы дают меньше информации.

Функция с именем TestBehavior и параметром t *testing.T вызывается инструментом go test. Сначала создай исходное состояние, затем вызови функцию и сравни фактический результат got с заранее известным want. Метод t.Errorf регистрирует ошибку и позволяет продолжать. Метод t.Fatalf останавливает текущий тест. Если дальше планируется чтение элемента среза, а длина уже неверна, остановись до обращения по индексу. Укажи в сообщении вход, ожидание и полученный результат.

Когда меняются только данные, можно создать срез структур. Каждая строка содержит аргументы и заранее выбранный ответ. Цикл вызывает функцию для каждой строки. В примере Allowed — условная функция, которой разрешены числа от 1. В реальной задаче используй имя и параметры из subject.go. Если тест меняет состояние, создавай свежую исходную переменную на каждом шаге, иначе результат одной строки станет входом следующей.

Функция может вернуть правильный bool, но изменить баланс на неверную величину. После вызова проверь и результат, и состояние исходной переменной. Для копии среза сравнения содержимого мало. Два среза могут содержать одинаковые байты и обращаться к одному массиву. Измени один байт результата и проверь, что оригинал сохранился. Для nil отдельно проверь именно отсутствие среза, поскольку длина пустого среза тоже равна нулю.

Если функция должна добавлять контекст к ErrMissing, нужны две проверки. errors.Is(err, ErrMissing) показывает, сохранилась ли причина. Сравнение err == ErrMissing выявляет прямой возврат без обёртки. При этом фиксировать весь текст не нужно, если он не входит в договор. Отдельно проверь успешный вызов, чтобы реализация, возвращающая ошибку на любой запрос, тоже не прошла.

У HTTP-обработчика наблюдаемы метод, статус, заголовки и тело. У функции, принимающей другую функцию, можно наблюдать число вызовов. Передай замыкание, увеличивающее счётчик и возвращающее заранее созданную ошибку. Так можно отличить правильный результат от вызова дважды с тем же результатом. Для уже отменённого контекста отмени его до вызова проверяемой функции. Ожидание по таймеру здесь не требуется.

Команда go test -v subject.go candidate_test.go запускает проверку на доступной версии. Строка PASS означает успешный запуск именно на этой версии. Если стенд затем сообщает о пропущенном дефекте, выпиши два варианта правила и найди вход, при котором они дают разные наблюдаемые результаты. Добавь этот случай, сохранив предыдущие. Новый тест должен выявлять поведение через публичный результат или состояние, без чтения исходного файла.""",
    (
        """func TestLimit(t *testing.T) {
    for _, tt := range []struct{ n int; want bool }{{0,false},{1,true}} {
        if got := Allowed(tt.n); got != tt.want {
            t.Errorf("n=%d got=%v want=%v", tt.n, got, tt.want)
        }
    }
}""",
        "Видно, какое значение нарушило границу. Один неверный случай не мешает проверить остальные.",
    ),
    "Покрытие строк 100% исключает дефекты?",
    "Нет. Важны данные, инварианты, наблюдаемые эффекты и проверка результата. Даже все подготовленные подмены не доказывают отсутствие иных ошибок.",
    "gotest",
)


def mutation(slug, title, goal, note, hint, original, replacements, answer, imports=""):
    starter = (
        'package lab\nimport "testing"\n'
        + imports
        + "\nfunc TestBehavior(t *testing.T) {\n"
    )
    test = starter + answer + "\n}\n"
    variants = [
        "set -eu",
        "dir=$(mktemp -d)",
        "trap 'rm -rf \"$dir\"' EXIT",
        'cp candidate_test.go "$dir"/',
        'cd "$dir"',
        write("subject.go", original),
        "go test -count=1 -timeout=4s subject.go candidate_test.go",
    ]
    for i, (before, after, reason) in enumerate(replacements, 1):
        assert original.count(before) == 1, (slug, before)
        variants.extend(
            [
                write("subject.go", original.replace(before, after)),
                f"""if go test -count=1 -timeout=4s subject.go candidate_test.go >report 2>&1; then
echo "Не замечен дефект {i}. {reason}";exit 1
fi
grep -q -- '--- FAIL: Test' report || {{ cat report;exit 1; }}""",
            ]
        )
    task(
        slug,
        title,
        goal if "\nПример\n" in goal else goal + " Напиши тесты в candidate_test.go. Код subject.go доступен в терминале после запуска.",
        note,
        hint,
        test,
        "\n".join(variants),
        write("subject.go", original),
        "candidate_test.go",
        starter + "}\n",
    )


mutation(
    "limit",
    "Ровно хватает",
    "Проверь CanPay(balance, amount int) bool. Допустима только положительная сумма не больше баланса. Различи оплату части баланса, точное списание, нехватку средств, нулевую и отрицательную сумму. Напиши тесты в candidate_test.go. После запуска исходник доступен в subject.go.\nПример\nБаланс 5. Для сумм 1 и 5 ожидается true, для 6, 0 и −1 ожидается false",
    "Пороговые случаи важнее десятка похожих положительных.",
    "Проверь равенство, ноль, превышение и положительный остаток.",
    "package lab\nfunc CanPay(balance,amount int)bool{return amount>0 && amount<=balance}",
    [
        ("amount>0", "amount>=0", "Проверь ноль."),
        ("<=", "<", "Проверь равенство."),
        ("amount<=balance", "true", "Проверь нехватку средств."),
        ("<=", "==", "Проверь сумму меньше баланса."),
    ],
    """for _,c:=range []struct{b,n int;ok bool}{{5,5,true},{5,1,true},{5,6,false},{5,0,false},{5,-1,false}}{
 if CanPay(c.b,c.n)!=c.ok{t.Errorf("%+v",c)}
}""",
)
mutation(
    "copy",
    "Копия входа",
    "Проверь Clone(b []byte) []byte. Должны сохраниться все байты, включая последний, и значение nil для nil-входа. Изменение элемента результата не должно менять исходный массив. Проверь содержимое до изменения и независимость после него. Напиши тесты в candidate_test.go. После запуска исходник доступен в subject.go.\nПример\nКопия \"ab\" также содержит \"ab\"\nПосле изменения первого байта копии на x исходная строка байтов по-прежнему \"ab\"",
    "Проверь, что изменение результата не затрагивает вход.",
    "Возьми несколько разных байт, не ограничивайся длиной.",
    "package lab\nfunc Clone(b []byte)[]byte{if b==nil{return nil};out:=make([]byte,len(b));copy(out,b);return out}",
    [
        ("return out", "return b", "Проверь общий массив."),
        (
            "copy(out,b)",
            "if len(b)>1{copy(out,b[:len(b)-1])}",
            "Проверь последний байт.",
        ),
        ("return nil", "return []byte{}", "Проверь nil."),
    ],
    """b:=[]byte("ab");c:=Clone(b)
if string(c)!="ab"||Clone(nil)!=nil{t.Fatal("содержимое")}
c[0]='x'
if string(b)!="ab"{t.Fatal("общая память")}""",
)
mutation(
    "cause",
    "Сохранённая причина",
    "Проверь Find(id int) error. При id = 1 ожидается nil, иначе функция должна добавить контекст к ErrMissing. Тест должен заметить и потерю причины, и прямой возврат ErrMissing без обёртки. Полный текст ошибки не фиксируй. Напиши тесты в candidate_test.go. После запуска исходник доступен в subject.go.\nПример\nFind(1) → nil\nFind(2) → ошибка с причиной ErrMissing, отличная от самой ErrMissing",
    "Не привязывай тест к полному тексту.",
    "Сравни errors.Is и прямое равенство.",
    """package lab
import "fmt"
var ErrMissing=fmt.Errorf("missing")
func Find(id int)error{if id==1{return nil};return fmt.Errorf("lookup: %w",ErrMissing)}""",
    [
        ("%w", "%v", "Проверь errors.Is."),
        ('fmt.Errorf("lookup: %w",ErrMissing)', "ErrMissing", "Проверь саму обёртку."),
        ("return nil", "return ErrMissing", "Проверь успешный поиск."),
    ],
    """if Find(1)!=nil{t.Fatal("существует")}
e:=Find(2)
if !errors.Is(e,ErrMissing)||e==ErrMissing{t.Fatal(e)}""",
    'import "errors"',
)
mutation(
    "state",
    "Баланс после отказа",
    "Проверь Debit(p *int, n int) bool. При положительной сумме не больше баланса функция возвращает true и уменьшает баланс ровно на n. При отказе возвращает false и сохраняет баланс. Проверь оба результата для частичного и полного списания, нуля и нехватки средств. Напиши тесты в candidate_test.go. После запуска исходник доступен в subject.go.\nПример\nБыло 5, списываем 3 → true, осталось 2\nБыло 5, списываем 6 → false, осталось 5",
    "Сравни и код результата, и новое значение.",
    "Прогони успешное, отклонённое и точное списание.",
    "package lab\nfunc Debit(p *int,n int)bool{if n<=0||n>*p{return false};*p-=n;return true}",
    [
        ("return false", "*p=0;return false", "Отказ оставил побочный эффект."),
        ("*p-=n", "*p--", "Списание неправильного размера."),
        ("n>*p", "n>=*p", "Весь остаток можно списать."),
        ("n<=0", "n<0", "Нулевая сумма."),
    ],
    """p:=7
if Debit(&p,9)||p!=7||Debit(&p,0){t.Fatal(p)}
if !Debit(&p,4)||p!=3{t.Fatal(p)}
if !Debit(&p,3)||p!=0{t.Fatal(p)}""",
)
mutation(
    "handler",
    "HTTP без сети",
    "Проверь Status(w http.ResponseWriter, r *http.Request) через httptest без сетевого сервера. Для GET ожидаются статус 200, тело ровно ok и Content-Type со значением text/plain. Для других методов ожидается 405. Проверь успешный и отклонённый запросы независимо. Напиши тесты в candidate_test.go. После запуска исходник доступен в subject.go.\nПример\nGET / → 200, Content-Type: text/plain, тело \"ok\"\nPOST / → 405",
    "Проверь контракт через httptest.",
    "Сделай два запроса и два отдельных Recorder.",
    """package lab
import "net/http"
func Status(w http.ResponseWriter,r *http.Request){
 if r.Method!="GET"{w.WriteHeader(405);return}
 w.Header().Set("Content-Type","text/plain");w.WriteHeader(200);w.Write([]byte("ok"))
}""",
    [
        ("405", "403", "Метод не поддерживается."),
        ("200", "201", "Проверь статус GET."),
        ("text/plain", "application/json", "Проверь тип ответа."),
        ('"ok"', '"up"', "Проверь тело."),
    ],
    """w:=httptest.NewRecorder()
Status(w,httptest.NewRequest("GET","/",nil))
if w.Code!=200||w.Body.String()!="ok"||w.Result().Header.Get("Content-Type")!="text/plain"{t.Fatal(w)}
w=httptest.NewRecorder()
Status(w,httptest.NewRequest("POST","/",nil))
if w.Code!=405{t.Fatal(w.Code)}""",
    'import "net/http/httptest"',
)
mutation(
    "cancel",
    "Работа после отмены",
    "Проверь Run(ctx context.Context, fn func() error) error. Если контекст отменён до вызова, функция возвращает ctx.Err() и не вызывает fn. Иначе вызывает fn ровно один раз и передаёт её ошибку. Проверь и число вызовов, и результат в обоих случаях. Напиши тесты в candidate_test.go. После запуска исходник доступен в subject.go.\nПример\nКонтекст уже отменён → ноль вызовов fn, возвращена ошибка контекста\nАктивный контекст → один вызов fn, сохранена ошибка fn",
    "Ошибка может совпасть, хотя побочный эффект уже произошёл.",
    "Считай вызовы через замыкание. Проверь собственную ошибку fn.",
    """package lab
import "context"
func Run(ctx context.Context,fn func()error)error{
 if ctx.Err()!=nil{return ctx.Err()};return fn()
}""",
    [
        ("return ctx.Err()", "fn();return ctx.Err()", "При отмене вызвана функция."),
        ("return fn()", "fn();return nil", "Потеря ошибки."),
        ("return fn()", "fn();return fn()", "Двойной вызов."),
    ],
    """n:=0
failure:=errors.New("fail")
fn:=func()error{n++;return failure}
ctx,cancel:=context.WithCancel(context.Background())
cancel()
if Run(ctx,fn)!=context.Canceled||n!=0{t.Fatal(n)}
if Run(context.Background(),fn)!=failure||n!=1{t.Fatal(n)}""",
    'import "context"\nimport "errors"',
)

mutation("entry", "Граница срока действия",
    "Fresh(age, ttl int) bool принимает возраст записи и срок хранения в секундах. Свежая запись имеет неотрицательный возраст строго меньше ttl. Проверь эту функцию.",
    "Различай нулевой возраст и истёкший срок.", "Подбери примеры по обе стороны порога.",
    """package lab
func Fresh(age,ttl int) bool { return age>=0 && age<ttl }""",
    [("age>=0", "age>0", "Проверь только что созданную запись."),
     ("age>=0", "true", "Проверь отрицательный возраст."),
     ("age<ttl", "age<=ttl", "Проверь момент истечения."),
     ("age<ttl", "age+1<ttl", "Проверь последнюю допустимую секунду.")],
    """for _,tt:=range []struct{age,ttl int; want bool}{
    {-1,5,false},{0,5,true},{4,5,true},{5,5,false},{6,5,false},{0,0,false},
}{
    if got:=Fresh(tt.age,tt.ttl);got!=tt.want { t.Errorf("age=%d ttl=%d got=%t want=%t",tt.age,tt.ttl,got,tt.want) }
}""")

mutation("exam", "Тест маршрута скачивания",
    "Проверь обработчик Download(w http.ResponseWriter, r *http.Request). У GET /export ответ 200, заголовок Content-Type равен text/csv, тело в точности id,qty без перевода строки. Другие пути дают 404. Для метода POST по /export нужны 405 и Allow: GET.",
    "Проверь ответ, увиденный клиентом.", "Сравни статус, данные и заголовки.",
    """package lab
import "net/http"
func Download(w http.ResponseWriter,r *http.Request) {
    if r.URL.Path!="/export" { w.WriteHeader(404); return }
    if r.Method!="GET" { w.Header().Set("Allow","GET"); w.WriteHeader(405); return }
    w.Header().Set("Content-Type","text/csv")
    w.WriteHeader(200)
    w.Write([]byte("id,qty"))
}""",
    [('404','200','Проверь неизвестный путь.'),
     ('405','404','Проверь статус POST.'),
     ('"Allow","GET"','"Allow","PUT"','Проверь разрешённый метод.'),
     ('"text/csv"','"text/plain"','Проверь тип ответа.'),
     ('"id,qty"','"id"','Проверь тело.'),
     ('WriteHeader(200)','WriteHeader(201)','Проверь статус успешного ответа.')],
    """for _,tt:=range []struct{method,path string; status int}{
    {"GET","/export",200},{"GET","/other",404},{"POST","/export",405},
}{
    w:=httptest.NewRecorder()
    Download(w,httptest.NewRequest(tt.method,tt.path,nil))
    res:=w.Result()
    res.Body.Close()
    if res.StatusCode!=tt.status {t.Fatalf("%s %s got %d want %d",tt.method,tt.path,res.StatusCode,tt.status)}
    if tt.status==405 && res.Header.Get("Allow")!="GET" {t.Fatal(res.Header)}
    if tt.status==200 && (res.Header.Get("Content-Type")!="text/csv" || w.Body.String()!="id,qty") {t.Fatal(res.Header,w.Body.String())}
}""", 'import "net/http/httptest"')
