"""Readable Go lab sources for the delivery service. Uses the shared track runner."""
from textwrap import indent, dedent

chapters = []


def chapter(key, title, summary, text, code, why, question, answer, *, pg=False):
    chapters.append(dict(
        id=key, title=title, summary=summary, section="Доставка", theory=text.strip(),
        env="pg" if pg else "go", go=True, backend=True, engine=False, items=[],
        example=dict(name="Пример с разбором", code=code.strip(), why=why, question=question, answer=answer),
    ))


def exercise(slug, title, goal, note, hint, signature, body, tests,
             *, imports="", test_imports="", declarations="", fixtures=""):
    def header(names):
        return "package lab\n\n" + "".join(
            f'import "{name}"\n' if not name.startswith("_") else f'import _ "{name[1:]}"\n'
            for name in names.split()
        ) + "\n"

    def implementation(source, *, stub=False):
        names = imports
        if stub:
            # Imports used only in the solution are left for the student to add.
            visible = signature + declarations
            names = " ".join(n for n in imports.split() if n.split("/")[-1]+"." in visible)
        return (header(names) + declarations.strip() + "\n\nfunc " + signature + " {\n"
                + indent(dedent(source).strip(), "    ") + "\n}\n")

    test = (header("testing " + test_imports) + fixtures.strip() +
            "\n\nfunc TestContract(t *testing.T) {\n" +
            indent(dedent(tests).strip(), "    ") + "\n}\n")
    m = chapters[-1]
    m["items"].append(dict(id=m["id"]+"-"+slug, title=title, goal=goal, note=note,
        hint=hint, file="solution.go", starter=implementation('panic("реализуй функцию")', stub=True),
        answer=implementation(body), test=test, visual="", go=True, engine=False, backend=True))


chapter("93","Как передать заказ по TCP",
    "Собери сообщение из фрагментов и ограничь ожидание ответа от склада.",
    """Магазин передаёт на склад команду HOLD 42. Если соединение установлено, что именно услышит склад за одно чтение? Это может быть HO, целая команда или сразу две. TCP сохраняет порядок байтов. Границы вызовов Write он не сохраняет.

Путь к складу начинается с имени. Системный резолвер ищет адрес по настройкам машины, например в hosts или через DNS. Порт выбирает программу на узле. В лаборатории сервер слушает случайный порт на 127.0.0.1. Адрес передаётся готовым, поэтому интернет здесь не требуется. Для IPv6 адрес с портом записывают как [::1]:8080. В Go скобки добавит net.JoinHostPort.

Договоримся о формате сообщения. Первые два байта задают длину полезной части, старший байт идёт первым. Например, 0 и 3 означают, что дальше ровно три байта. Сначала прочитай два байта через io.ReadFull, затем вычисли длину и проверь предел. Только после этого выделяй память для тела. Повторный ReadFull должен получить всё тело. Ошибка посередине означает оборванный заказ.

UDP сохраняет границы отдельных сообщений, но доставка и порядок не гарантированы. Для периодической передачи текущей температуры иногда важнее новое измерение, чем пропущенное старое. Для брони нужно знать результат обработки. Даже успешная отправка через TCP не доказывает, что база уже зафиксировала заказ.

Склад может принять соединение и замолчать. DialTimeout ограничивает установку соединения. После неё задай SetDeadline для записи и чтения. Получив таймаут, выясни судьбу заказа по идентификатору, прежде чем отправлять новый. Если используешь новый пакет, добавь его в блок import под package lab. Например, для net.JoinHostPort нужна строка import "net". В упражнениях используются два учебных формата. Двоичный кадр нужен в первых задачах на чтение, а текстовая команда с переводом строки — в последней.""",
    """var header [2]byte
if _, err := io.ReadFull(r, header[:]); err != nil {
    return nil, err
}
size := int(header[0])*256 + int(header[1])""",
    "У заголовка 1, 2 длина равна 258 байтам. Преобразование в int перед умножением оставляет место для результата.",
    "Можно ли прочитать весь поток через io.ReadAll после отправки команды?",
    "Если сервер ждёт следующую команду и держит соединение открытым, клиент будет ждать конца потока. Нужна известная граница ответа.")

exercise("address","Адрес склада",
    "Собери адрес из host без скобок и port в виде строки. Поддержи имя узла, IPv4 и IPv6.",
    "Двоеточие уже встречается в IPv6.","В пакете net есть JoinHostPort.",
    "Address(host, port string) string","return net.JoinHostPort(host, port)",
    """for host, want := range map[string]string{"stock":"stock:80","127.0.0.1":"127.0.0.1:80","::1":"[::1]:80"} {
        if got := Address(host,"80"); got != want { t.Fatalf("%s → %s, нужно %s",host,got,want) }
    }
    if Address("api","9090") != "api:9090" { t.Fatal("Порт передаётся параметром") }""",imports="net")

