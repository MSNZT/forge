"""Readable Go lab sources for the delivery service. Uses the shared track runner."""
from textwrap import indent
from functools import partial
from .author import exercise as add_exercise

chapters = []


def chapter(key, title, summary, text, code, why, question, answer, *, pg=False):
    chapters.append(dict(
        id=key, title=title, summary=summary, section="Доставка", theory=text.strip(),
        env="pg" if pg else "go", go=True, backend=True, engine=False, items=[],
        example=dict(name="Пример с разбором", code=code.strip(), why=why, question=question, answer=answer),
    ))


exercise = partial(add_exercise, chapters)


chapter("93","Как передать заказ по TCP",
    "Собери сообщение из фрагментов и ограничь ожидание ответа от склада.",
    """TCP предоставляет двусторонний упорядоченный поток байтов между двумя конечными точками. Приложение может читать и писать по одному соединению. Число вызовов Read у получателя не обязано совпадать с числом вызовов Write у отправителя. Поэтому протокол приложения должен описать границы сообщений.

До обмена данными клиенту нужен адрес. Имя разрешается по настройкам системы, например через hosts или DNS. Порт указывает, к какому слушающему сокету подключиться. Для IPv6 результат должен выглядеть как [::1]:8080. Скобки отделяют адрес с двоеточиями от порта, в Go эту запись формирует net.JoinHostPort. В последнем задании проверка уже передаёт адрес локального сервера со случайным портом.

В первых задачах сообщение состоит из двух байтов длины и тела. Строка «Я» занимает два байта UTF-8. Значит, её заголовок равен [0, 2]. Считай len строки в байтах. Сначала прочитай ровно два байта через io.ReadFull, затем вычисли длину и проверь диапазон 1…1024 до выделения памяти. При ошибочной длине остановись, оставив тело непрочитанным. Если длина допустима, второе чтение должно заполнить буфер целиком. При обрыве верни ошибку чтения, чтобы получатель не принял половину сообщения за заказ.

Успешная запись в соединение ещё не говорит, что склад обработал заказ. Даже получив байты, сервер может остановиться до фиксации в базе. При потере ответа клиенту пригодится идентификатор операции для сверки. У UDP сохраняются границы отдельных сообщений, но возможны пропуски и перестановки. Для периодических измерений потерю одного показания иногда допускают. Для брони нужно отдельно выяснить итог операции.

Последний клиент использует другой протокол. Команда и ответ заканчиваются одним LF, в строке Go это \\n. net.DialTimeout ограничивает подключение. После успеха запланируй Close через defer и установи срок чтения и записи через SetDeadline(time.Now().Add(wait)). Он задаёт один абсолютный момент для обеих операций. Проверь ошибку записи. Затем ReadString('\\n') у bufio.Reader читает до LF включительно. Убери только LF через strings.TrimSuffix. Удаление всех пробелов способно изменить полезный ответ.""",
    """var header [2]byte
if _, err := io.ReadFull(r, header[:]); err != nil {
    return nil, err
}
size := int(header[0])*256 + int(header[1])""",
    "У заголовка 1, 2 длина равна 258 байтам. Преобразование в int перед умножением оставляет место для результата.",
    "Можно ли прочитать весь поток через io.ReadAll после отправки команды?",
    "Если сервер ждёт следующую команду и держит соединение открытым, клиент будет ждать конца потока. Нужна известная граница ответа.")

exercise("address","Адрес склада",
    "Реализуй Address(host, port string) string. Верни адрес для TCP-подключения. Имя узла или IPv4 оставь без скобок, IPv6 заключи в квадратные скобки. На вход host приходит без скобок, port уже строка. Соединение открывать не нужно.\nПример\nAddress(\"stock\", \"80\") → \"stock:80\"\nAddress(\"::1\", \"80\") → \"[::1]:80\"",
    "Двоеточие уже встречается в IPv6.","В пакете net есть JoinHostPort.",
    "Address(host, port string) string","return net.JoinHostPort(host, port)",
    """for host, want := range map[string]string{"stock":"stock:80","127.0.0.1":"127.0.0.1:80","::1":"[::1]:80"} {
        if got := Address(host,"80"); got != want { t.Fatalf("%s → %s, нужно %s",host,got,want) }
    }
    if Address("api","9090") != "api:9090" { t.Fatal("Порт передаётся параметром") }""",imports="net")

exercise("length","Байты в заголовке",
    "Реализуй Frame(s string) []byte. Верни два байта длины полезных данных в порядке от старшего байта к младшему, затем сами байты s. Заголовок в длину не входит. Допустимо от 1 до 1024 байтов включительно, иначе верни nil.\nПример\n\"A\" → 00 01 41 в шестнадцатеричной записи\n\"Я\" → 00 02 D0 AF\n\"\" → nil",
    "Длина строки в байтах может отличаться от числа букв.","Частное от деления на 256 даст первый байт, остаток — второй.",
    "Frame(s string) []byte",
    """n := len(s)
    if n == 0 || n > 1024 { return nil }
    return append([]byte{byte(n/256), byte(n%256)}, s...)""",
    """for _,s := range []string{"A","Я","HOLD 42",strings.Repeat("x",256),strings.Repeat("ю",512)} {
        b := Frame(s)
        if len(b)!=len(s)+2 || int(b[0])*256+int(b[1])!=len(s) || string(b[2:])!=s { t.Fatalf("Неверный кадр для %d байтов",len(s)) }
    }
    if Frame("")!=nil || Frame(strings.Repeat("x",1025))!=nil { t.Fatal("Проверь границы") }""",test_imports="strings")

