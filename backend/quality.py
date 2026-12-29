from .spec import module, task, write

module(
    73,
    "Go · качество",
    "Проверяй тесты на ошибках",
    "Пиши тесты на Go. Проверка запускает их на правильной функции и на нескольких её испорченных версиях.",
    """Тесты проходят. Это ещё не значит, что они заметят ошибку. Возьми правило «покупка доступна, когда денег хватает». Реализация с > вместо >= пройдёт проверки с большим остатком и явной нехваткой. Достаточно одного случая равенства, чтобы отличить две программы. Нужен также пример, при котором операция отклоняется независимо от остатка.

В этом модуле решением служит candidate_test.go. Интерфейс и исправная функция лежат в subject.go. Перед запуском прочитай файл. Для ручной проверки выполни go test -v subject.go candidate_test.go. Кнопка проверки создаёт временную копию и подменяет по одной детали реализации. Сначала тесты должны пройти на правильном коде. Затем каждая подмена должна приводить к падению хотя бы одного теста. Проверка вывода отличает провал утверждения от обычной ошибки компиляции.

Имя теста начинается с Test и заглавной буквы. Группируй похожие примеры в таблицы. Ожидаемые ответы задавай независимо от кода, который проверяешь. Копирование алгоритма в тест часто копирует и ошибку. Сравни не только значение, но и важные побочные эффекты. После отказа у пользователя не меняется баланс. После вызова функция не хранит ссылку на чужой буфер.

У ошибки есть два отдельных свойства. errors.Is(err, target) покажет, можно ли найти причину. Однако и сама target прошла бы такую проверку. Если по контракту требуется дополнительный контекст, проверь ещё, что не вернулась исходная ошибка без обёртки. Для HTTP используй httptest.NewRecorder и httptest.NewRequest без сети. Метод t.Errorf регистрирует ошибку и позволяет продолжить, t.Fatalf останавливает текущий тест. В обоих случаях выведи фактическое и ожидаемое значения. Ошибки из горутины передавай в основной тест по каналу. Не заменяй синхронизацию случайной паузой.
""",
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
        goal
        + " Напиши тесты в candidate_test.go. Код subject.go доступен в терминале после запуска.",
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
    "CanPay(balance,amount int) bool принимает только положительную сумму не больше баланса.",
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
    "Clone(b []byte) []byte возвращает независимую копию с тем же содержимым, включая последний байт. nil остаётся nil.",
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
    "Find(id int) error возвращает nil при id=1, иначе оборачивает ErrMissing с дополнительным контекстом. Проверь сохранение причины и наличие обёртки.",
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
    "Debit(p *int,n int) bool при 0<n<=*p списывает n. При отказе баланс не меняется.",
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
    "Status(w http.ResponseWriter,r *http.Request) отвечает на GET кодом 200, телом ok и Content-Type text/plain. На другие методы отвечает 405.",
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
    "Run(ctx context.Context, fn func() error) error при отменённом контексте возвращает ctx.Err(), не вызывая fn. Иначе вызывает её один раз и передаёт ошибку без изменения.",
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