exercise("length","Байты в заголовке",
    "Преобразуй строку в кадр. Два байта длины в порядке от старшего к младшему, затем исходные байты. Допустимо от 1 до 1024 байтов. При нарушении верни nil.",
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
    "Прочитай ровно один кадр из io.Reader. Размер от 1 до 1024 байтов, иначе верни nil и ErrSize без чтения тела. При ошибке чтения верни nil и исходную ошибку. Оставь следующий кадр в потоке.",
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
    r"Открой TCP к addr с таймаутом wait. Установи срок обмена wait после подключения. Отправь HOLD 42 с одним LF и верни первую строку ответа без LF. При ошибке верни пустую строку и ошибку. Закрой соединение. Сервер не обязан закрываться первым.",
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
    """Сегодня заказ создаёт HTTP-обработчик. Завтра заявки придут из очереди. Если проверка количества живёт только в обработчике, придётся вспомнить о ней второй раз. Хорошая первая граница модуля — правило, которое должно работать одинаково для обоих входов.

В нашем магазине заявка содержит товар и количество. Количество больше нуля, а итоговый остаток не может стать отрицательным. Это условия, которые должны сохраняться при каждом изменении. Их называют инвариантами. Доменная функция получает числа и возвращает решение. Ей не нужны ни JSON, ни соединение с базой.

Прикладной сценарий связывает шаги. Он проверяет заявку и обращается к складу. Что именно ему нужно от склада? Одна операция, которая проверит остаток и спишет его целиком или откажет. Два метода Load и Save заставили бы каждого вызывающего заново решать проблему гонки. Назови операцию Reserve и зафиксируй договорённость в небольшом интерфейсе.

Внешний код, который реализует этот интерфейс через SQL, называют адаптером. Ещё один адаптер переводит результат в HTTP. Внутренний код не импортирует ни драйвер базы, ни HTTP. На этом примере видно, что означает инверсия зависимостей. Сценарий задаёт, какое действие ему нужно, а реализацию получает при запуске.

Начни с одного процесса. Оформи склад и оплату отдельными пакетами, договорись о доступных методах и не меняй чужие таблицы из обходного кода. Это основа модульного монолита. Отдельный сетевой сервис добавит новые варианты отказа, поэтому сначала назови причину, по которой понадобится независимый выпуск или масштабирование.""",
    """type Stock interface {
    Reserve(context.Context, int, int) error
}

type Checkout struct {
    Store Stock
}""",
    "Первое число — код товара, второе — количество. В большом интерфейсе было бы труднее понять, какие действия нужны оформлению заказа. В Go тип подходит автоматически, если у него есть нужный метод.",
    "Следует ли помещать HTTP-код 409 внутрь ошибки склада?",
    "Для склада важно сообщить о нехватке. HTTP-обработчик переведёт её в 409, а потребитель очереди сможет принять другое решение.")

rules='''var ErrInvalid = errors.New("invalid request")
var ErrShort = errors.New("not enough stock")'''

exercise("rule","Правило без базы данных",
    "Верни новый остаток и nil. При qty ≤ 0 верни прежний остаток и ErrInvalid, при нехватке — прежний остаток и ErrShort. left неотрицателен.",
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
    "Если контекст отменён, верни ctx.Err(). Для SKU или Qty меньше 1 верни ErrInvalid. Иначе один раз вызови Reserve с тем же контекстом, SKU и Qty. Верни его ошибку без изменений.",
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
    "Преобразуй nil в 201, ErrInvalid в 400, ErrShort в 409, остальные ошибки в 500. Учитывай обёртки и не сравнивай тексты ошибок.",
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
    "Реализуй метод Reserve у Meter. Передай вызов Next один раз, измерь промежуток двумя вызовами Now до и после. Один раз передай в Observe длительность и полученную ошибку. Верни ту же ошибку.",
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
    """Склад зарезервировал последний товар. Банк не ответил за две секунды. Можно ли выставить товар на продажу? Если банк уже списал деньги, второй покупатель заберёт оплаченную коробку. Таймаут говорит лишь о том, что магазин не дождался ответа.

Раздели «банк точно отказал» и «результат пока неизвестен». В первом случае можно начинать освобождение резерва. Во втором сохрани ключ платежа, запроси статус по тому же ключу и оставь товар за покупателем до сверки. В реальном магазине нужно также определить предельный срок ожидания и кому передавать спорные случаи. Здесь сроком управляет отдельное событие.

У каждой системы своя транзакция. Магазин не может сделать ROLLBACK в чужом банке. Вместо этого процесс состоит из уже зафиксированных шагов и отдельных действий для компенсации. Такой процесс называют сагой. Освобождение резерва тоже может закончиться ошибкой. Поэтому «отправили команду освободить» и «склад подтвердил освобождение» — два разных состояния.

В этом упражнении процессом управляет один координатор. Он получает событие, смотрит на текущее состояние и выбирает новое состояние и команду. Переход не отправляет команду сам. В следующем уроке мы сохраним изменение и обещание отправки вместе. Повтор события после успешного перехода не должен породить вторую команду.

Что если подтверждение списания пришло уже после начала отмены? Останови автоматические решения и передай случай на сверку. Одного ответа о платеже мало, чтобы понять, успел ли склад освободить товар. Это правило нашего учебного магазина. В другой системе может потребоваться автоматический возврат денег.""",
    """pending + timeout  → unknown   / check
unknown + paid     → confirmed / ship
unknown + declined → releasing / release
releasing + released → cancelled / —""",
    "Слева текущее состояние и входящее событие. Справа следующее состояние и одна команда. Прочерк означает, что отправлять ничего не нужно.",
    "Почему повторная команда на освобождение может быть опасна?",
    "Если каждый вызов просто увеличивает остаток на единицу, повтор создаст товар из воздуха. Храни состояние конкретного резерва и разрешай его освобождение один раз.")