exercise("read","Сообщение по частям",
    "В ReadFrame прочитай из io.Reader ровно один кадр. Первые два байта задают длину тела в порядке от старшего к младшему. Если длина вне 1…1024, верни nil, ErrSize до чтения тела. При ошибке чтения верни nil и саму ошибку. При успехе верни тело и nil. Следующий кадр оставь в потоке.\nПример\nБайты 00 01 41 00 01 42\nПервый вызов → тело A\nВторой вызов → тело B",
    "Один Read может заполнить только часть буфера.","Используй io.ReadFull отдельно для заголовка и для тела.",
    "ReadFrame(r io.Reader) ([]byte, error)",
    """var h [2]byte
    if _, err := io.ReadFull(r, h[:]); err != nil { return nil, err }
    n := int(h[0])*256 + int(h[1])
    if n < 1 || n > 1024 { return nil, ErrSize }
    b := make([]byte,n)
    if _, err := io.ReadFull(r,b); err != nil { return nil,err }
    return b,nil""",
    """r := iotest.OneByteReader(bytes.NewReader([]byte{0,2,'O','K',0,1,'X'}))
    for _,want := range []string{"OK","X"} {
        got,e:=ReadFrame(r)
        if e!=nil || string(got)!=want { t.Fatalf("Ожидалось %s, получено %q %v",want,got,e) }
    }
    for _,b:=range [][]byte{{0,0,9},{4,1,9}} {
        buf:=bytes.NewReader(b)
        if got,e:=ReadFrame(buf); got!=nil || e!=ErrSize || buf.Len()!=1 { t.Fatal("Остановись после неверного заголовка") }
    }
    for _,b:=range [][]byte{{0},{0,2,'O'}} {
        if got,e:=ReadFrame(bytes.NewReader(b)); got!=nil || e!=io.ErrUnexpectedEOF { t.Fatal("Неполный кадр") }
    }
    if got,e:=ReadFrame(bytes.NewReader(nil)); got!=nil || e!=io.EOF { t.Fatal("Пустой поток") }
    if got,e:=ReadFrame(bytes.NewReader(makeFrame())); e!=nil || len(got)!=1024 { t.Fatal("Граница 1024") }""",
    declarations='var ErrSize = errors.New("invalid size")',imports="io errors",test_imports="bytes testing/iotest io",
    fixtures="func makeFrame() []byte { return append([]byte{4,0},make([]byte,1024)...) }")

exercise("exchange","Склад принял соединение и замолчал",
    "В Hold(addr, wait) открой TCP-соединение с таймаутом wait. После подключения задай новый общий срок wait для записи и чтения. Отправь HOLD 42 с одним LF. Верни первую полную строку без LF и nil, не дожидаясь закрытия соединения сервером. При ошибке верни пустую строку и ошибку. Закрой открытое соединение при любом исходе.\nПример\nОтвет OK с переводом строки → \"OK\", nil\nСервер молчит до истечения срока → \"\", ошибка",
    "В этом задании ответ — короткая строка с LF. Внешним клиентам ещё понадобился бы лимит размера строки.",
    "Прочитай строку через bufio.NewReader(c).ReadString. Удали LF с помощью strings.TrimSuffix.",
    "Hold(addr string, wait time.Duration) (string, error)",
    r"""c,err:=net.DialTimeout("tcp",addr,wait)
    if err!=nil { return "",err }
    defer c.Close()
    if err=c.SetDeadline(time.Now().Add(wait)); err!=nil { return "",err }
    if _,err=io.WriteString(c,"HOLD 42\n"); err!=nil { return "",err }
    line,err:=bufio.NewReader(c).ReadString('\n')
    if err!=nil { return "",err }
    return strings.TrimSuffix(line,"\n"),nil""",
    r"""for _,reply:=range []string{"OK","OUT OF STOCK",""} {
        func(){
            l,e:=net.Listen("tcp4","127.0.0.1:0")
            if e!=nil {t.Fatal(e)}
            defer l.Close()
            closed:=make(chan bool,1)
            go func(){
                c,e:=l.Accept()
                if e!=nil {closed<-false;return}
                defer c.Close()
                c.SetDeadline(time.Now().Add(3*time.Second))
                r:=bufio.NewReader(c)
                line,e:=r.ReadString('\n')
                if e!=nil || line!="HOLD 42\n" {closed<-false;return}
                if reply!="" {io.WriteString(c,reply+"\n")}
                _,e=r.ReadByte()
                closed<-e==io.EOF
            }()
            wait:=time.Second
            if reply=="" {wait=200*time.Millisecond}
            start:=time.Now()
            got,e:=Hold(l.Addr().String(),wait)
            if reply=="" {
                var ne net.Error
                if !errors.As(e,&ne) || !ne.Timeout() || got!="" || time.Since(start)>2*time.Second { t.Fatal("Нужен таймаут чтения") }
            } else if e!=nil || got!=reply {t.Fatalf("Получено %q %v",got,e)}
            select { case ok:=<-closed: if !ok {t.Fatal("Проверь команду и закрытие соединения")}
            case <-time.After(time.Second): t.Fatal("Соединение осталось открытым") }
        }()
    }""",imports="net time bufio io strings",test_imports="net time bufio io errors")