exercise("timeout","Статус банка",
    'Верни "confirm" для paid, "release" для declined, "check" для timeout, pending и любого незнакомого ответа.',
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
    'Для положительного номера заказа и команды check, ship или release верни строку order/<номер>/<команда>. В остальных случаях верни пустую строку. Номер попытки не входит в ключ. Для strconv.Itoa добавь import "strconv".',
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
    "Верни новое состояние и команду. Из pending по timeout переходи в unknown с check. Из pending или unknown по paid переходи в confirmed с ship, по declined в releasing с release. Из releasing по released переходи в cancelled. Из releasing или cancelled по paid переходи в review. У последних двух правил команда пустая. В остальных случаях сохрани состояние и верни пустую команду.",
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
    "Примени события слева направо к переданному состоянию через готовый Step. Верни конечное состояние и команды в порядке появления. Не сохраняй пустые команды. Если команд нет, верни nil вместо списка.",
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
    """Событие paid пришло в две копии приложения. Обе видят pending, обе хотят отправить товар. Даже правильная функция Step не знает, что её сосед принял такое же решение. Нужно согласовать чтение и запись между процессами.

У каждой лаборатории есть таблицы deliveries и dispatch_outbox. В первой лежит текущее состояние заказа. Вторая хранит ещё не отправленные команды. Ограничение на пару (order_id, action) соответствует правилам нашего магазина. Одну и ту же команду для одного заказа создаём только один раз. В системе с частичными отгрузками понадобился бы ещё и номер отгрузки.

Первый обработчик открывает транзакцию и читает заказ с FOR UPDATE. Второй ждёт ту же строку. Первый вызовет Step, обновит состояние и добавит команду, если она нужна. Только после COMMIT второй увидит уже обновлённое состояние при Read Committed. Для повторного paid функция Step теперь вернёт пустую команду.

Все запросы между BeginTx и Commit выполняй через tx. Сразу после успешного старта поставь defer tx.Rollback(). При раннем выходе он отменит изменения. После успешного Commit откатывать уже нечего. Ошибку Commit обязательно передай вызывающему коду. Если вставить команду не удалось, заказ не должен остаться подтверждённым.

Для ручного осмотра выполни в терминале psql -c 'TABLE deliveries' и psql -c 'TABLE dispatch_outbox'. Проверка сбрасывает обе таблицы перед каждым сценарием. В первых задачах работаешь с отдельными шагами. В финале есть готовая Step, а всю транзакцию пишешь самостоятельно. Отправка команд брокеру остаётся отдельной задачей урока «Заказ между базой и брокером».""",
    """tx, err := db.BeginTx(ctx, nil)
if err != nil { return err }
defer tx.Rollback()
var state string
err = tx.QueryRowContext(ctx,
    "SELECT state FROM deliveries WHERE id=$1 FOR UPDATE", id,
).Scan(&state)
if err != nil { return err }
// Здесь можно изменить заказ и записать команду.
return tx.Commit()""",
    "Блокировка живёт до конца транзакции. Успешный Scan означает, что прочитана конкретная строка. Если строки нет, обработай sql.ErrNoRows.",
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
    "В переданной транзакции прочитай state по id из deliveries. Заблокируй строку для обновления. Передай ошибки Scan без замены. Не завершай транзакцию.",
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
    "В переданной транзакции добавь пару id и action в dispatch_outbox. Пустую команду пропускай. Повтор той же пары допустим. Передай остальные ошибки и не завершай транзакцию.",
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
    "В одной транзакции прочитай deliveries по id с блокировкой, вызови готовую Step(state,event), сохрани новое состояние и добавь непустую команду в dispatch_outbox. Дубликат пары пропусти. При отсутствии заказа верни sql.ErrNoRows. Передавай ошибки и откатывай незавершённое. Два параллельных paid должны завершиться успешно с одной ship.",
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