chapter("95","Где живут правила заказа",
    "Отдели решение склада от HTTP, хранилища и способа запуска программы.",
    """В приложении есть два способа оформить заказ — HTTP-запрос и сообщение из очереди. Формат входных данных различается, правила резервирования общие. Если проверять количество только в HTTP-обработчике, сообщение с количеством −2 может увеличить остаток. При вычитании из пяти получится семь. Поэтому проверку допустимого количества выполняют и на границе самой операции.

Рассмотрим операцию резервирования. Если осталось 5 коробок и просят 2, получится 3. Если просят 6, склад отказывает и сохраняет все 5. При нулевом количестве сама заявка некорректна. Правило, которое должно сохраняться после каждой операции, называют инвариантом. Здесь количество в действительной заявке положительно, а остаток никогда не уходит ниже нуля. Эту часть удобно выразить чистой функцией. У неё есть только числа на входе и решение на выходе.

Внешняя функция Checkout получает контекст, склад и заказ. Если контекст уже отменён, до склада доходить незачем. Для действительной заявки проверь идентификатор товара SKU и количество Qty. Затем передай один вызов Reserve и тот же контекст. Почему не прочитать остаток отдельно? Два обработчика могут одновременно увидеть последнюю коробку и оба пообещать её клиенту. Реализация Reserve обязана согласовать проверку и изменение. Само наличие интерфейса гонку не устраняет.

Для внутреннего кода недостаток товара — ErrShort. Обработчик HTTP переводит его в конфликт 409, ошибочную заявку в 400, а неизвестную ошибку хранилища в 500. Успешное создание в этом API даёт 201. В Go fmt.Errorf с %w может добавить к причине номер склада. Функция errors.Is проверит причину и внутри обёртки. Другая ошибка с тем же текстом остаётся другой ошибкой. Потребитель очереди сможет принять своё решение, не разбирая HTTP-коды.

Декоратор — обёртка, которая реализует тот же интерфейс и добавляет поведение вокруг исходного вызова. В этом примере Meter реализует метод Reserve. Её можно поставить между Checkout и настоящим складом. Сними время через переданный Now, один раз вызови Next и снова прочитай часы. Если первый момент был 10 мс, второй 28 мс, в Observe должна уйти длительность 18 мс вместе с полученной ошибкой. Метод Sub вычитает один момент времени из другого. Повторный вызов для замера изменил бы остаток ещё раз.

В одном процессе удобно разделить оформление заказа, склад и HTTP по пакетам. Сценарий объявляет, какая операция ему нужна, а подходящую реализацию получает при запуске. Это инверсия зависимостей. Один сервис с такими внутренними границами называют модульным монолитом. Если вынести склад в отдельный процесс, появится возможность выпускать и масштабировать его отдельно. Вместе с ней придётся решать, что делать при потере ответа после успешной записи.""",
    """type Stock interface {
    Reserve(context.Context, int, int) error
}

type Order struct {
    SKU int
    Qty int
}""",
    "Reserve принимает контекст, затем код товара и количество. В Go тип с таким методом уже удовлетворяет Stock. В упражнении Order и Stock есть в шаблоне, повторно объявлять их не нужно.",
    "Следует ли помещать HTTP-код 409 внутрь ошибки склада?",
    "Для склада важно сообщить о нехватке. HTTP-обработчик переведёт её в 409, а потребитель очереди сможет принять другое решение.")

rules='''var ErrInvalid = errors.New("invalid request")
var ErrShort = errors.New("not enough stock")'''

exercise("rule","Правило без базы данных",
    "Реализуй Take(left, qty). left — неотрицательный остаток, qty — запрошенное количество. Для qty ≤ 0 верни исходный остаток и ErrInvalid. Если запрошено больше остатка, верни исходный остаток и ErrShort. Иначе верни остаток после выдачи и nil. Обращаться к хранилищу не нужно.\nПример\nTake(5, 5) → 0, nil\nTake(5, 6) → 5, ErrShort\nTake(5, -2) → 5, ErrInvalid",
    "Отказ не должен менять доступное количество.","Сначала отсеки недопустимое количество.",
    "Take(left, qty int) (int,error)",
    """if qty <= 0 { return left,ErrInvalid }
    if qty > left { return left,ErrShort }
    return left-qty,nil""",
    """for _,v:=range []struct{left,qty,want int; e error}{{2,1,1,nil},{2,2,0,nil},{0,1,0,ErrShort},{3,4,3,ErrShort},{3,-1,3,ErrInvalid},{0,0,0,ErrInvalid}} {
        got,e:=Take(v.left,v.qty)
        if got!=v.want || e!=v.e {t.Fatalf("Остаток %d, заявка %d, получено %d и %v",v.left,v.qty,got,e)}
    }""",imports="errors",declarations=rules)

stock=rules+'''
type Order struct { SKU, Qty int }
type Stock interface { Reserve(context.Context, int, int) error }
'''
exercise("usecase","Один вход для сайта и очереди",
    "В Checkout сначала проверь ctx.Err(). Если контекст уже завершён, верни его ошибку. Затем отклони заказ с SKU < 1 или Qty < 1, вернув ErrInvalid. В обоих случаях склад вызывать нельзя. Для корректного заказа один раз вызови store.Reserve с тем же контекстом, SKU и Qty в этом порядке. Верни результат вызова без замены.\nПример\nSKU = 7, Qty = 2 → Reserve(ctx, 7, 2) вернула ErrShort → Checkout возвращает ErrShort\nОтменённый ctx и Qty = 0 → context.Canceled",
    "Проверка подставляет склад, который записывает обращения.","Вызов store.Reserve должен остаться единственным действием после проверок.",
    "Checkout(ctx context.Context, store Stock, o Order) error",
    """if err:=ctx.Err(); err!=nil { return err }
    if o.SKU<1 || o.Qty<1 { return ErrInvalid }
    return store.Reserve(ctx,o.SKU,o.Qty)""",
    """ctx,cancel:=context.WithCancel(context.Background())
    defer cancel()
    calls:=0
    var failure error
    db:=reserveFunc(func(c context.Context,id,n int)error{
        calls++
        if c!=ctx || id!=42 || n!=3 { t.Fatal("Проверь переданные значения") }
        return failure
    })
    for _,o:=range []Order{{0,3},{42,0},{-1,2},{1,-2}} {
        if Checkout(ctx,db,o)!=ErrInvalid || calls!=0 {t.Fatal("Неверная заявка дошла до склада")}
    }
    for i,e:=range []error{nil,ErrShort,errors.New("offline")} {
        failure=e
        if Checkout(ctx,db,Order{42,3})!=e || calls!=i+1 {t.Fatal("Проверь количество вызовов и ошибку")}
    }
    cancel()
    if Checkout(ctx,db,Order{})!=context.Canceled || calls!=3 {t.Fatal("Сначала проверь отмену")}""",
    imports="context errors",test_imports="context errors",declarations=stock,
    fixtures="""type reserveFunc func(context.Context,int,int) error
func (f reserveFunc) Reserve(c context.Context,id,qty int) error {return f(c,id,qty)}""")

exercise("http","Перевод на язык HTTP",
    "В Status преобразуй результат оформления заказа в HTTP-код. Успеху nil соответствует 201, ErrInvalid — 400, ErrShort — 409, прочим ошибкам — 500. Учитывай исходную причину внутри обёртки. Совпадения текста недостаточно.\nПример\nfmt.Errorf(\"reserve: %w\", ErrShort) → 409\nerrors.New(ErrShort.Error()) → 500",
    "Одинаковый текст не доказывает одинаковую причину.","Проверь errors.Is.",
    "Status(err error) int",
    """switch {
    case err==nil: return 201
    case errors.Is(err,ErrInvalid): return 400
    case errors.Is(err,ErrShort): return 409
    default: return 500
    }""",
    """for _,v:=range []struct{e error; code int}{{nil,201},{ErrShort,409},{ErrInvalid,400},{fmt.Errorf("db: %w",ErrShort),409},{fmt.Errorf("sku: %w",ErrInvalid),400},{errors.New(ErrShort.Error()),500}}{
        if got:=Status(v.e);got!=v.code {t.Fatalf("Для %v получено %d, нужно %d",v.e,got,v.code)}
    }""",imports="errors",test_imports="errors fmt",declarations=rules)

exercise("decorator","Сколько времени занял склад",
    "Реализуй метод Reserve структуры Meter. Получи время через m.Now, один раз вызови m.Next.Reserve с исходными аргументами и снова прочитай m.Now. Передай в m.Observe разность времени и ошибку вызова, включая nil. Верни исходную ошибку. Используй переданные часы и при отказе склада.\nПример\nДо вызова 10 мс, после 28 мс, склад вернул ErrShort → Observe(18 мс, ErrShort), результат ErrShort",
    "Обёртка реализует тот же Stock. Сценарий оформления не обязан знать о замерах.",
    "Сохрани начало и вычисли разность методом Sub.",
    "(m Meter) Reserve(ctx context.Context, id, n int) error",
    """start:=m.Now()
    err:=m.Next.Reserve(ctx,id,n)
    m.Observe(m.Now().Sub(start),err)
    return err""",
    """ctx,cancel:=context.WithCancel(context.Background())
    defer cancel()
    for _,want:=range []error{nil,ErrShort} {
        steps:=""
        m:=Meter{
            Next:stub(func(c context.Context,i,n int)error{
                if c!=ctx || i!=7 || n!=2 {t.Fatal("Параметры изменились")}
                steps+="S";return want
            }),
            Now:func()time.Time{steps+="T";return time.Unix(0,int64(len(steps))*7)},
            Observe:func(d time.Duration,e error){
                steps+="O"
                if d!=14*time.Nanosecond || e!=want {t.Fatal("Проверь длительность и ошибку")}
            },
        }
        var s Stock=m
        if s.Reserve(ctx,7,2)!=want || steps!="TSTO"{t.Fatalf("Порядок действий %s",steps)}
    }""",imports="errors context time",test_imports="context time",declarations=stock+'''
type Meter struct {
    Next Stock
    Now func() time.Time
    Observe func(time.Duration,error)
}''',fixtures="""type stub func(context.Context,int,int) error
func (s stub) Reserve(c context.Context,id,n int) error{return s(c,id,n)}""")

chapter("96","Платёж без ответа и компенсация",
    "Спроектируй процесс заказа, который переживает задержки и повторную доставку.",
    """Таймаут платежа сообщает, что клиент не получил ответ в срок. Возможны по меньшей мере два исхода. Запрос мог не дойти до банка. Банк также мог провести платёж до того, как оборвалась связь. Пока итог неизвестен, повторное списание опасно, а освобождение резерва может оставить покупателя без оплаченного товара. Система сохраняет неопределённое состояние и запрашивает статус исходной операции.

В первом задании решается только судьба запроса к банку. Получили paid — можно подтвердить оплату. Получили declined — можно начинать освобождение резерва. При pending, timeout или неизвестном коде нужно проверить статус исходной операции. У координатора дальше есть ещё одна часть информации — текущее состояние заказа. Поэтому при повторном таймауте он уже знает, что проверка запрошена, и не создаёт вторую команду.

Склад и банк фиксируют изменения в разных системах. Магазин не может откатить их общей SQL-командой. Последовательность локальных операций, у которых предусмотрены отдельные действия для исправления уже совершённого, называют сагой. Здесь компенсация резерва — просьба вернуть товар в продажу. Она сама может не дойти до склада. Пока отправлена только команда release, состояние releasing. Дождались события released — теперь можно записать cancelled.

В схеме выбери сначала «Время вышло», затем «Оплата прошла» дважды. После таймаута у заказа состояние unknown и появилась команда check. Первое подтверждение переводит заказ в confirmed и создаёт ship. Второе не меняет ничего. В журнале три события, а команд две. При восстановлении истории передавай в Step состояние, полученное на предыдущем шаге. Пустая команда означает отсутствие действия, поэтому добавлять её в список не нужно.

Брокер может выдать одну команду несколько раз. Складу нужен признак того, что отгрузку уже учли. Для заказа 73 команда отгрузки может иметь ключ order/73/ship. Номер попытки не входит в него, иначе один повтор станет новой отгрузкой. Освобождение резерва имеет другой ключ. Модель предполагает одну отгрузку на заказ. При отправке частями одного номера заказа и имени команды уже мало.

Сбрось схему. Теперь выбери отказ банка, освобождение резерва и запоздалое подтверждение оплаты. Деньги могли уйти, а коробку уже мог получить другой клиент. В учебной модели выбираем review и не отправляем товар автоматически. Для решения нужны два факта — итог расчётов у банка и состояние резерва на складе. Даже если подтверждение пришло до ответа склада, отмена уже началась и исход ещё неизвестен.""",
    """pending + timeout  → unknown   / check
unknown + paid     → confirmed / ship
unknown + declined → releasing / release
releasing + released → cancelled / —""",
    "Слева текущее состояние и входящее событие. Справа следующее состояние и одна команда. Прочерк означает, что отправлять ничего не нужно.",
    "Почему повторная команда на освобождение может быть опасна?",
    "Если каждый вызов просто увеличивает остаток на единицу, повтор создаст товар из воздуха. Храни состояние конкретного резерва и разрешай его освобождение один раз.")

exercise("timeout","Статус банка",
    "В Decision преобразуй ответ банка в одно решение. Для paid верни confirm, для declined верни release. Для timeout, pending и любых других строк верни check. Здесь известен только результат одного обращения к банку. Состояние заказа не передаётся.\nПример\nDecision(\"paid\") → \"confirm\"\nDecision(\"timeout\") → \"check\"\nDecision(\"unavailable\") → \"check\"",
    "Новый неизвестный код нельзя автоматически считать отказом.","Явно перечисли два окончательных исхода.",
    "Decision(result string) string",
    """switch result {
    case "paid": return "confirm"
    case "declined": return "release"
    default: return "check"
    }""",
    """for s,w:=range map[string]string{"paid":"confirm","declined":"release","timeout":"check","pending":"check","":"check","error":"check"} {
        if Decision(s)!=w { t.Fatalf("Проверь исход %q",s) }
    }""")

exercise("key","Идентификатор действия",
    "В Key построй постоянный ключ действия в формате order/<десятичный номер>/<команда>. Допустимы только положительные orderID и команды check, ship, release. При остальных входных данных верни пустую строку. Номер попытки, время и случайные данные в ключ не включай.\nПример\nKey(42, \"ship\") → \"order/42/ship\"\nПовтор Key(42, \"ship\") → \"order/42/ship\"\nKey(0, \"release\") → \"\"",
    "Ключ описывает одно действие одного заказа. Здесь для заказа может быть только одна отправка и одно освобождение.",
    "Десятичную запись числа даёт strconv.Itoa.",
    "Key(orderID int, action string) string",
    """if orderID<1 || (action!="check" && action!="ship" && action!="release") { return "" }
    return "order/"+strconv.Itoa(orderID)+"/"+action""",
    """for _,v:=range []struct{id int; a,w string}{{42,"check","order/42/check"},{8,"ship","order/8/ship"},{8,"release","order/8/release"},{0,"ship",""},{-9,"check",""},{2,"other",""}} {
        first:=Key(v.id,v.a)
        if first!=v.w || Key(v.id,v.a)!=first {t.Fatalf("Проверь ключ для %d %q",v.id,v.a)}
    }""",imports="strconv")

transitions="""if state=="pending" && event=="timeout" { return "unknown","check" }
if state=="pending" || state=="unknown" {
    if event=="paid" { return "confirmed","ship" }
    if event=="declined" { return "releasing","release" }
}
if state=="releasing" && event=="released" { return "cancelled","" }
if (state=="releasing" || state=="cancelled") && event=="paid" { return "review","" }
return state,"" """
exercise("step","Координатор заказа",
    "В Step верни пару из нового состояния и команды. Для pending + timeout верни unknown и check. Для pending или unknown при paid верни confirmed и ship, при declined верни releasing и release. Из releasing при released перейди в cancelled. Из releasing или cancelled при paid перейди в review. В последних двух правилах команда пустая. В остальных случаях сохрани исходное состояние и верни пустую команду.\nПример\nStep(\"unknown\", \"timeout\") → \"unknown\", \"\"\nStep(\"unknown\", \"paid\") → \"confirmed\", \"ship\"\nStep(\"confirmed\", \"paid\") → \"confirmed\", \"\"",
    "Дубликаты событий не должны повторять отправку.","Разбери допустимые пары состояния и события, остальные оставь без изменений.",
    "Step(state,event string) (string,string)",transitions,
    """for _,v:=range [][4]string{
        {"pending","timeout","unknown","check"},{"unknown","timeout","unknown",""},
        {"pending","paid","confirmed","ship"},{"unknown","paid","confirmed","ship"},
        {"pending","declined","releasing","release"},{"unknown","declined","releasing","release"},
        {"releasing","released","cancelled",""},{"cancelled","released","cancelled",""},
        {"releasing","paid","review",""},{"cancelled","paid","review",""},
        {"confirmed","paid","confirmed",""},{"confirmed","declined","confirmed",""},
        {"unknown","other","unknown",""},{"review","paid","review",""},
    } {
        s,a:=Step(v[0],v[1])
        if s!=v[2] || a!=v[3] {t.Fatalf("%s + %s → %s / %s",v[0],v[1],s,a)}
    }""")

step="func Step(state,event string) (string,string) {\n"+indent(transitions,"    ")+"\n}"
exercise("history","Восстановить историю",
    "В Replay обработай events в исходном порядке. Начни со state. Передавай готовой Step текущее состояние и очередное событие. Используй новое состояние на следующем шаге. Верни итоговое состояние и все непустые команды в порядке появления. Если команд нет, верни nil вместо пустого среза. Ничего не отправляй внешним сервисам.\nПример\npending и события timeout, paid, paid → confirmed, [\"check\", \"ship\"]\nconfirmed и событие paid → confirmed, nil",
    "При восстановлении истории можно вычислить команды для аудита. Отправлять их повторно во внешние системы нельзя.",
    "На каждом шаге используй результат прошлого перехода.",
    "Replay(state string, events []string) (string, []string)",
    """var actions []string
    for _,event:=range events {
        next,action:=Step(state,event)
        state=next
        if action!="" { actions=append(actions,action) }
    }
    return state,actions""",
    """for _,v:=range []struct{from string; events []string; want string; commands []string}{
        {"pending",nil,"pending",nil},
        {"pending",[]string{"timeout","timeout","paid","paid"},"confirmed",[]string{"check","ship"}},
        {"unknown",[]string{"declined","released","paid"},"review",[]string{"release"}},
        {"confirmed",[]string{"paid","timeout"},"confirmed",nil},
    } {
        s,a:=Replay(v.from,v.events)
        if s!=v.want || !reflect.DeepEqual(a,v.commands) { t.Fatalf("%v → %s %v",v.events,s,a) }
    }""",declarations=step,test_imports="reflect")

chapter("97","Проект · заказ после сбоя",
    "Сохрани переход и команду в одной транзакции PostgreSQL. Выдержи параллельные уведомления.",
    """Одно уведомление об оплате одновременно получили две копии приложения. Обе читают pending, обе планируют отгрузку. Локальная блокировка в одной программе не остановит вторую. Нам нужна точка, где оба обработчика видят одно и то же состояние. На стенде это строка заказа в PostgreSQL.

В deliveries хранится текущее состояние. В dispatch_outbox лежат команды, которые приложение обязалось отправить позже. Эту таблицу исходящих команд обычно называют outbox. Первичный ключ (order_id, action) разрешает одновременно иметь check и ship для одного заказа, но не две строки ship. При повторе той же пары помогает ON CONFLICT с указанием столбцов ключа и действием DO NOTHING. Это правило не отменяет другие ошибки, например отказ ограничения CHECK.

В режиме Read Committed первый обработчик читает заказ 42 с FOR UPDATE. Второй, попытавшись заблокировать ту же строку, ждёт. Первый получает от Step состояние confirmed и команду ship. Если он успешно зафиксирует изменения, второй увидит уже confirmed и не создаст новую команду. Если первый откатится, второй по-прежнему увидит pending и сможет выполнить работу. Для заказа 77 блокировка строки 42 сама по себе не мешает такому же чтению.

Пусть заказ уже обновлён, но база отклонила вставку ship. Если обновление зафиксировано отдельно, следующий обработчик увидит confirmed и склад не получит команду. Поэтому читай и записывай через один tx. В первых двух заданиях транзакция передана извне, завершает её вызывающий код. В последнем ты сам вызываешь BeginTx и сразу после проверки ошибки ставишь defer tx.Rollback(). При раннем возврате это отменит изменения. После успешного Commit откатывать уже нечего. Ошибку самой фиксации также нужно вернуть.

В терминале выполни psql -c 'TABLE deliveries' и psql -c 'TABLE dispatch_outbox'. В начале у заказа 42 состояние pending, у 77 — unknown, команд нет. В contract_test.go функция openStore возвращает исходные строки перед сценарием. В проекте проверяются изменения PostgreSQL. Следующая граница отказа появится при отправке команды брокеру. Её разберём в уроке «Заказ между базой и брокером».""",
    """var state string
row := db.QueryRowContext(ctx,
    "SELECT state FROM deliveries WHERE id=$1", 77,
)
if err := row.Scan(&state); err != nil {
    return err
}
fmt.Println(state)""",
    "Это обычное чтение для отчёта. На свежем стенде получим unknown. Ошибку отсутствующей строки вернёт Scan как sql.ErrNoRows. Для принятия решения в практике простого чтения через db недостаточно. Удерживать блокировку до записи должна та же транзакция.",
    "Можно ли отправить команду прямо из транзакции вместо записи в outbox?",
    "Если отправка прошла, а Commit нет, склад уже получил команду для неподтверждённого заказа. Устойчивая запись внутри транзакции оставляет отправку на потом.",pg=True)

schema = """CREATE TABLE deliveries(id int PRIMARY KEY, state text NOT NULL);
CREATE TABLE dispatch_outbox(
    order_id int REFERENCES deliveries(id),
    action text NOT NULL,
    PRIMARY KEY (order_id, action)
);
INSERT INTO deliveries VALUES(42,'pending'),(77,'unknown');"""
chapters[-1]["extra_schema"]=schema

db_fixture = '''func openStore(t *testing.T) *sql.DB {
    t.Helper()
    db,e:=sql.Open("postgres","sslmode=disable")
    if e!=nil { t.Fatal(e) }
    t.Cleanup(func(){db.Close()})
    execSQL(t,db,"TRUNCATE dispatch_outbox, deliveries")
    execSQL(t,db,"INSERT INTO deliveries VALUES (42,'pending'),(77,'unknown')")
    return db
}
func execSQL(t *testing.T,db *sql.DB,q string) {
    t.Helper()
    if _,e:=db.Exec(q);e!=nil {t.Fatal(e)}
}
func verifyState(t *testing.T,db *sql.DB,id int,want string,actions string) {
    t.Helper()
    var state,got string
    if e:=db.QueryRow("SELECT state FROM deliveries WHERE id=$1",id).Scan(&state);e!=nil {t.Fatal(e)}
    if e:=db.QueryRow("SELECT COALESCE(string_agg(action,',' ORDER BY action),'') FROM dispatch_outbox WHERE order_id=$1",id).Scan(&got);e!=nil {t.Fatal(e)}
    if state!=want || got!=actions {t.Fatalf("Заказ %d: состояние %q, команды %q. Ожидалось %q и %q",id,state,got,want,actions)}
}'''
db_tests="context database/sql _github.com/lib/pq"
db_imports="context database/sql"

exercise("lock","Один владелец решения",
    "В Lock через переданную транзакцию tx прочитай state из deliveries для строки с указанным id. Удерживай блокировку строки для обновления до завершения транзакции её владельцем. Используй ctx. Верни состояние и nil или пустую строку и исходную ошибку Scan. Не вызывай Commit или Rollback.\nПример\nЗаказ 42 → \"pending\", nil. Параллельное чтение с FOR UPDATE SKIP LOCKED пропускает строку 42\nЗаказ 999 отсутствует → \"\", sql.ErrNoRows",
    "Другой процесс должен пропустить занятую строку в запросе со SKIP LOCKED.",
    "Используй QueryRowContext и SELECT ... FOR UPDATE.",
    "Lock(ctx context.Context, tx *sql.Tx, id int) (string,error)",
    """var state string
    err:=tx.QueryRowContext(ctx,"SELECT state FROM deliveries WHERE id=$1 FOR UPDATE",id).Scan(&state)
    return state,err""",
    """db:=openStore(t)
    ctx:=context.Background()
    tx,e:=db.BeginTx(ctx,nil)
    if e!=nil {t.Fatal(e)}
    defer tx.Rollback()
    if s,e:=Lock(ctx,tx,77);e!=nil || s!="unknown"{t.Fatal(s,e)}
    var ids string
    e=db.QueryRow("SELECT string_agg(id::text,',') FROM (SELECT id FROM deliveries FOR UPDATE SKIP LOCKED) AS free").Scan(&ids)
    if e!=nil || ids!="42" {t.Fatal("Удерживай только строку 77",e)}
    if _,e:=Lock(ctx,tx,90);e!=sql.ErrNoRows {t.Fatal("Нужна sql.ErrNoRows",e)}""",
    imports=db_imports,test_imports=db_tests,fixtures=db_fixture)

exercise("enqueue","Обещание отправки",
    "В Enqueue используй переданные tx и ctx. Если action пустая, верни nil без записи. Иначе добавь пару order_id = id и action в dispatch_outbox. Повтор существующей пары должен завершаться успешно без второй строки. Другие ошибки передавай вызывающему коду. Не завершай транзакцию.\nПример\nПоследовательно переданы (42, \"check\"), (42, \"check\"), (42, \"ship\") → две строки для заказа 42",
    "Уникальность пары остановит повторную запись даже при конкуренции.",
    "Подойдёт INSERT ... ON CONFLICT (order_id,action) DO NOTHING.",
    "Enqueue(ctx context.Context, tx *sql.Tx, id int, action string) error",
    """if action=="" { return nil }
    _,err:=tx.ExecContext(ctx,"INSERT INTO dispatch_outbox(order_id,action) VALUES($1,$2) ON CONFLICT (order_id,action) DO NOTHING",id,action)
    return err""",
    """db:=openStore(t)
    ctx:=context.Background()
    tx,e:=db.BeginTx(ctx,nil)
    if e!=nil {t.Fatal(e)}
    defer tx.Rollback()
    for _,a:=range []string{"","check","check","ship"} {
        if e:=Enqueue(ctx,tx,42,a);e!=nil {t.Fatal(e)}
    }
    verifyState(t,db,42,"pending","")
    if e:=tx.Commit();e!=nil {t.Fatal(e)}
    verifyState(t,db,42,"pending","check,ship")
    other,e:=db.Begin()
    if e!=nil {t.Fatal(e)}
    defer other.Rollback()
    if Enqueue(ctx,other,999,"ship")==nil {t.Fatal("Не скрывай ошибку внешнего ключа")}""",
    imports=db_imports,test_imports=db_tests,fixtures=db_fixture)

exercise("apply","Два обработчика одного платежа",
    "В Apply открой транзакцию через db с контекстом ctx. Прочитай deliveries по id с блокировкой для обновления. Передай состояние и event в готовую Step. Сохрани изменение состояния и запиши непустую команду в dispatch_outbox в этой же транзакции. Повтор пары order_id и action пропускай. Верни результат Commit. При ошибке откати незавершённую транзакцию и верни ошибку, включая sql.ErrNoRows при отсутствии заказа.\nПример\nДва одновременных paid для заказа 42 → оба вызова успешны, состояние confirmed, одна строка ship\nВставка ship запрещена ограничением → ошибка, заказ остался pending, исходящих команд нет",
    "Проверка также запрещает запись ship ограничением базы. Если обновление заказа успело сохраниться, проверка обнаружит расхождение.",
    "Используй tx для всех шагов, defer tx.Rollback() после BeginTx и return tx.Commit() в конце.",
    "Apply(ctx context.Context, db *sql.DB, id int, event string) error",
    """tx,err:=db.BeginTx(ctx,nil)
    if err!=nil { return err }
    defer tx.Rollback()
    var state string
    err=tx.QueryRowContext(ctx,"SELECT state FROM deliveries WHERE id=$1 FOR UPDATE",id).Scan(&state)
    if err!=nil { return err }
    next,action:=Step(state,event)
    if state!=next {
        _,err=tx.ExecContext(ctx,"UPDATE deliveries SET state=$1 WHERE id=$2",next,id)
        if err!=nil { return err }
    }
    if action!="" {
        _,err=tx.ExecContext(ctx,"INSERT INTO dispatch_outbox(order_id,action) VALUES($1,$2) ON CONFLICT (order_id,action) DO NOTHING",id,action)
        if err!=nil { return err }
    }
    return tx.Commit()""",
    """db:=openStore(t)
    ctx,cancel:=context.WithTimeout(context.Background(),8*time.Second)
    defer cancel()
    execSQL(t,db,"ALTER TABLE dispatch_outbox DROP CONSTRAINT IF EXISTS unavailable")
    if e:=Apply(ctx,db,999,"paid"); !errors.Is(e,sql.ErrNoRows) {t.Fatal("Не найден заказ",e)}
    execSQL(t,db,"ALTER TABLE dispatch_outbox ADD CONSTRAINT unavailable CHECK (action <> 'ship')")
    if e:=Apply(ctx,db,42,"paid");e==nil {t.Fatal("Ошибка записи команды потеряна")}
    verifyState(t,db,42,"pending","")
    execSQL(t,db,"ALTER TABLE dispatch_outbox DROP CONSTRAINT unavailable")
    start:=make(chan struct{})
    results:=make(chan error,2)
    for i:=0;i<2;i++ { go func(){<-start;results<-Apply(ctx,db,42,"paid")}() }
    close(start)
    for i:=0;i<2;i++ {if e:=<-results;e!=nil {t.Fatal(e)}}
    verifyState(t,db,42,"confirmed","ship")
    execSQL(t,db,"INSERT INTO deliveries VALUES (19,'pending')")
    execSQL(t,db,"INSERT INTO dispatch_outbox VALUES (19,'check')")
    if e:=Apply(ctx,db,19,"timeout");e!=nil {t.Fatalf("Повтор команды check: %v",e)}
    verifyState(t,db,19,"unknown","check")
    for _,event:=range []string{"declined","declined","released","paid"} {
        if e:=Apply(ctx,db,77,event);e!=nil {t.Fatal(e)}
    }
    verifyState(t,db,77,"review","release")
    execSQL(t,db,"INSERT INTO deliveries VALUES (18,'pending')")
    for _,event:=range []string{"timeout","timeout","paid"} {
        if e:=Apply(ctx,db,18,event);e!=nil {t.Fatal(e)}
    }
    verifyState(t,db,18,"confirmed","check,ship")""",
    imports=db_imports,test_imports=db_tests+" errors time",fixtures=db_fixture,declarations=step)
