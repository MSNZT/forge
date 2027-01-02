"""Go entry and exit problems. Reference code stays in the server task registry."""

bank = {}


def variant(lesson, phase, title, goal, signature, body, cases, types="", test_imports=""):
    prefix = "package lab\n\n"
    if types:
        prefix += types + "\n\n"
    prefix += "func " + signature + " {\n"
    exercise = dict(
        id=f"{lesson}-{phase}", assessmentOnly=phase, title=title, goal=goal,
        starter=prefix+'\tpanic("реализуй функцию")\n}\n',
        answer=prefix+"\t"+body.replace("\n","\n\t")+"\n}\n",
        file="solution.go", engine=False, backend=True, go=True,
        note="Объясни результат на одном примере и на границе.",
        hint="Сопоставь поведение функции с условием.",
        test='''package lab

import (
    "reflect"
    "testing"
''' + test_imports + '''
)

func TestContract(t *testing.T) {
    check := func(got, want any) {
        t.Helper()
        if !reflect.DeepEqual(got, want) {
            t.Fatalf("Получено %#v, ожидалось %#v", got, want)
        }
    }
    _ = check
''' + cases + '\n}\n',
    )
    bank.setdefault(str(lesson), []).append(exercise)


variant(76, "entry", "Время сборки",
        "На настройку уходит setup минут один раз. Для каждого из jobs заданий нужно ещё perJob минут. Верни общую длительность при последовательном выполнении. Настройка выполняется и при пустой очереди.",
        "BuildTime(setup, jobs, perJob int) int",
        "return setup + jobs*perJob",
        """    check(BuildTime(5, 0, 3), 5)
    check(BuildTime(4, 6, 3), 22)
    check(BuildTime(0, 3, 5), 15)
    check(BuildTime(9, 2, 0), 9)""")
variant(76, "exam", "Свободный объём",
        "В архиве осталось capacity байт. Заголовок занимает header байт. Остаток заполняют целыми записями по size байт. Верни число записей и оставшиеся после них свободные байты. Гарантируется 0 ≤ header ≤ capacity и size > 0.",
        "Archive(capacity, header, size int) (int, int)",
        "available := capacity - header\nreturn available / size, available % size",
        """    for _, v := range [][3]int{{100, 4, 16}, {10, 10, 3}, {8, 3, 9}, {197, 8, 10}, {31, 0, 1}} {
        n, left := Archive(v[0], v[1], v[2])
        check(n, (v[0]-v[1])/v[2])
        check(left, (v[0]-v[1])%v[2])
    }""")

variant(77, "entry", "Вход на мероприятие",
        "Гость проходит, если билет оплачен, ещё не использован и возраст не меньше 16. Верни решение.",
        "Admit(age int, paid, used bool) bool",
        "return paid && !used && age >= 16",
        """    for _, age := range []int{14,15,16,17,60} {
        for _, paid := range []bool{false,true} {
            for _, used := range []bool{false,true} {
                check(Admit(age,paid,used), age>=16 && paid && !used)
            }
        }
    }""")
variant(77, "exam", "Стоимость хранения",
        "Отрицательное число days недопустимо — верни 0 и false. Обычным клиентам первые 2 дня бесплатны, подписчикам — 5. Каждый день сверх бесплатного срока стоит 30. Для допустимого срока верни стоимость и true.",
        "Storage(days int, member bool) (int, bool)",
        """if days < 0 { return 0, false }
free := 2
if member { free = 5 }
if days <= free { return 0, true }
return (days-free)*30, true""",
        """    for _, days := range []int{-3,-1,0,1,2,3,4,5,6,9,30} {
        for _, member := range []bool{true,false} {
            amount, ok := Storage(days, member)
            limit := 2
            if member { limit = 5 }
            check(ok, days >= 0)
            check(amount, 30*max(days-limit,0))
        }
    }""")

variant(78, "entry", "Первая просрочка",
        "В срезе minutes записаны сроки доставки. Верни индекс первой доставки строго дольше limit. Если такой нет, верни −1. Вход не меняй.",
        "FirstLate(minutes []int, limit int) int",
        """for i, m := range minutes {
    if m > limit { return i }
}
return -1""",
        """    a := []int{7,8,9,15}
    check(FirstLate(a,8),2)
    check(FirstLate(a,6),0)
    check(FirstLate(a,15),-1)
    check(FirstLate(nil,3),-1)
    check(a, []int{7,8,9,15})""")
variant(78, "exam", "Когда сработает лимит",
        "По порядку приходят неотрицательные расходы costs. Верни индекс первой операции, после которой общая сумма строго превысила budget, и сумму с этой операцией. Если лимит не превышен, верни −1 и итог. Бюджет неотрицательный, вход менять нельзя.",
        "OverBudget(costs []int, budget int) (int, int)",
        """sum := 0
for i, price := range costs {
    sum += price
    if sum > budget { return i, sum }
}
return -1, sum""",
        """    for _, tc := range []struct{ a []int; b, idx, sum int }{
        {nil, 0, -1, 0}, {[]int{5,0,2,8},5,2,7}, {[]int{1,1,1},3,-1,3},
        {[]int{7,2},1,0,7}, {[]int{0,0,1},0,2,1}, {[]int{3,4,2},8,2,9},
    } {
        before := append([]int(nil),tc.a...)
        idx, sum := OverBudget(tc.a,tc.b)
        check(idx,tc.idx)
        check(sum,tc.sum)
        check(tc.a,before)
    }""")

variant(79, "entry", "Наличие книги",
        "В словаре каталога для каждого кода хранится карточка. Верни количество книг на полке и признак существования карточки. Если записи нет, верни 0 и false. Нуль экземпляров допускается.",
        "OnShelf(catalog map[string]Book, code string) (int, bool)",
        "book, ok := catalog[code]\nreturn book.Copies, ok",
        """    catalog := map[string]Book{"a": {0}, "b": {7}}
    for _, key := range []string{"a","b","c"} {
        count, ok := OnShelf(catalog,key)
        check(count,catalog[key].Copies)
        check(ok,key!="c")
    }
    n, found := OnShelf(nil,"a")
    check(n,0)
    check(found,false)""",
        "type Book struct { Copies int }")
variant(79, "exam", "Перемещение между складами",
        "Перемести qty единиц из from в to и верни true. Оба склада должны существовать, отличаться друг от друга, qty должно быть положительным, а запаса должно хватать. Иначе верни false и ничего не меняй. Склад с нулевым остатком сохраняется. Словарь может быть nil.",
        "Move(stock map[string]int, from, to string, qty int) bool",
        """source, hasSource := stock[from]
_, hasTarget := stock[to]
if !hasSource || !hasTarget || from == to || qty <= 0 || source < qty {
    return false
}
stock[from] -= qty
stock[to] += qty
return true""",
        """    stock := map[string]int{"a": 5, "b": 0, "c": 2}
    check(Move(nil,"a","b",1),false)
    for _, tc := range []struct{from, to string; n int}{
        {"a","b",0}, {"a","b",-1}, {"a","b",6}, {"a","a",1},
        {"a","x",1}, {"x","a",1}, {"b","a",1},
    } {
        check(Move(stock,tc.from,tc.to,tc.n),false)
        check(stock,map[string]int{"a":5,"b":0,"c":2})
    }
    check(Move(stock,"a","b",5),true)
    check(Move(stock,"b","c",3),true)
    check(stock,map[string]int{"a":0,"b":2,"c":5})""")

variant(34, "entry", "Хвост истории",
    "Верни последние n элементов в исходном порядке. Если n больше длины, верни все. При n ≤ 0 или пустом входе верни nil. Изменения результата не должны затрагивать вход.",
    "Recent(ids []int, n int) []int",
    """if n <= 0 || len(ids)==0 { return nil }
if n > len(ids) { n=len(ids) }
return append([]int(nil), ids[len(ids)-n:]...)""",
    """    check(Recent(nil,1), []int(nil))
    for _, n := range []int{-2,0,1,3,4,10} {
        ids:=[]int{1,2,2,4}
        got:=Recent(ids,n)
        check(got,append([]int(nil),ids[len(ids)-min(max(n,0),4):]...))
        if len(got)>0 { got[0]=-1 }
        check(ids,[]int{1,2,2,4})
    }""")
variant(34, "exam", "Превью уведомления",
    "Верни первые limit кодовых точек корректной UTF-8 строки и признак того, что часть текста отброшена. Отрицательный лимит считай нулём. Многоточие не добавляй.",
    "Preview(text string, limit int) (string, bool)",
    """if limit < 0 { limit=0 }
for i := range text {
    if limit==0 { return text[:i],true }
    limit--
}
return text,false""",
    """    for _, text:=range []string{"","go","кофе","🛠 Go","é"} {
        r:=[]rune(text)
        for n:=-1;n<=len(r)+1;n++ {
            got,cut:=Preview(text,n)
            k:=min(max(n,0),len(r))
            check(got,string(r[:k]))
            check(cut,k<len(r))
        }
    }""")
variant(83, "entry", "Лимит курьера",
    "Реализуй метод у *Bag. Добавь положительный вес, если новый вес не превысит Capacity. Сообщи об успехе. При отказе сохрани состояние. Исходный вес от нуля до Capacity.",
    "(b *Bag) Load(weight int) bool",
    """if weight<=0 || weight>b.Capacity-b.Used { return false }
b.Used+=weight
return true""",
    """    b:=Bag{Capacity:8,Used:2}
    for _,x:=range []struct{n int; ok bool; used int}{{-1,false,2},{0,false,2},{7,false,2},{4,true,6},{2,true,8},{1,false,8}} {
        check(b.Load(x.n),x.ok)
        check(b,Bag{8,x.used})
    }""","type Bag struct { Capacity, Used int }")
variant(83, "exam", "Резервный каталог",
    "Сначала запроси цену по коду в основном каталоге. При отсутствии вызови резервный. Нулевая цена допустима. Если кода нигде нет, верни 0 и false. Каждый каталог опрашивай максимум один раз.",
    "LookupPrice(primary, reserve Catalog, code string) (int, bool)",
    """if v,ok:=primary.Price(code); ok { return v,true }
if v,ok:=reserve.Price(code); ok { return v,true }
return 0,false""",
    """    var calls []string
    main:=source(func(k string)(int,bool){ calls=append(calls,"main/"+k); return 0,k=="gift" })
    alt:=source(func(k string)(int,bool){ calls=append(calls,"alt/"+k); return 10,k=="tea" })
    for _,s:=range []string{"gift","tea","missing"} {
        calls=nil
        price,ok:=LookupPrice(main,alt,s)
        check(price,map[string]int{"tea":10}[s])
        check(ok,s!="missing")
        want:=[]string{"main/"+s}
        if s!="gift" { want=append(want,"alt/"+s) }
        check(calls,want)
    }""","type Catalog interface { Price(string) (int, bool) }")
bank["83"][-1]["test"] += """
type source func(string)(int,bool)
func (f source) Price(k string)(int,bool) { return f(k) }
"""

variant(84, "entry", "Соседние повторы",
    "Сожми каждую серию одинаковых соседних значений в одно значение. Порядок сохрани, вход не меняй. Для пустого среза верни nil.",
    "CompactRuns[T comparable](in []T) []T",
    """var out []T
for i,v:=range in {
    if i==0 || v!=in[i-1] { out=append(out,v) }
}
return out""",
    """    check(CompactRuns([]int{}),[]int(nil))
    check(CompactRuns([]string{"","a","a","",""}),[]string{"","a",""})
    type ID struct{ N int }
    ids:=[]ID{{1},{1},{2},{1}}
    check(CompactRuns(ids),[]ID{{1},{2},{1}})
    check(ids,[]ID{{1},{1},{2},{1}})""")
variant(84, "exam", "Две очереди",
    "Раздели вход по функции accept на два среза. Первый содержит принятые значения, второй остальные. Сохрани порядок внутри каждой группы. Вызывай accept один раз на элемент слева направо. Пустая группа — nil. Вход не меняй.",
    "SplitBy[T any](in []T, accept func(T) bool) ([]T, []T)",
    """var yes,no []T
for _,v:=range in {
    if accept(v) { yes=append(yes,v) } else { no=append(no,v) }
}
return yes,no""",
    """    var seen []int
    src:=[]int{4,1,2,1}
    y,n:=SplitBy(src,func(x int)bool{seen=append(seen,x);return x%2==0})
    check(y,[]int{4,2});check(n,[]int{1,1})
    check(src,[]int{4,1,2,1});check(seen,src)
    a,b:=SplitBy([][]int{{1},{}},func([]int)bool{return false})
    check(a,[][]int(nil));check(b,[][]int{{1},{}})
    a,b=SplitBy([][]int{},func([]int)bool{panic("empty")})
    check(a,[][]int(nil));check(b,[][]int(nil))""")

variant(35, "entry", "Сбой импорта",
    "Если передан nil, верни nil. В остальных случаях добавь перед текстом ошибки имя файла и разделитель «: ». Исходная ошибка должна находиться через errors.Is даже под несколькими обёртками.",
    "ImportError(file string, err error) error",
    """if err==nil { return nil }
return fmt.Errorf("%s: %w",file,err)""",
    """    check(ImportError("a",nil),nil)
    cause:=errors.New("bad row")
    for _,file:=range []string{"a.csv","2025/price%2.csv"} {
        err:=ImportError(file,fmt.Errorf("parse: %w",cause))
        check(errors.Is(err,cause),true)
        check(err.Error(),file+": parse: bad row")
    }""",'import "fmt"', '    "errors"\n    "fmt"')
variant(35, "exam", "Двухбайтовая метка",
    "Прочитай ровно два байта из r. При успехе верни их строкой, оставив остальной поток нетронутым. При пустом потоке верни пустую строку и io.EOF, при одном байте и конце потока — пустую строку и io.ErrUnexpectedEOF. Другую ошибку чтения сохрани.",
    "ReadTag(r io.Reader) (string, error)",
    """var tag [2]byte
if _,err:=io.ReadFull(r,tag[:]); err!=nil { return "",err }
return string(tag[:]),nil""",
    """    for _,x:=range []struct{input, want string; err error}{{"","",io.EOF},{"x","",io.ErrUnexpectedEOF},{"xy","xy",nil},{"xyz","xy",nil}} {
        r:=strings.NewReader(x.input)
        v,err:=ReadTag(iotest.OneByteReader(r))
        check(v,x.want);check(err,x.err);check(r.Len(),max(len(x.input)-2,0))
    }
    v,err:=ReadTag(iotest.ErrReader(io.ErrClosedPipe))
    check(v,"");check(err,io.ErrClosedPipe)""",'import "io"', '    "io"\n    "strings"\n    "testing/iotest"')

variant(36, "entry", "Первый доступный источник",
    "Дождись одного значения из a или b. Закрытый пустой источник пропускай. Если оба исчерпаны, верни 0 и false. Нуль из открытого источника — допустимое значение. nil считается отключённым источником. Чужие каналы не закрывай.",
    "FirstLive(a,b <-chan int) (int,bool)",
    """for a!=nil || b!=nil {
    select {
    case v,ok:=<-a:
        if ok { return v,true }
        a=nil
    case v,ok:=<-b:
        if ok { return v,true }
        b=nil
    }
}
return 0,false""",
    """    closed:=make(chan int); close(closed)
    for _,idle:=range []chan int{nil,closed,make(chan int)} {
        src:=make(chan int,1);src<-0
        v,ok:=FirstLive(idle,src);check(v,0);check(ok,true)
        src<-9;close(src)
        v,ok=FirstLive(src,idle);check(v,9);check(ok,true)
    }
    v,ok:=FirstLive(closed,nil);check(v,0);check(ok,false)
    v,ok=FirstLive(nil,nil);check(v,0);check(ok,false)
    c:=make(chan int)
    go func(){c<-8}()
    v,ok=FirstLive(c,nil);check(v,8);check(ok,true)""")
variant(36, "exam", "Незавершённая выгрузка",
    "Суммируй числа до закрытия in. При закрытии верни сумму и nil. Если во время ожидания отменён ctx, верни уже накопленное и context.Cause(ctx). При одновременной готовности допустима любая ветка. Канал может быть nil.",
    "Collect(ctx context.Context, in <-chan int) (int,error)",
    """sum:=0
for {
    select {
    case <-ctx.Done(): return sum,context.Cause(ctx)
    case v,ok:=<-in:
        if !ok { return sum,nil }
        sum+=v
    }
}""",
    """    base:=context.Background()
    c:=make(chan int,2);c<-11;c<- -3;close(c)
    v,err:=Collect(base,c);check(v,8);check(err,nil)
    ctx,cancel:=context.WithCancelCause(base)
    defer cancel(nil)
    stop:=errors.New("stop export")
    live:=make(chan int)
    go func(){live<-5;live<-2;cancel(stop)}()
    v,err=Collect(ctx,live);check(v,7);check(err==stop,true)
    v,err=Collect(ctx,nil);check(v,0);check(err==stop,true)""",'import "context"', '    "context"\n    "errors"')

variant(37, "entry", "Нумерация талонов",
    "Реализуй потокобезопасный метод *Tickets. Каждый вызов продвигает счётчик конкретного экземпляра на один и возвращает новый номер. Нулевое значение структуры выдаёт первым номер 1.",
    "(q *Tickets) Next() int",
    """q.mu.Lock()
defer q.mu.Unlock()
q.last++
return q.last""",
    """    var q,other Tickets
    got:=make(chan int,128)
    for i:=0;i<128;i++ { go func(){got<-q.Next()}() }
    seen:=map[int]bool{}
    for i:=0;i<128;i++ { seen[<-got]=true }
    for i:=1;i<=128;i++ { check(seen[i],true) }
    check(other.Next(),1);check(q.Next(),129)""",
    'import "sync"\n\ntype Tickets struct { mu sync.Mutex; last int }')
variant(37, "exam", "Один исполнитель на ключ",
    "Вызовы Claim могут идти параллельно. Для каждой строки, включая пустую, только первый вызов на этом Registry возвращает true. Остальные получают false. Поддержи нулевое значение структуры. Ключи остаются заняты навсегда.",
    "(r *Registry) Claim(key string) bool",
    """r.mu.Lock()
defer r.mu.Unlock()
if r.keys==nil { r.keys=make(map[string]bool) }
if r.keys[key] { return false }
r.keys[key]=true
return true""",
    """    var r,other Registry
    keys:=[]string{"","A","a","go"}
    results:=make(chan string,200)
    var wg sync.WaitGroup
    for i:=0;i<50;i++ {
        for _,k:=range keys {
            wg.Add(1)
            go func(key string){defer wg.Done();if r.Claim(key){results<-key}}(k)
        }
    }
    wg.Wait();close(results)
    wins:=map[string]int{}
    for k:=range results {wins[k]++}
    for _,k:=range keys {check(wins[k],1);check(r.Claim(k),false);check(other.Claim(k),true)}""",
    'import "sync"\n\ntype Registry struct { mu sync.Mutex; keys map[string]bool }','    "sync"')

variant(38, "entry", "Выбор отчёта",
    "Обработчик Report принимает GET. Для других методов верни 405 и Allow: GET. При GET нужен ровно один параметр day с непустым значением, иначе верни 400. При успехе ответь кодом 200, Content-Type: text/plain и декодированным значением day без перевода строки. Остальные параметры игнорируй.",
    "Report(w http.ResponseWriter, r *http.Request)",
    """if r.Method != http.MethodGet {
    w.Header().Set("Allow","GET")
    w.WriteHeader(http.StatusMethodNotAllowed)
    return
}
days:=r.URL.Query()["day"]
if len(days)!=1 || days[0]=="" {
    w.WriteHeader(http.StatusBadRequest)
    return
}
w.Header().Set("Content-Type","text/plain")
w.Write([]byte(days[0]))""",
    """    for _,x:=range []struct{method,path string; code int; want string}{
        {"GET","/report?day=Fri&lang=en",200,"Fri"},
        {"GET","/report?day=New%20Year",200,"New Year"},
        {"GET","/report",400,""},{"GET","/report?day=",400,""},
        {"GET","/report?day=1&day=1",400,""},{"GET","/report?day=1&day=",400,""},
        {"POST","/report",405,""},{"HEAD","/report?day=Fri",405,""},
    } {
        w:=httptest.NewRecorder()
        Report(w,httptest.NewRequest(x.method,x.path,nil))
        res:=w.Result()
        res.Body.Close()
        check(res.StatusCode,x.code)
        if x.code==405 { check(res.Header.Get("Allow"),"GET") }
        if x.code==200 {
            check(res.Header.Get("Content-Type"),"text/plain")
            check(w.Body.String(),x.want)
        }
    }""", 'import "net/http"', '    "net/http/httptest"')

variant(38, "exam", "Приём уведомлений",
    "Реализуй Notice. Только POST, иначе 405 с Allow: POST. Для POST предел тела 64 байта включительно. При превышении ответь 413, при другой ошибке чтения — 400. Тело должно содержать один JSON-объект с полем id типа int больше нуля. Неизвестные поля, пустое тело и лишние значения дают 400. Пробелы вокруг объекта допустимы и входят в размер. При успехе верни 204 без тела.",
    "Notice(w http.ResponseWriter, r *http.Request)",
    """if r.Method!="POST" {
    w.Header().Set("Allow","POST")
    w.WriteHeader(405)
    return
}
data,err:=io.ReadAll(io.LimitReader(r.Body,65))
if len(data)>64 { w.WriteHeader(413); return }
if err!=nil { w.WriteHeader(400); return }
var n struct { ID int `json:"id"` }
d:=json.NewDecoder(bytes.NewReader(data))
d.DisallowUnknownFields()
if d.Decode(&n)!=nil || n.ID<=0 || d.Decode(new(any))!=io.EOF {
    w.WriteHeader(400)
    return
}
w.WriteHeader(204)""",
    """    send:=func(method string, body io.Reader, want int){
        t.Helper()
        w:=httptest.NewRecorder()
        Notice(w,httptest.NewRequest(method,"/notice",body))
        res:=w.Result()
        res.Body.Close()
        check(res.StatusCode,want)
        if want==405 { check(res.Header.Get("Allow"),"POST") }
        if want==204 { check(w.Body.Len(),0) }
    }
    valid:=`{"id":7}`
    for _,raw:=range []string{"","null","[]","{}",`{"id":0}`,`{"id":-5}`,`{"id":"7"}`,`{"id":1.5}`,`{"id":2,"note":"x"}`,valid+"{}",valid+" null",valid+"!"} {
        send("POST",strings.NewReader(raw),400)
    }
    for _,n:=range []int{len(valid),63,64,65,112} {
        code:=204
        if n>64 {code=413}
        send("POST",strings.NewReader(valid+strings.Repeat(" ",n-len(valid))),code)
    }
    send("POST",strings.NewReader(" "+valid),204)
    send("POST",strings.NewReader(strings.Repeat("я",33)),413)
    send("POST",io.MultiReader(strings.NewReader(valid),iotest.ErrReader(io.ErrClosedPipe)),400)
    send("GET",nil,405)
    send("PUT",strings.NewReader(strings.Repeat("x",100)),405)""",
    'import (\n    "bytes"\n    "encoding/json"\n    "io"\n    "net/http"\n)',
    '    "io"\n    "net/http/httptest"\n    "strings"\n    "testing/iotest"')


# Independent entry and exam tasks for architecture, events and queues.
variant(53, "entry", "Пик одновременных сессий",
        "Интервалы [start, end) задают периоды, когда пользователь был онлайн. Верни максимальное число одновременно активных сессий. Пары с start >= end игнорируй. Вход не меняй.\nПример\n[0,3), [1,4), [3,5) → 2: в момент 3 первая уже закрыта, третья открыта.",
        "PeakSessions(spans [][2]int) int",
        """if len(spans)==0 { return 0 }
    type event struct{ t, d int }
    ev:=make([]event,0,len(spans)*2)
    for _,s:=range spans {
        if s[0]<s[1] { ev=append(ev,event{s[0],1},event{s[1],-1}) }
    }
    sort.Slice(ev,func(i,j int)bool{
        if ev[i].t!=ev[j].t { return ev[i].t<ev[j].t }
        return ev[i].d<ev[j].d
    })
    cur,best:=0,0
    for _,e:=range ev { cur+=e.d; if cur>best {best=cur} }
    return best""",
        """    if got:=PeakSessions([][2]int{{0,3},{1,4},{3,5}}); got!=2 {t.Fatal("Пример",got)}
    if got:=PeakSessions([][2]int{{2,2},{-3,0},{0,4}}); got!=1 {t.Fatal("Совпадающие границы",got)}
    if got:=PeakSessions([][2]int{{-3,0},{0,4},{0,2}}); got!=2 {t.Fatal("Общий момент",got)}
    if got:=PeakSessions(nil); got!=0 {t.Fatal("Пусто",got)}
    src:=[][2]int{{0,2},{1,3}}
    _=PeakSessions(src)
    if !reflect.DeepEqual(src,[][2]int{{0,2},{1,3}}) {t.Fatal("Вход изменён")}""",
        types='import "sort"', test_imports="")

variant(53, "exam", "Сколько обработчиков нужно",
        "Среднее время запроса latencyMs миллисекунд, интенсивность rate запросов в секунду, запас factor в процентах (10 означает +10%). Верни минимальное целое число обработчиков, которые выдержат нагрузку с запасом. Для rate <= 0 верни 0. latencyMs > 0, factor >= 0. Округление вверх.\nПример\nlatencyMs=50, rate=18, factor=10 → нагрузка 19.8 запроса/с, занятость 0.99 → 1 обработчик.",
        "Workers(latencyMs, rate, factor int) int",
        """if rate<=0 { return 0 }
    need:=float64(latencyMs)*float64(rate)*(100+float64(factor))/100000
    n:=int(need)
    if float64(n)<need { n++ }
    if n<1 { n=1 }
    return n""",
        """    for _,c:=range []struct{l,r,f,w int}{{50,18,10,1},{50,20,0,1},{100,100,0,10},{200,50,20,12},{1,1,0,1},{10,0,50,0}} {
        if got:=Workers(c.l,c.r,c.f); got!=c.w {t.Fatalf("%+v: получено %d",c,got)}
    }""",
        types="", test_imports="")

variant(54, "entry", "Номер раздела",
        "Ключ сообщения key непустой. Верни номер раздела от 0 до partitions-1, используя сумму байтов ключа по модулю partitions. При partitions <= 0 верни -1. Одинаковый ключ всегда даёт один номер.\nПример\nPartition(\"order-17\", 4) → сумма байтов mod 4\nPartition(\"order-17\", 0) → -1",
        "Partition(key string, partitions int) int",
        """if partitions<=0 { return -1 }
    sum:=0
    for i:=0;i<len(key);i++ { sum+=int(key[i]) }
    return sum%partitions""",
        """    for _,k:=range []string{"a","order-17","ключ","x"} {
        for _,n:=range []int{1,3,7} {
            got:=Partition(k,n)
            if got<0 || got>=n || got!=Partition(k,n) {t.Fatal(k,n,got)}
        }
    }
    if Partition("a",0)!=-1 || Partition("a",-2)!=-1 {t.Fatal("Границы разделов")}
    // Same key must stay stable across calls.
    if Partition("orders",5)!=Partition("orders",5) {t.Fatal("Нестабильный выбор")}""")

variant(54, "exam", "Диапазон чтения",
        "В журнале есть записи с позициями 0..total-1. Читатель стартует с offset start включительно и хочет не больше limit записей. Верни количество реально доступных записей и следующий offset. Если total < 0 считай его равным 0. Если start < 0 считай 0, если start >= total верни 0 и total. limit <= 0 даёт 0 записей и неизменный start (в допустимых границах).\nПример\ntotal=10, start=4, limit=3 → 3 записи, следующий offset 7\nstart=9, limit=5 → 1 запись, offset 10",
        "ReadRange(total, start, limit int) (int, int)",
        """if total<0 { total=0 }
    if start<0 { start=0 }
    if start>total { start=total }
    if limit<=0 || start==total { return 0,start }
    left:=total-start
    if limit>left { limit=left }
    return limit,start+limit""",
        """    for _,c:=range []struct{t,s,l,n,next int}{
        {10,4,3,3,7},{10,9,5,1,10},{10,10,5,0,10},{10,12,3,0,10},
        {-1,0,2,0,0},{0,0,2,0,0},{8,-2,4,4,4},{8,2,0,0,2},{8,2,-3,0,2},
    } {
        n,next:=ReadRange(c.t,c.s,c.l)
        if n!=c.n || next!=c.next {t.Fatalf("%+v: %d %d",c,n,next)}
    }""")

variant(55, "entry", "Окно подтверждений",
        "Воркер получил delivered сообщений и уже подтвердил acked. Ему разрешено держать одновременно не больше prefetch неподтверждённых. Верни, сколько ещё сообщений можно взять прямо сейчас, не превышая prefetch, и можно ли взять хотя бы одно. Если acked > delivered или prefetch <= 0, верни 0 и false.\nПример\ndelivered=10, acked=4, prefetch=3 → можно взять 3, true\nacked=10 при prefetch=2 → 0, false",
        "CanTake(delivered, acked, prefetch int) (int, bool)",
        """if prefetch<=0 || acked>delivered || acked<0 || delivered<0 { return 0,false }
    pending:=delivered-acked
    room:=prefetch-pending
    if room<0 { room=0 }
    return room, room>0""",
        """    for _,c:=range []struct{d,a,p,w int; ok bool}{
        {4,2,3,1,true},{10,10,2,2,true},{10,7,3,0,false},{10,4,3,0,false},
        {5,8,4,0,false},{0,0,1,1,true},{5,5,0,0,false},
    } {
        w,ok:=CanTake(c.d,c.a,c.p)
        if w!=c.w || ok!=c.ok {t.Fatalf("%+v: %d %v",c,w,ok)}
    }""")

variant(55, "exam", "Пауза перед повтором",
        "Сообщение не обработалось с попытки attempt (начиная с 1). Пауза равна base на первой попытке и удваивается до limit включительно. Верни паузу. При attempt < 1 считай первую попытку. Если base <= 0 или limit <= 0 верни 0. Ограничение по допустимому диапазону то же, что в пакете.\nПример\nBackoffDelay(1, 100, 1000) → 100\nBackoffDelay(4, 100, 1000) → 800\nBackoffDelay(9, 100, 1000) → 1000",
        "BackoffDelay(attempt, base, limit int) int",
        """if attempt<1 { attempt=1 }
    if base<=0 || limit<=0 { return 0 }
    d:=base
    for i:=1;i<attempt && d<limit;i++ {
        if d>limit/2 { return limit }
        d*=2
    }
    if d>limit { return limit }
    return d""",
        """    for _,c:=range []struct{a,b,l,w int}{
        {1,100,1000,100},{2,100,1000,200},{4,100,1000,800},
        {9,100,1000,1000},{0,100,1000,100},{3,0,1000,0},{3,100,0,0},{100,7,500,500},
    } {
        if got:=BackoffDelay(c.a,c.b,c.l); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(64, "entry", "Следующий offset",
        "Рассчитай следующую позицию чтения для одного раздела Kafka. Сначала замени отрицательный first на 0. Если last меньше полученного начала, пакет пуст и нужно вернуть это начало. Иначе все записи от начала до last включительно успешно обработаны по порядку. Верни last + 1. Результат помещается в int.\nПример\nNextOffset(10, 10) → 11\nNextOffset(4, 3) → 4\nNextOffset(-3, 2) → 3",
        "NextOffset(first, last int) int",
        """if first<0 { first=0 }
    if last<first { return first }
    return last+1""",
        """    for _,c:=range []struct{f,l,w int}{{10,10,11},{4,3,4},{-3,2,3},{-4,-1,0},{0,0,1},{7,8,9}} {
        if got:=NextOffset(c.f,c.l); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(64, "exam", "Повторная доставка ключей",
        "На вход приходят идентификаторы событий events в порядке доставки. Верни срез уникальных идентификаторов в порядке первого появления. Для nil и пустого среза верни nil. Сравнивай строки точно, без изменения регистра. Пустая строка тоже считается идентификатором в этой задаче. Вход не меняй. Время линейное по числу событий.\nПример\n[\"a\",\"b\",\"a\",\"c\",\"b\"] → [\"a\",\"b\",\"c\"]",
        "UniqueEvents(events []string) []string",
        """if len(events)==0 { return nil }
    seen:=make(map[string]bool,len(events))
    out:=make([]string,0,len(events))
    for _,e:=range events {
        if !seen[e] { seen[e]=true; out=append(out,e) }
    }
    return out""",
        """    src:=[]string{"a","b","a","c","b"}
    got:=UniqueEvents(src)
    if !reflect.DeepEqual(got,[]string{"a","b","c"}) {t.Fatal(got)}
    if UniqueEvents(nil)!=nil {t.Fatal("Пустой вход должен дать nil")}
    if !reflect.DeepEqual(UniqueEvents([]string{"x"}),[]string{"x"}) {t.Fatal("Один элемент")}
    if !reflect.DeepEqual(src,[]string{"a","b","a","c","b"}) {t.Fatal("Вход изменён")}""",
        test_imports="")

variant(65, "entry", "Глубина очереди",
        "В начале интервала в очереди было ready доступных сообщений. После этого обработчики получили taken сообщений без подтверждения. Новых публикаций, возвратов и удалений за интервал не было. Сколько сообщений остаётся для выдачи? Верни ready − taken, ограничив результат снизу нулём. Для отрицательного аргумента верни -1. Если смотришь на текущее messages_ready в RabbitMQ, выданные сообщения там уже не учитываются.\nПример\nAvailable(12, 4) → 8\nAvailable(3, 5) → 0",
        "Available(ready, taken int) int",
        """if ready<0 || taken<0 { return -1 }
    left:=ready-taken
    if left<0 { left=0 }
    return left""",
        """    for _,c:=range []struct{r,t,w int}{{12,4,8},{3,5,0},{0,0,0},{-1,2,-1},{4,-2,-1}} {
        if got:=Available(c.r,c.t); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(65, "exam", "Проверка маршрута",
        "Проверь соглашение приложения об именах routing key. Это правило нашего сервиса, сам RabbitMQ допускает и другие ключи. Маршрут состоит из сегментов, разделённых точкой, например billing.paid.vip. Верни true, если все сегменты непусты и каждый состоит только из строчных латинских букв, цифр или дефиса. Пустая строка и двойная точка запрещены. Верхний регистр недопустим.\nПример\nValidRoute(\"billing.paid\") → true\nValidRoute(\"billing..paid\") → false\nValidRoute(\"Billing.paid\") → false",
        "ValidRoute(route string) bool",
        """if route=="" { return false }
    part:=0
    for i:=0;i<len(route);i++ {
        c:=route[i]
        if c=='.' { if part==0 {return false}; part=0; continue }
        if !((c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='-') { return false }
        part++
    }
    return part>0""",
        """    for route,ok:=range map[string]bool{
        "billing.paid":true,"billing.paid.vip":true,"order-17.done":true,
        "billing..paid":false,"Billing.paid":false,"a.":false,".a":false,
        "":false,"a b":false,"a_b":false,"7":true,
    } {
        if got:=ValidRoute(route); got!=ok {t.Fatalf("%q: %v",route,got)}
    }""")

variant(95, "entry", "Проверка запаса",
        "На складе есть остатки stock, по каждому SKU. Заявка просит need по тем же позициям. Верни true, если всех запрошенных количеств хватает. Отрицательные и нулевые позиции в заявке недопустимы и дают false. Лишние ключи stock не мешают.\nПример\nCanReserve(map[7]5, map[7]3) → true\nCanReserve(map[7]2, map[7]3) → false",
        "CanReserve(stock map[int]int, need map[int]int) bool",
        """for sku,qty:=range need {
        if sku<1 || qty<1 || stock[sku]<qty { return false }
    }
    return true""",
        """    if !CanReserve(map[int]int{7:5,8:1},map[int]int{7:3}) {t.Fatal("Хватает")}
    if CanReserve(map[int]int{7:2},map[int]int{7:3}) {t.Fatal("Не хватает")}
    if CanReserve(map[int]int{7:5},map[int]int{7:3,8:1}) {t.Fatal("Нет SKU")}
    if CanReserve(map[int]int{7:5},map[int]int{7:0}) {t.Fatal("Нулевая заявка")}
    if CanReserve(map[int]int{7:5},map[int]int{0:1}) {t.Fatal("Неверный SKU")}
    if !CanReserve(map[int]int{1:2,2:3},map[int]int{}) {t.Fatal("Пустая заявка")}""")

variant(95, "exam", "Скидка без потери типа",
        "В заказе total рублей и процент скидки percent (0..100). Верни итог после скидки, округлённый вниз до целого рубля. При total < 0 или percent вне 0..100 верни -1. Скидка не может сделать итог отрицательным.\nПример\nAfterDiscount(1000, 15) → 850\nAfterDiscount(999, 10) → 899",
        "AfterDiscount(total, percent int) int",
        """if total<0 || percent<0 || percent>100 { return -1 }
    return total*(100-percent)/100""",
        """    for _,c:=range []struct{t,p,w int}{{1000,15,850},{999,10,899},{0,50,0},{100,100,0},{-1,10,-1},{100,101,-1},{100,-1,-1}} {
        if got:=AfterDiscount(c.t,c.p); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(96, "entry", "Безопасный повтор платежа",
        "Клиент отправляет платёж с ключом key. В журнале уже есть ключи keys и результат paid (true — оплачен, false — отклонён). Верни true, если повтор можно не выполнять: ключ уже известен. Пустой ключ недопустим и не считается известным. Срез не меняй.\nПример\nKnownPayment([]string{\"a\"}, \"a\") → true\nKnownPayment([]string{\"a\"}, \"b\") → false",
        "KnownPayment(keys []string, key string) bool",
        """if key=="" { return false }
    for _,k:=range keys { if k==key { return true } }
    return false""",
        """    src:=[]string{"a","b"}
    if !KnownPayment(src,"a") || !KnownPayment(src,"b") {t.Fatal("Известные ключи")}
    if KnownPayment(src,"c") || KnownPayment(src,"") {t.Fatal("Новые и пустые")}
    if KnownPayment(nil,"a") {t.Fatal("Пустой журнал")}
    if !reflect.DeepEqual(src,[]string{"a","b"}) {t.Fatal("Вход изменён")}""",
        test_imports="")

variant(96, "exam", "Выбор компенсации",
        "Состояние заказа state и событие event. Верни действие: для state unknown и event declined — release; для releasing и event released — cancelled; для confirmed и event paid — пусто; для releasing или cancelled и event paid — review. В остальных случаях верни \"\".\nПример\nCompensate(\"unknown\", \"declined\") → \"release\"\nCompensate(\"confirmed\", \"paid\") → \"\"",
        "Compensate(state, event string) string",
        """if state=="unknown" && event=="declined" { return "release" }
    if state=="releasing" && event=="released" { return "cancelled" }
    if (state=="releasing" || state=="cancelled") && event=="paid" { return "review" }
    return "" """.strip(),
        """    for _,c:=range []struct{s,e,w string}{
        {"unknown","declined","release"},{"releasing","released","cancelled"},
        {"confirmed","paid",""},{"releasing","paid","review"},
        {"cancelled","paid","review"},{"pending","paid",""},{"unknown","timeout",""},
    } {
        if got:=Compensate(c.s,c.e); got!=c.w {t.Fatalf("%+v: %q",c,got)}
    }""")


# Independent entry and exam tasks for the algorithms track.
variant(42, "entry", "Два наибольших значения",
        "Верни два наибольших значения среза a с учётом повторений и признак того, что элементов было хотя бы два. Если len(a) < 2, верни 0, 0 и false. Значения могут быть отрицательными. За один проход, вход не меняй.\nПример\n[4, 9, 2, 9] → 9, 9, true\n[-5] → 0, 0, false",
        "TopTwo(a []int) (int, int, bool)",
        """if len(a)<2 { return 0,0,false }
    first,second:=a[0],a[1]
    if second>first { first,second=second,first }
    for _,x:=range a[2:] {
        if x>=first { first,second=x,first } else if x>second { second=x }
    }
    return first,second,true""",
        """    x,y,ok:=TopTwo([]int{4,9,2,9})
    if x!=9 || y!=9 || !ok {t.Fatal(x,y,ok)}
    x,y,ok=TopTwo([]int{-1,-2,-3})
    if x!=-1 || y!=-2 || !ok {t.Fatal(x,y,ok)}
    x,y,ok=TopTwo([]int{7})
    if x!=0 || y!=0 || ok {t.Fatal("Мало элементов")}
    src:=[]int{2,1,3}
    TopTwo(src)
    check(src,[]int{2,1,3})""")

variant(42, "exam", "Лучшая сделка",
        "Дан срез цен a. Верни максимальную разницу a[j] - a[i] при i < j. Если прибыли нет или элементов меньше двух, верни 0. Время O(n), дополнительная память O(1).\nПример\n[7, 1, 5, 3, 6, 4] → 5\n[5, 4, 3] → 0",
        "BestGain(a []int) int",
        """if len(a)<2 { return 0 }
    low,best:=a[0],0
    for _,x:=range a[1:] {
        if x-low>best { best=x-low }
        if x<low { low=x }
    }
    return best""",
        """    for _,c:=range []struct{a []int; w int}{
        {[]int{7,1,5,3,6,4},5},{[]int{5,4,3},0},{[]int{1,2},1},{nil,0},{[]int{3,3,3},0},
    } {
        if got:=BestGain(c.a); got!=c.w {t.Fatalf("%v: %d, нужно %d",c.a,got,c.w)}
    }""")

variant(43, "entry", "Общие значения",
        "Верни количество различных значений, которые встречаются и в a, и в b. Повторы внутри каждого среза считай один раз. Пустые срезы дают 0. Вход не меняй.\nПример\n[1,2,2,3] и [2,3,4] → 2",
        "CommonCount(a, b []int) int",
        """seen:=map[int]bool{}
    for _,x:=range a { seen[x]=true }
    other:=map[int]bool{}
    for _,x:=range b {
        if seen[x] && !other[x] { other[x]=true }
    }
    return len(other)""",
        """    for _,c:=range []struct{a,b []int; w int}{
        {[]int{1,2,2,3},[]int{2,3,4},2},{nil,[]int{1},0},
        {[]int{1,1,1},[]int{1},1},{[]int{5,6},[]int{7,8},0},
    } {
        if got:=CommonCount(c.a,c.b); got!=c.w {t.Fatalf("%v %v: %d",c.a,c.b,got)}
    }""")

variant(43, "exam", "Первый уникальный индекс",
        "Верни индекс первого элемента среза a, значение которого встречается в a ровно один раз. Если такого элемента нет, верни -1. Время линейное, вход не меняй.\nПример\n[4, 5, 4, 6] → 1\n[1, 1] → -1",
        "FirstSingle(a []int) int",
        """counts:=map[int]int{}
    for _,x:=range a { counts[x]++ }
    for i,x:=range a { if counts[x]==1 { return i } }
    return -1""",
        """    for _,c:=range []struct{a []int; w int}{
        {[]int{4,5,4,6},1},{[]int{1,1},-1},{nil,-1},{[]int{9},0},{[]int{2,3,2,3},-1},
    } {
        if got:=FirstSingle(c.a); got!=c.w {t.Fatalf("%v: %d",c.a,got)}
    }""")

variant(44, "entry", "Пары с суммой",
        "Дан неубывающий срез a. Верни количество пар индексов i < j таких, что a[i] + a[j] == target. Каждая пара различных позиций считается отдельно. Отрицательные значения допустимы. Время O(n).\nПример\n[1,2,2,3,4], target=4 → 2 пары индексов (0,3) и (1,2). Это суммы 1+3 и 2+2.\n[1,1,3,3], target=4 → 4 пары. Для каждой единицы подходят обе тройки.",
        "PairCount(a []int, target int) int",
        """l,r,n:=0,len(a)-1,0
    for l<r {
        s:=a[l]+a[r]
        if s<target { l++ } else if s>target { r-- } else {
            if a[l]==a[r] { k:=r-l+1; return n+k*(k-1)/2 }
            lc,rc:=1,1
            for l+1<r && a[l+1]==a[l] { l++; lc++ }
            for r-1>l && a[r-1]==a[r] { r--; rc++ }
            n+=lc*rc; l++; r--
        }
    }
    return n""",
        """    for _,c:=range []struct{a []int; t int; w int}{
        {[]int{1,2,2,3,4},4,2},{[]int{1,1,1},2,3},{[]int{-2,0,2},0,1},
        {nil,0,0},{[]int{1,2,3},7,0},{[]int{2,2,2},4,3},
    } {
        if got:=PairCount(c.a,c.t); got!=c.w {t.Fatalf("%v %d: %d",c.a,c.t,got)}
    }""")

variant(44, "exam", "Окно с одной ошибкой",
        "Строка s состоит из символов 0 и 1. Верни максимальную длину непрерывного участка, в котором можно заменить не более одного символа 0 на 1, чтобы все символы стали единицами. Длина измеряется в байтах ASCII. Для пустой строки верни 0.\nПример\n\"1101101\" → 5. В первых пяти символах один ноль. Любой участок длины 6 содержит два нуля.\n\"000\" → 1",
        "LongestOnes(s string) int",
        """left,zeros,best:=0,0,0
    for right:=0; right<len(s); right++ {
        if s[right]=='0' { zeros++ }
        for zeros>1 {
            if s[left]=='0' { zeros-- }
            left++
        }
        if right-left+1>best { best=right-left+1 }
    }
    return best""",
        """    for _,c:=range []struct{s string; w int}{
        {"1101101",5},{"000",1},{"111",3},{"",0},{"10",2},{"101010",3},
    } {
        if got:=LongestOnes(c.s); got!=c.w {t.Fatalf("%q: %d",c.s,got)}
    }""")

variant(45, "entry", "Убрать соседние пары",
        "Удали из строки s все соседние пары одинаковых рун. После удаления сравни вновь оказавшиеся рядом символы. Обрабатывай слева направо как стек. Если стек пуст, верни пустую строку. Вход не меняй.\nПример\n\"abbac\" → \"c\"\n\"aa\" → \"\"",
        "Collapse(s string) string",
        """var st []rune
    for _,r:=range s {
        if len(st)>0 && st[len(st)-1]==r { st=st[:len(st)-1] } else { st=append(st,r) }
    }
    return string(st)""",
        """    for s,w:=range map[string]string{"abbac":"c","aa":"","abba":"","abc":"abc","":"","aabccba":"a"} {
        if got:=Collapse(s); got!=w {t.Fatalf("%q: %q",s,got)}
    }""")

variant(45, "exam", "Следующий тёплый день",
        "Для каждого дня i верни число дней до первого дня j > i с температурой строго выше temps[i]. Если такого дня нет, верни 0. Используй стек индексов, время O(n).\nПример\n[23,25,21,26] → [1,2,1,0]",
        "Warmer(temps []int) []int",
        """res:=make([]int,len(temps))
    var st []int
    for i,t:=range temps {
        for len(st)>0 && temps[st[len(st)-1]]<t {
            j:=st[len(st)-1]; st=st[:len(st)-1]; res[j]=i-j
        }
        st=append(st,i)
    }
    return res""",
        """    cases:=[]struct{t,w []int}{
        {[]int{23,25,21,26},[]int{1,2,1,0}},
        {[]int{5,5,5},[]int{0,0,0}},
        {[]int{1,2,3},[]int{1,1,0}},
        {nil,[]int{}},
    }
    for _,c:=range cases {
        if got:=Warmer(c.t); len(got)!=len(c.w) || (len(got)>0 && !reflect.DeepEqual(got,c.w)) {t.Fatalf("%v: %v",c.t,got)}
    }""", test_imports="")

node="type ListNode struct{ Val int; Next *ListNode }"
variant(46, "entry", "Удалить n-й с конца",
        "Удали n-й с конца узел односвязного списка head и верни новую голову. n от 1 до длины списка. Если удалён единственный узел, верни nil. Верни те же узлы ListNode в исходном порядке за исключением удалённого. Значения оставшихся узлов не меняй.\nПример\n[1,2,3,4], n=2 → [1,2,4]\n[7], n=1 → nil",
        "RemoveNth(head *ListNode, n int) *ListNode",
        """dummy:=&ListNode{Next:head}
    fast,slow:=dummy,dummy
    for i:=0;i<n;i++ { fast=fast.Next }
    for fast.Next!=nil { fast=fast.Next; slow=slow.Next }
    slow.Next=slow.Next.Next
    return dummy.Next""",
        """    last:=&ListNode{Val:4}
    middle:=&ListNode{Val:2,Next:&ListNode{Val:3,Next:last}}
    first:=&ListNode{Val:1,Next:middle}
    if RemoveNth(first,2)!=first || first.Next!=middle || middle.Next!=last || last.Next!=nil {
        t.Fatal("Ожидались исходные узлы 1, 2 и 4 в этом порядке")
    }
    if RemoveNth(&ListNode{Val:7},1)!=nil {t.Fatal("Единственный узел")}""",
        types=node)

variant(46, "exam", "Слияние двух списков",
        "Слей два односвязных списка a и b, каждый из которых отсортирован по возрастанию, в один отсортированный список. Используй существующие узлы и верни его голову. При равенстве выбирай узел из a. Списки не имеют общих узлов. Можно менять Next, но сохрани Val и порядок узлов внутри каждого списка.\nПример\n[1,3] и [2,4] → [1,2,3,4]",
        "MergeLists(a, b *ListNode) *ListNode",
        """dummy:=&ListNode{}
    tail:=dummy
    for a!=nil && b!=nil {
        if a.Val<=b.Val { tail.Next=a; a=a.Next } else { tail.Next=b; b=b.Next }
        tail=tail.Next
    }
    if a!=nil { tail.Next=a } else { tail.Next=b }
    return dummy.Next""",
        """    left,right:=&ListNode{Val:1},&ListNode{Val:1}
    if MergeLists(left,right)!=left || left.Next!=right || right.Next!=nil {
        t.Fatal("При равных значениях сначала нужен узел из a, затем из b")
    }
    if MergeLists(nil,nil)!=nil {t.Fatal("Два пустых списка")}""",
        types=node)

variant(47, "entry", "Первое строго большее",
        "В неубывающем срезе a найди индекс первого элемента, который строго больше x. Если такого элемента нет, верни len(a). Время O(log n), вход не меняй.\nПример\n[1,2,2,4], x=2 → 3\n[], x=1 → 0",
        "UpperBound(a []int, x int) int",
        """l,r:=0,len(a)
    for l<r {
        m:=l+(r-l)/2
        if a[m]<=x { l=m+1 } else { r=m }
    }
    return l""",
        """    for _,c:=range []struct{a []int; x,w int}{
        {[]int{1,2,2,4},2,3},{[]int{1,2,2,4},0,0},{[]int{1,2,2,4},9,4},{nil,1,0},
    } {
        if got:=UpperBound(c.a,c.x); got!=c.w {t.Fatalf("%v %d: %d",c.a,c.x,got)}
    }""")

variant(47, "exam", "k-й наименьший элемент",
        "Верни элемент на позиции k после сортировки a по неубыванию (позиции считаются с 1), не изменяя a. Повторы учитываются как отдельные позиции. Гарантируется 1 <= k <= len(a). Допустимо скопировать срез и отсортировать его.\nПример\n[7,2,9,2], k=2 → 2",
        "Kth(a []int, k int) int",
        """b:=append([]int(nil),a...)
    sort.Ints(b)
    return b[k-1]""",
        """    for _,c:=range []struct{a []int; k,w int}{
        {[]int{7,2,9,2},2,2},{[]int{5},1,5},{[]int{3,1,2},3,3},
    } {
        before:=append([]int(nil),c.a...)
        if got:=Kth(c.a,c.k); got!=c.w {t.Fatalf("%v: %d",c.a,got)}
        if !reflect.DeepEqual(c.a,before) {t.Fatal("Вход изменён")}
    }""",
        types='import "sort"')

tnode="type TNode struct{ V int; L, R *TNode }"
variant(48, "entry", "Листья дерева",
        "Верни количество листьев двоичного дерева с корнем n. Лист — узел без детей. Для nil верни 0. Дерево может быть несбалансированным.\nПример\nДерево 5 с детьми 3 и 8 → 2 листа\nОдин узел → 1",
        "Leaves(n *TNode) int",
        """if n==nil { return 0 }
    if n.L==nil && n.R==nil { return 1 }
    return Leaves(n.L)+Leaves(n.R)""",
        """    leaf:=func(v int)*TNode{return &TNode{V:v}}
    root:=&TNode{V:5,L:leaf(3),R:&TNode{V:8,L:leaf(1)}}
    if got:=Leaves(root); got!=2 {t.Fatal(got)}
    if got:=Leaves(leaf(9)); got!=1 {t.Fatal(got)}
    if got:=Leaves(nil); got!=0 {t.Fatal(got)}
    if got:=Leaves(&TNode{V:1,L:leaf(2)}); got!=1 {t.Fatal(got)}""",
        types=tnode)

variant(48, "exam", "Минимальная глубина",
        "Верни количество узлов в кратчайшем пути от корня до листа дерева n. Для nil верни 0, для листа — 1. Дерево может быть вырожденным.\nПример\nКорень с левым листом и глубоким правым поддеревом → 2",
        "MinDepth(n *TNode) int",
        """if n==nil { return 0 }
    if n.L==nil { return 1+MinDepth(n.R) }
    if n.R==nil { return 1+MinDepth(n.L) }
    return 1+min(MinDepth(n.L),MinDepth(n.R))""",
        """    leaf:=func(v int)*TNode{return &TNode{V:v}}
    if got:=MinDepth(nil); got!=0 {t.Fatal(got)}
    if got:=MinDepth(leaf(1)); got!=1 {t.Fatal(got)}
    deep:=&TNode{V:2,L:&TNode{V:3,L:leaf(4)}}
    if got:=MinDepth(&TNode{V:1,L:leaf(0),R:deep}); got!=2 {t.Fatal(got)}
    if got:=MinDepth(&TNode{V:1,R:deep}); got!=4 {t.Fatal(got)}""",
        types=tnode)

variant(49, "entry", "Достижима ли вершина",
        "В направленном графе g[v] перечисляет соседей вершины v. Верни true, если из s можно дойти до t по рёбрам, включая случай s == t. Неизвестные вершины вне диапазона должны давать false.\nПример\n0 → 1 → 2, s=0, t=2 → true\ns=2, t=0 → false",
        "Reachable(g [][]int, s, t int) bool",
        """if s<0 || t<0 || s>=len(g) || t>=len(g) { return false }
    seen:=make([]bool,len(g))
    stack:=[]int{s}; seen[s]=true
    for len(stack)>0 {
        v:=stack[len(stack)-1]; stack=stack[:len(stack)-1]
        if v==t { return true }
        for _,u:=range g[v] {
            if u>=0 && u<len(g) && !seen[u] { seen[u]=true; stack=append(stack,u) }
        }
    }
    return false""",
        """    g:=[][]int{{1},{2},{},nil}
    if !Reachable(g,0,2) || Reachable(g,2,0) || !Reachable(g,3,3) || Reachable(g,0,9) {t.Fatal("Обход")}
    if !Reachable(g,0,0) {t.Fatal("Старт равен цели")}""")

variant(49, "exam", "Самая дальняя вершина",
        "В ориентированном графе g[v] перечисляет соседей v. Верни номер достижимой из start вершины с максимальным кратчайшим расстоянием по числу рёбер. При равенстве выбери вершину с меньшим номером. Если start вне диапазона, верни -1. Граф может быть несвязным.\nПример\n0→1 и 0→2→3: из 0 дальше всего 3 за 2 шага.",
        "Farthest(g [][]int, start int) int",
        """if start<0 || start>=len(g) { return -1 }
    dist:=make([]int,len(g))
    for i:=range dist { dist[i]=-1 }
    dist[start]=0
    q:=[]int{start}
    for len(q)>0 {
        v:=q[0]; q=q[1:]
        for _,u:=range g[v] {
            if u>=0 && u<len(g) && dist[u]<0 { dist[u]=dist[v]+1; q=append(q,u) }
        }
    }
    best:=start
    for i:=range dist {
        if dist[i]>dist[best] || (dist[i]==dist[best] && i<best) { best=i }
    }
    return best""",
        """    g:=[][]int{{1,2},{},{3},{}}
    if got:=Farthest(g,0); got!=3 {t.Fatal(got)}
    if got:=Farthest(g,1); got!=1 {t.Fatal(got)}
    if got:=Farthest(g,-1); got!=-1 {t.Fatal(got)}
    if got:=Farthest([][]int{{},{}},0); got!=0 {t.Fatal("Несвязный")}""")

variant(50, "entry", "Объединение интервалов",
        "Верни объединение полуоткрытых интервалов [start,end). Порядок результата — по возрастанию начала, перекрывающиеся и соприкасающиеся интервалы объедини. Пустые интервалы (start >= end) игнорируй. Вход не меняй.\nПример\n[0,2), [2,5), [7,8) → [0,5), [7,8)",
        "MergeIntervals(a [][2]int) [][2]int",
        """clean:=make([][2]int,0,len(a))
    for _,s:=range a { if s[0]<s[1] { clean=append(clean,s) } }
    sort.Slice(clean,func(i,j int)bool{return clean[i][0]<clean[j][0]})
    out:=[][2]int{}
    for _,s:=range clean {
        if len(out)==0 || s[0]>out[len(out)-1][1] { out=append(out,s) } else if s[1]>out[len(out)-1][1] { out[len(out)-1][1]=s[1] }
    }
    return out""",
        """    got:=MergeIntervals([][2]int{{3,4},{0,2},{2,5},{7,8},{-1,-1}})
    if !reflect.DeepEqual(got,[][2]int{{0,5},{7,8}}) {t.Fatal(got)}
    got=MergeIntervals([][2]int{{5,6},{1,2}})
    if !reflect.DeepEqual(got,[][2]int{{1,2},{5,6}}) {t.Fatal(got)}
    if got:=MergeIntervals(nil); len(got)!=0 {t.Fatal(got)}
    src:=[][2]int{{2,3},{0,1}}
    _=MergeIntervals(src)
    if !reflect.DeepEqual(src,[][2]int{{2,3},{0,1}}) {t.Fatal("Вход изменён")}""",
        types='import "sort"')

variant(50, "exam", "Минимальная задержка через сеть",
        "В ориентированном графе g[v] содержит пары (сосед, вес). Веса неотрицательны, возможны параллельные рёбра. Все кратчайшие расстояния помещаются в int. Верни минимальное суммарное время из start до каждой вершины; недостижимые получают -1. Гарантируется, что start в диапазоне [0, len(g)).\nПример\n0→1(4), 0→2(1), 2→1(2) → из 0: [0, 3, 1]",
        "MinTimes(g [][][2]int, start int) []int",
        """n:=len(g)
    maxInt:=int(^uint(0)>>1)
    dist:=make([]int,n)
    used:=make([]bool,n)
    for i:=range dist { dist[i]=-1 }
    dist[start]=0
    for {
        v:=-1
        for i:=0;i<n;i++ { if !used[i] && dist[i]>=0 && (v<0 || dist[i]<dist[v]) { v=i } }
        if v<0 { break }
        used[v]=true
        for _,e:=range g[v] {
            u,w:=e[0],e[1]
            if w>maxInt-dist[v] {continue}
            candidate:=dist[v]+w
            if dist[u]<0 || candidate<dist[u] { dist[u]=candidate }
        }
    }
    return dist""",
        """    g:=[][][2]int{{{1,4},{2,1}},{{3,1}},{{1,2}},nil}
    got:=MinTimes(g,0)
    if !reflect.DeepEqual(got,[]int{0,3,1,4}) {t.Fatal(got)}
    limit:=int(^uint(0)>>1)
    check(MinTimes([][][2]int{{{1,limit},{2,2}},{{2,1}},nil},0),[]int{0,limit,2})
    got=MinTimes(g,3)
    if !reflect.DeepEqual(got,[]int{-1,-1,-1,0}) {t.Fatal(got)}
    if got:=MinTimes([][][2]int{{}},0); !reflect.DeepEqual(got,[]int{0}) {t.Fatal(got)}""")

variant(51, "entry", "Число способов разменять",
        "Даны положительные номиналы coins и сумма target >= 0. Каждый номинал можно использовать многократно. Порядок монет не важен. Одинаковые номиналы во входе означают один вид монет. Результат помещается в int. Верни число различных наборов, сумма которых равна target. Если target = 0, верни 1.\nПример\ncoins=[1,2], target=3 → 2 набора: 1+1+1 и 1+2",
        "ChangeWays(coins []int, target int) int",
        """d:=make([]int,target+1)
    d[0]=1
    seen:=make(map[int]bool)
    for _,c:=range coins {
        if seen[c] { continue }
        seen[c]=true
        for s:=c;s<=target;s++ { d[s]+=d[s-c] }
    }
    return d[target]""",
        """    for _,c:=range []struct{coins []int; t,w int}{
        {[]int{1,2},3,2},{[]int{2},3,0},{[]int{1,2,5},0,1},{[]int{5,2},6,1},{[]int{1,1,2},3,2},
    } {
        if got:=ChangeWays(c.coins,c.t); got!=c.w {t.Fatalf("%v %d: %d",c.coins,c.t,got)}
    }""")

variant(51, "exam", "Самое длинное возрастающее окно",
        "Верни длину самой длинной строго возрастающей непрерывной подпоследовательности среза a. Пустой срез даёт 0. Время O(n), вход не меняй.\nПример\n[1,2,2,3,4] → 3 (2,3,4)",
        "IncreasingRun(a []int) int",
        """if len(a)==0 { return 0 }
    best,cur:=1,1
    for i:=1;i<len(a);i++ {
        if a[i]>a[i-1] { cur++ } else { cur=1 }
        if cur>best { best=cur }
    }
    return best""",
        """    for _,c:=range []struct{a []int; w int}{
        {[]int{1,2,2,3,4},3},{nil,0},{[]int{1},1},{[]int{3,2,1},1},{[]int{1,3,5,7},4},
    } {
        if got:=IncreasingRun(c.a); got!=c.w {t.Fatalf("%v: %d",c.a,got)}
    }""")

variant(130, "entry", "Длительность пересечения",
        "Даны два полуоткрытых интервала [a,b) и [c,d). Верни длину их пересечения; если общего участка нет или интервалы пустые, верни 0. Границы могут быть отрицательными. Вход не меняй.\nПример\n[0,5) и [3,8) → 2\n[0,2) и [2,4) → 0",
        "Overlap(a, b, c, d int64) int64",
        """lo:=max(a,c)
    hi:=min(b,d)
    if hi<=lo { return 0 }
    return hi-lo""",
        """    for _,c:=range []struct{a,b,c,d,w int64}{
        {0,5,3,8,2},{0,2,2,4,0},{0,5,-3,2,2},{4,2,0,10,0},{-5,-2,-3,1,1},
    } {
        if got:=Overlap(c.a,c.b,c.c,c.d); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(130, "exam", "Самый долгий простой",
        "Пусть даны интервалы занятости [start,end). Верни длину самого длинного непрерывного промежутка без занятий внутри [from,to). Для from >= to верни 0. Интервалы обрезай по границам [from,to), пустые игнорируй. Перекрытия допустимы. Границы int64.\nПример\nfrom=0,to=10, занятие [3,6) → максимальный простой 4 (от 6 до 10)",
        "LongestIdle(from, to int64, busy [][2]int64) int64",
        """if from>=to { return 0 }
    clipped:=[][2]int64{}
    for _,s:=range busy {
        a:=max(from,s[0]); b:=min(to,s[1])
        if a<b { clipped=append(clipped,[2]int64{a,b}) }
    }
    sort.Slice(clipped,func(i,j int)bool{return clipped[i][0]<clipped[j][0]})
    cur,best:=from,int64(0)
    for _,s:=range clipped {
        if s[0]>cur { if s[0]-cur>best { best=s[0]-cur } }
        if s[1]>cur { cur=s[1] }
    }
    if to-cur>best { best=to-cur }
    return best""",
        """    for _,c:=range []struct{from,to int64; busy [][2]int64; w int64}{
        {0,10,[][2]int64{{3,6}},4},{0,10,[][2]int64{{0,10}},0},
        {0,10,nil,10},{0,10,[][2]int64{{2,4},{3,7},{8,9}},2},
        {10,10,nil,0},{-5,5,[][2]int64{{0,3},{-2,-1}},3},
    } {
        if got:=LongestIdle(c.from,c.to,c.busy); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""", types='import "sort"')

variant(131, "entry", "Точечное обновление Фенвика",
        "Массив bit длины n+1 хранит дерево Фенвика для n чисел. Ячейка 0 служебная. Увеличь значение позиции pos (нумерация с 1, 1 <= pos <= n) на delta, не выходя за пределы n. Верни изменённый срез, не меняя исходный. Если pos вне диапазона, верни копию bit.\nПример\nbit=[0,5,5,0], n=3, pos=2, delta=3 → [0,5,8,0]. Изменилась только ячейка 2, следующая затронутая ячейка 4 уже вне дерева.",
        "Add(bit []int64, n, pos int, delta int64) []int64",
        """out:=append([]int64(nil),bit...)
    if pos<1 || pos>n { return out }
    for i:=pos;i<=n;i+=i&-i {
        if i<len(out) { out[i]+=delta }
    }
    return out""",
        """    src:=[]int64{0,5,5,0}
    got:=Add(src,3,2,3)
    if !reflect.DeepEqual(src,[]int64{0,5,5,0}) {t.Fatal("Вход изменён")}
    if !reflect.DeepEqual(got,[]int64{0,5,8,0}) {t.Fatal(got)}
    got=Add([]int64{0,1,1,1},3,4,9)
    if !reflect.DeepEqual(got,[]int64{0,1,1,1}) {t.Fatal("Граница")}""")

variant(131, "exam", "Сумма после диапазонных обновлений",
        "Есть n нулей с индексами от 0 до n−1. Каждая операция [l,r,delta] прибавляет delta ко всем элементам с индексами от l до r включительно. При l > r пропусти операцию. Границы принадлежат массиву. При n=0 операций нет. Верни одно число int64 — сумму всего массива после всех изменений. Реши за O(n + len(ops)) или быстрее.\nПример\nn=5, ops=[[0,2,10],[2,4,-3]] → [10,10,7,-3,-3]. Верни 21.",
        "RangeTotal(n int, ops [][3]int64) int64",
        """var total int64
    for _,op:=range ops {
        l,r,delta:=op[0],op[1],op[2]
        if l>r { continue }
        // Каждый из r-l+1 элементов увеличивает общую сумму на delta.
        total+=(r-l+1)*delta
    }
    return total""",
        """    for _,c:=range []struct{n int; ops [][3]int64; w int64}{
        {0,nil,0},
        {5,[][3]int64{{0,2,10},{2,4,-3}},21},
        {5,[][3]int64{{0,2,10}},30},
        {4,nil,0},
        {3,[][3]int64{{2,1,5},{0,0,2}},2},
        {3,[][3]int64{{1,2,-4}}, -8},
    } {
        if got:=RangeTotal(c.n,c.ops); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(132, "entry", "Ближайший склад по шагам",
        "В неориентированном графе g[v] перечислены соседи v. Список sources может содержать повторы. Номера складов вне графа игнорируй. Верни для каждой вершины кратчайшее расстояние по числу рёбер до любого склада, или -1, если склад недостижим. Стартовые склады имеют расстояние 0.\nПример\nцепочка 0-1-2, sources=[2] → [2,1,0]",
        "DistanceTo(g [][]int, sources []int) []int",
        """d:=make([]int,len(g))
    for i:=range d { d[i]=-1 }
    q:=[]int{}
    for _,s:=range sources {
        if s>=0 && s<len(g) && d[s]<0 { d[s]=0; q=append(q,s) }
    }
    for len(q)>0 {
        v:=q[0]; q=q[1:]
        for _,u:=range g[v] {
            if u>=0 && u<len(g) && d[u]<0 { d[u]=d[v]+1; q=append(q,u) }
        }
    }
    return d""",
        """    g:=[][]int{{1},{0,2},{1},{4},{3}}
    got:=DistanceTo(g,[]int{2,2})
    if !reflect.DeepEqual(got,[]int{2,1,0,-1,-1}) {t.Fatal(got)}
    got=DistanceTo(g,[]int{3})
    if !reflect.DeepEqual(got,[]int{-1,-1,-1,0,1}) {t.Fatal(got)}
    got=DistanceTo(g,nil)
    if !reflect.DeepEqual(got,[]int{-1,-1,-1,-1,-1}) {t.Fatal(got)}
    got=DistanceTo(nil,[]int{0})
    if len(got)!=0 {t.Fatal(got)}""")

variant(132, "exam", "Маршрут до ближайшего склада",
        "В ориентированном графе g[v] перечислены разрешённые переходы из v. Верни кратчайший по числу рёбер путь от start до любого склада из sources включительно. Если start за пределами графа, верни nil. Игнорируй номера складов вне графа. Если start уже склад, верни [start]. При равных расстояниях верни первый путь, найденный обходом в ширину из start. Соседей рассматривай в порядке g[v], порядок складов в sources не влияет на ответ. Если пути нет, верни nil.\nПример\n0→1,0→2, 2→3, sources=[3] → [0,2,3]\ng[0]=[2,1], sources=[1,2] → [0,2]. Обе дороги длины 1, но вершина 2 встречается первой.",
        "Route(g [][]int, sources []int, start int) []int",
        """if start<0 || start>=len(g) { return nil }
    target:=make([]bool,len(g))
    for _,s:=range sources { if s>=0 && s<len(g) { target[s]=true } }
    if target[start] { return []int{start} }
    parent:=make([]int,len(g))
    for i:=range parent { parent[i]=-1 }
    seen:=make([]bool,len(g))
    seen[start]=true
    q:=[]int{start}
    for len(q)>0 {
        v:=q[0]; q=q[1:]
        for _,u:=range g[v] {
            if u<0 || u>=len(g) || seen[u] { continue }
            seen[u]=true; parent[u]=v
            if target[u] {
                path:=[]int{u}
                for x:=u; x!=start; { x=parent[x]; path=append(path,x) }
                for i,j:=0,len(path)-1;i<j;i,j=i+1,j-1 { path[i],path[j]=path[j],path[i] }
                return path
            }
            q=append(q,u)
        }
    }
    return nil""",
        """    g:=[][]int{{1,2},{},{3},{4},{}}
    check(Route(g,[]int{0},len(g)),[]int(nil))
    check(Route(g,[]int{-1,2,len(g)},0),[]int{0,2})
    check(Route([][]int{{2,1},nil,nil},[]int{1,2},0),[]int{0,2})
    got:=Route(g,[]int{3},0)
    if !reflect.DeepEqual(got,[]int{0,2,3}) {t.Fatal(got)}
    if got:=Route(g,[]int{2},2); !reflect.DeepEqual(got,[]int{2}) {t.Fatal(got)}
    if got:=Route(g,[]int{0},0); !reflect.DeepEqual(got,[]int{0}) {t.Fatal(got)}
    if got:=Route(g,[]int{4},1); got!=nil {t.Fatal(got)}
    if got:=Route(g,nil,0); got!=nil {t.Fatal(got)}""")

variant(133, "entry", "Совместимые брони",
        "Брони заданы парами [start,end), конец исключён. Две брони совместимы, если одна заканчивается не позже начала другой. Начало и конец могут быть отрицательными. Пропускай записи с start >= end. Найди максимальное число совместимых броней. Вход не меняй.\nПример\n[1,3), [3,5), [2,4) → 2",
        "MaxBookings(a [][2]int) int",
        """b:=append([][2]int(nil),a...)
    sort.Slice(b,func(i,j int)bool{
        if b[i][1]!=b[j][1] { return b[i][1]<b[j][1] }
        return b[i][0]<b[j][0]
    })
    n,last:=0,0
    for _,s:=range b {
        if s[0]>=s[1] { continue }
        if n==0 || s[0]>=last { n++; last=s[1] }
    }
    return n""",
        """    for _,c:=range []struct{a [][2]int; w int}{
        {[][2]int{{1,3},{3,5},{2,4}},2},
        {[][2]int{{1,10},{2,3},{4,5}},2},
        {nil,0},
        {[][2]int{{5,5},{1,2}},1},
        {[][2]int{{-9,-9},{-5,-2},{-2,1}},2},
    } {
        before:=append([][2]int(nil),c.a...)
        if got:=MaxBookings(c.a); got!=c.w {t.Fatalf("%v: %d",c.a,got)}
        if !reflect.DeepEqual(c.a,before) {t.Fatal("Вход изменён")}
    }""", types='import "sort"')

variant(133, "exam", "Максимальная выручка мастерской",
        "Есть n слотов времени с номерами от 0 до n−1. Бронь [start,end) с оплатой amount занимает все слоты start..end-1. Выбери брони так, чтобы слоты не пересекались, и максимизируй сумму. Брони заданы [[start,end,amount],...] с неотрицательными amount. Пропусти записи, для которых не выполнено 0 <= start < end <= n. Верни максимальную сумму.\nПример\nn=4, [0,2,5], [1,3,7], [2,4,3] → 8. Первая и третья брони совместимы и приносят 5+3, вторая одна приносит 7.",
        "BestRevenue(n int, bookings [][3]int) int",
        """dp:=make([]int,n+1)
    byEnd:=make([][][3]int,n+1)
    for _,b:=range bookings {
        s,e,v:=b[0],b[1],b[2]
        if s>=0 && e<=n && s<e && v>0 { byEnd[e]=append(byEnd[e],b) }
    }
    for t:=1;t<=n;t++ {
        dp[t]=dp[t-1]
        for _,b:=range byEnd[t] {
            if dp[b[0]]+b[2]>dp[t] { dp[t]=dp[b[0]]+b[2] }
        }
    }
    return dp[n]""",
        """    if got:=BestRevenue(4,[][3]int{{0,2,5},{1,3,7},{2,4,3}}); got!=8 {t.Fatal(got)}
    if got:=BestRevenue(3,[][3]int{{0,3,2},{0,1,5},{1,2,5},{2,3,5}}); got!=15 {t.Fatal(got)}
    if got:=BestRevenue(5,nil); got!=0 {t.Fatal(got)}
    if got:=BestRevenue(2,[][3]int{{1,1,10},{0,3,10}}); got!=0 {t.Fatal(got)}""")


# Independent entry and exit tasks for the systems track (121-129).
variant(121, "entry", "Длина в младшем порядке",
        "Первые два байта data задают число uint16 в порядке от младшего байта к старшему: data[0] — младшие восемь битов, data[1] — старшие. Если байтов меньше двух, верни 0 и false. Вход не меняй.\nПример\n[0x34, 0x12] → 0x1234, true\n[0x01] → 0, false",
        "Little(data []byte) (uint16, bool)",
        """if len(data)<2 { return 0,false }
    return uint16(data[0])|uint16(data[1])<<8,true""",
        """    x,ok:=Little([]byte{0x34,0x12})
    if !ok || x!=0x1234 {t.Fatal(x,ok)}
    if _,ok:=Little([]byte{1}); ok {t.Fatal("Нужно два байта")}
    src:=[]byte{1,2,3}
    x,_=Little(src); _=x
    if !reflect.DeepEqual(src,[]byte{1,2,3}) {t.Fatal("Вход изменён")}""")

variant(121, "exam", "Пересечение диапазонов памяти",
        "Два диапазона байтов заданы началом и длиной: [a, a+aLen) и [b, b+bLen). Верни true, если у них есть хотя бы один общий байт. Нулевая длина не пересекается ни с чем. Адреса и длины неотрицательны, сумма не переполняет uint64.\nПример\n[0,4) и [2,6) → true\n[0,2) и [2,4) → false",
        "Overlap(a, aLen, b, bLen uint64) bool",
        """if aLen==0 || bLen==0 { return false }
    return a<b+bLen && b<a+aLen""",
        """    for _,c:=range []struct{a,al,b,bl uint64; w bool}{
        {0,4,2,6,true},{0,2,2,4,false},{5,0,0,10,false},
        {10,5,0,10,false},{10,5,0,11,true},
    } {
        if got:=Overlap(c.a,c.al,c.b,c.bl); got!=c.w {t.Fatalf("%+v: %v",c,got)}
    }""")

variant(122, "entry", "Прочитать не больше лимита",
        "Прочитай из r не больше limit байтов и верни прочитанное. Если limit отрицателен, считай его равным 0. Не считывай байты за границей лимита. Обычный конец потока io.EOF считается успехом. Остальные ошибки верни без изменений вместе с уже прочитанными байтами. Используй io.LimitReader.\nПример\nr=\"abcdef\", limit=3 → \"abc\"",
        "ReadLimit(r io.Reader, limit int) ([]byte, error)",
        """if limit<0 { limit=0 }
    return io.ReadAll(io.LimitReader(r,int64(limit)))""",
        """    reader:=strings.NewReader("abcdef")
    got,err:=ReadLimit(reader,3)
    if reader.Len()!=3 {t.Fatalf("после лимита в потоке должно остаться 3 байта, осталось %d",reader.Len())}
    boom:=errors.New("source failed")
    src:=io.MultiReader(iotest.OneByteReader(strings.NewReader("ab")),iotest.ErrReader(boom))
    part,e:=ReadLimit(src,5)
    if string(part)!="ab" || e!=boom {t.Fatalf("ожидались ab и исходная ошибка, получено %q %v",part,e)}
    src=io.MultiReader(strings.NewReader("ab"),iotest.ErrReader(boom))
    part,e=ReadLimit(src,2)
    if string(part)!="ab" || e!=nil {t.Fatalf("не читай за пределом лимита: %q %v",part,e)}
    if err!=nil || string(got)!="abc" {t.Fatalf("%q %v",got,err)}
    got,err=ReadLimit(strings.NewReader("abc"),-2)
    if err!=nil || len(got)!=0 {t.Fatalf("Отрицательный лимит: %q %v",got,err)}""",
        types='import "io"', test_imports='\n    "strings"\n    "io"\n    "errors"\n    "testing/iotest"')

variant(122, "exam", "Дополнить буфер из потока",
        "Прочитай все данные из r и допиши их в конец dst. Верни новый срез и количество добавленных байтов. При ошибке верни буфер вместе с уже добавленной частью, число добавленных байтов и исходную ошибку. Обычный конец потока io.EOF считается успехом. Исходный префикс dst сохрани.\nПример\ndst=[\"[\"], r=\"ab\" → \"[ab\", 2",
        "Concat(dst []byte, r io.Reader) ([]byte, int, error)",
        """b,err:=io.ReadAll(r)
    dst=append(dst,b...)
    return dst,len(b),err""",
        """    out,n,err:=Concat([]byte("["),strings.NewReader("ab"))
    if err!=nil || string(out)!="[ab" || n!=2 {t.Fatalf("%q %d %v",out,n,err)}
    boom:=errors.New("source failed")
    src:=io.MultiReader(iotest.OneByteReader(strings.NewReader("ёж")),iotest.ErrReader(boom))
    out,n,err=Concat([]byte("log:"),src)
    if err!=boom || string(out)!="log:ёж" || n!=len("ёж") {t.Fatalf("проверь частичное чтение и количество байтов: %q %d %v",out,n,err)}
    out,n,err=Concat(nil,strings.NewReader(""))
    if err!=nil || len(out)!=0 || n!=0 {t.Fatalf("%q %d %v",out,n,err)}""",
        types='import "io"', test_imports='\n    "strings"\n    "io"\n    "errors"\n    "testing/iotest"')

variant(123, "entry", "Независимые накопители",
        "Функция NewAdder(start int) возвращает функцию add(delta int) int. Каждый вызов прибавляет delta к собственному состоянию этого экземпляра и возвращает новое значение. Два экземпляра не должны влиять друг на друга.\nПример\na:=NewAdder(10); a(5) → 15; a(-2) → 13",
        "NewAdder(start int) func(int) int",
        """cur:=start
    return func(delta int) int { cur+=delta; return cur }""",
        """    a,b:=NewAdder(10),NewAdder(0)
    if a(5)!=15 || a(-2)!=13 || b(1)!=1 || a(0)!=13 {t.Fatal("Состояние экземпляров")}""")

variant(123, "exam", "Дописать флаг в буфер",
        "Допиши в конец dst один байт: 1 для ok=true и 0 для ok=false. Верни обновлённый срез. Сохрани все байты исходного префикса. При наличии свободной ёмкости можно использовать тот же массив.\nПример\ndst=[\"a\"], ok=true → [\"a\",1]",
        "AppendFlag(dst []byte, ok bool) []byte",
        """if ok { return append(dst,1) }
    return append(dst,0)""",
        """    base:=[]byte("a")
    got:=AppendFlag(base,true)
    if len(got)!=2 || string(got[:1])!="a" || got[1]!=1 {t.Fatalf("%v",got)}
    if len(base)!=1 {t.Fatal("Длина dst изменилась")}
    got=AppendFlag(got,false)
    if len(got)!=3 || got[2]!=0 {t.Fatalf("%v",got)}""")

variant(124, "entry", "Копия окна среза",
        "Верни независимую копию первых n байтов buf. Если n вне диапазона 0..len(buf), верни nil. Изменение результата не должно менять buf. Для n=0 верни пустой ненулевой срез []byte{}, даже если buf равен nil.\nПример\nbuf=[1,2,3], n=2 → [1,2], изменение результата не меняет buf",
        "CopyPrefix(buf []byte, n int) []byte",
        """if n<0 || n>len(buf) { return nil }
    out:=make([]byte,n)
    copy(out,buf[:n])
    return out""",
        """    src:=[]byte{1,2,3}
    got:=CopyPrefix(src,2)
    if !reflect.DeepEqual(got,[]byte{1,2}) {t.Fatal(got)}
    got[0]=9
    if !reflect.DeepEqual(src,[]byte{1,2,3}) {t.Fatal("Копия разделяет массив")}
    if got:=CopyPrefix(src,0); got==nil || len(got)!=0 {t.Fatal("Пустой результат")}
    if got:=CopyPrefix(src,4); got!=nil {t.Fatal("Граница")}""")

variant(124, "exam", "Независимая копия счётчиков",
        "Верни независимую копию map[string]int src. Для nil-карты верни nil. Изменение результата не должно менять исходную карту.\nПример\nsrc={\"a\":1}; копия содержит a=1",
        "CloneCounts(src map[string]int) map[string]int",
        """if src==nil { return nil }
    out:=make(map[string]int,len(src))
    for k,v:=range src { out[k]=v }
    return out""",
        """    src:=map[string]int{"a":1,"b":2}
    got:=CloneCounts(src)
    if !reflect.DeepEqual(got,src) {t.Fatal(got)}
    got["a"]=9
    if src["a"]!=1 {t.Fatal("Карта разделяет состояние")}
    if CloneCounts(nil)!=nil {t.Fatal("nil-карта")}
    if got:=CloneCounts(map[string]int{}); got==nil || len(got)!=0 {t.Fatal("Пустая карта")}""")

variant(125, "entry", "Дождаться всех задач",
        "Запусти все функции tasks конкурентно, каждую ровно один раз, и дождись завершения всех. Пропусти nil среди задач. Пустой список завершает работу сразу. Функции могут ждать, пока остальные начнут выполнение. Используй sync.WaitGroup.\nПример\nтри функции увеличивают счётчик → после возврата счётчик равен 3",
        "RunAll(tasks []func())",
        """var wg sync.WaitGroup
    for _,f:=range tasks {
        if f==nil { continue }
        wg.Add(1)
        go func(fn func()){ defer wg.Done(); fn() }(f)
    }
    wg.Wait()""",
        """    RunAll(nil)
    var calls [3]atomic.Int32
    var finished atomic.Int32
    entered:=make(chan int,3)
    release:=make(chan struct{})
    done:=make(chan struct{})
    task:=func(i int) func(){
        return func(){
            if calls[i].Add(1)==1 {entered<-i}
            <-release
            finished.Add(1)
        }
    }
    go func(){RunAll([]func(){task(0),nil,task(1),task(2)});close(done)}()
    timeout:=time.NewTimer(3*time.Second)
    defer timeout.Stop()
    for i:=0;i<3;i++ {
        select {
        case <-entered:
        case <-done:
            close(release)
            t.Fatal("RunAll вернулась, пока функции ещё не завершились")
        case <-timeout.C:
            close(release)
            t.Fatal("Не все функции смогли стартовать одновременно. Проверь место вызова Wait")
        }
    }
    close(release)
    select {
    case <-done:
        if finished.Load()!=3 {t.Fatalf("при возврате завершено %d задач из трёх",finished.Load())}
    case <-timeout.C: t.Fatal("После завершения функций RunAll не вернулась")
    }
    for i:=range calls {if calls[i].Load()!=1 {t.Fatalf("задача %d вызвана %d раз",i,calls[i].Load())}}""",
        types='import "sync"', test_imports='\n    "sync/atomic"\n    "time"')

variant(125, "exam", "Попытаться выполнить в слоте",
        "Канал slots хранит занятые места. Если место свободно, отправь в него struct{}{}, вызови fn, освободи место и верни её результат и true. Если все места заняты или slots равен nil, верни 0 и false, не вызывая fn. Не блокируйся.\nПример\nсвободный слот → fn вызвана один раз, true\nзанятый слот → false, fn не вызвана",
        "TryCall(slots chan struct{}, fn func() int) (int, bool)",
        """if slots==nil { return 0,false }
    select {
    case slots<-struct{}{}:
        v:=fn()
        <-slots
        return v,true
    default:
        return 0,false
    }""",
        """    slots:=make(chan struct{},1)
    calls:=0
    v,ok:=TryCall(slots,func()int{calls++;return 7})
    if !ok || v!=7 || calls!=1 || len(slots)!=0 {t.Fatal(v,ok,calls,len(slots))}
    slots<-struct{}{}
    v,ok=TryCall(slots,func()int{calls++;return 9})
    if ok || v!=0 || calls!=1 {t.Fatal("Занятый слот вызвал fn")}
    if v,ok:=TryCall(nil,func()int{calls++;return 1}); ok || v!=0 || calls!=1 {t.Fatal("nil канал")}
    if len(slots)!=1 {t.Fatal("Нельзя освобождать чужое место")}
    group:=make(chan struct{},2)
    group<-struct{}{}
    v,ok=TryCall(group,func() int {
        calls++
        if len(group)!=2 {t.Error("На время fn нужно занять последнее место")}
        return -31
    })
    if !ok || v != -31 || calls!=2 || len(group)!=1 {t.Fatal("После fn освободи только своё место")}""")

variant(126, "entry", "Сигнал после передачи значения",
        "Реализуй Handoff. Получатель читает из открытого небуферизованного канала dst. "
        "Верни канал завершения сразу, даже если получатель ещё не начал чтение. В отдельной горутине "
        "отправь n в dst ровно один раз и только после завершения отправки закрой канал завершения. "
        "Не отправляй в него значений. Канал dst принадлежит вызывающему коду, оставь его открытым. "
        "Гарантируется, что получатель прочитает значение.\nПример\n"
        "done := Handoff(dst, 42) возвращает управление. Чтение из dst даёт 42. Затем чтение из done даёт ok=false.",
        "Handoff(dst chan<- int, n int) <-chan struct{}",
        """done:=make(chan struct{})
go func(){
    dst<-n
    close(done)
}()
return done""",
        """    dst:=make(chan int)
    for _,n:=range []int{42,0,-7} {
        timer:=time.NewTimer(2*time.Second)
        result:=make(chan (<-chan struct{}),1)
        go func(value int){result<-Handoff(dst,value)}(n)
        var done <-chan struct{}
        select {
        case done=<-result:
            if done==nil {t.Fatal("Нужен ненулевой канал завершения")}
        case <-timer.C: t.Fatal("Handoff ждёт получателя до возврата канала")
        }
        select {
        case <-done: t.Fatal("Сигнал пришёл раньше получения значения")
        default:
        }
        select {
        case v,ok:=<-dst:
            if !ok || v!=n {t.Fatalf("ожидалось %d, получено %d, канал открыт: %t",n,v,ok)}
        case <-timer.C: t.Fatal("Нет значения в dst")
        }
        select {
        case _,ok:=<-done:
            if ok {t.Fatal("Закрой done без отправки значения")}
        case <-timer.C: t.Fatal("После передачи значения done остался открытым")
        }
        timer.Stop()
        select {
        case _,ok:=<-dst:
            if !ok {t.Fatal("Не закрывай чужой канал dst")}
            t.Fatal("Повторная отправка в dst")
        default:
        }
    }""", test_imports='\n    "time"')

variant(126, "exam", "Слияние двух каналов",
        "Получи все значения из каналов a и b в одном результирующем канале out. Каждый вход читается до закрытия. Закрой out после завершения обоих чтений. Порядок значений между каналами не определён, но потери и дубли запрещены. Функция возвращает out сразу и не блокируется на чтении. Передавай доступные значения, даже когда второй вход открыт и молчит. Оба входа ненулевые.\nПример\nв a=[1,2], b=[3] → 3 значения, out закрыт",
        "Merge(a, b <-chan int) <-chan int",
        """out:=make(chan int)
    var wg sync.WaitGroup
    wg.Add(2)
    copyFrom:=func(ch <-chan int){
        defer wg.Done()
        for v:=range ch { out<-v }
    }
    go copyFrom(a); go copyFrom(b)
    go func(){ wg.Wait(); close(out) }()
    return out""",
        """    a,b:=make(chan int,2),make(chan int,1)
    a<-1; a<-2; close(a); b<-3; close(b)
    got:=map[int]int{}
    for v:=range Merge(a,b) { got[v]++ }
    if !reflect.DeepEqual(got,map[int]int{1:1,2:1,3:1}) {t.Fatal(got)}
    for _,first:=range []int{0,1} {
        inputs:=[2]chan int{make(chan int,2),make(chan int,2)}
        returned:=make(chan (<-chan int),1)
        go func(){returned<-Merge(inputs[0],inputs[1])}()
        var out <-chan int
        select {
        case out=<-returned:
        case <-time.After(2*time.Second): t.Fatal("Merge должна вернуть канал до появления данных")
        }
        inputs[first]<-0
        select {
        case v,ok:=<-out:
            if !ok || v!=0 {t.Fatal("Нулевое значение потеряно или выход закрыт слишком рано")}
        case <-time.After(2*time.Second): t.Fatalf("Данные входа %d ждут второй канал",first)
        }
        close(inputs[first])
        inputs[1-first]<-7
        inputs[1-first]<-7
        close(inputs[1-first])
        for i:=0;i<3;i++ {
            select {
            case v,ok:=<-out:
                if ok!=(i<2) || (ok && v!=7) {t.Fatalf("Ожидались две семёрки и закрытие, шаг %d: %d, %t",i,v,ok)}
            case <-time.After(2*time.Second): t.Fatal("Проверь завершение обоих чтений и закрытие out")
            }
        }
    }""",
        types='import "sync"', test_imports='\n    "time"')

variant(127, "entry", "Сколько объектов достижимо",
        "Верни количество объектов, достижимых из roots по направленным рёбрам edges: из объекта i ведут рёбра edges[i]. Учитывай только вершины в диапазоне 0..len(edges)-1 и без повторного счёта. Игнорируй некорректные корни и рёбра за пределы массива. В графе возможны циклы.\nПример\nedges=[[1],[]], roots=[0] → 2",
        "ReachableCount(edges [][]int, roots []int) int",
        """seen:=make([]bool,len(edges))
    todo:=[]int{}
    for _,r:=range roots { if r>=0 && r<len(edges) && !seen[r] { seen[r]=true; todo=append(todo,r) } }
    for len(todo)>0 {
        v:=todo[len(todo)-1]; todo=todo[:len(todo)-1]
        for _,u:=range edges[v] {
            if u>=0 && u<len(edges) && !seen[u] { seen[u]=true; todo=append(todo,u) }
        }
    }
    n:=0
    for _,x:=range seen { if x { n++ } }
    return n""",
        """    edges:=[][]int{{1,2},{3},{3},{}}
    if got:=ReachableCount(edges,[]int{0}); got!=4 {t.Fatal(got)}
    if got:=ReachableCount(edges,[]int{2}); got!=2 {t.Fatal(got)}
    if got:=ReachableCount(edges,nil); got!=0 {t.Fatal(got)}
    cyclic:=[][]int{{1,1,-1},{0,1,7},{3},{2}}
    if got:=ReachableCount(cyclic,[]int{1,1}); got!=2 {t.Fatalf("цикл, дубли и отдельная компонента: нужно 2, получено %d",got)}
    if got:=ReachableCount(edges,[]int{-1,9,0}); got!=4 {t.Fatal(got)}""")

variant(127, "exam", "Очистить хвост очереди",
        "В срезе q удали все нулевые элементы, сохранив порядок остальных. Уплотни элементы на месте и верни укороченный срез того же массива. Обнули старый хвост до прежней длины q. Не трогай область за пределами исходной длины. Здесь int моделирует идентификатор. В очереди с указателями очистка хвоста позволяет убрать лишние ссылки на объекты.\nПример\n[1,0,2,0,3] → [1,2,3], хвост обнулён",
        "Compact(q []int) []int",
        """n:=0
    for _,x:=range q { if x!=0 { q[n]=x; n++ } }
    clear(q[n:])
    return q[:n]""",
        """    q:=[]int{1,0,2,0,3}
    got:=Compact(q)
    if !reflect.DeepEqual(got,[]int{1,2,3}) {t.Fatal(got)}
    if !reflect.DeepEqual(q,[]int{1,2,3,0,0}) {t.Fatal(q)}""")

variant(128, "entry", "Дописать десятичное число",
        "Допиши в dst текст size= и десятичную запись n без пробелов. Верни обновлённый срез. Сохрани прежний префикс dst. Используй strconv.AppendInt.\nПример\ndst=[]byte(\"x \"), n=42 → \"x size=42\"",
        "AppendSize(dst []byte, n int64) []byte",
        """dst=append(dst,"size="...)
    return strconv.AppendInt(dst,n,10)""",
        """    got:=AppendSize([]byte("x "),42)
    if string(got)!="x size=42" {t.Fatalf("%q",got)}
    got=AppendSize(nil,-7)
    if string(got)!="size=-7" {t.Fatalf("%q",got)}""",
        types='import "strconv"')

variant(128, "exam", "Метка пары ключ-значение",
        "Допиши в dst пару key=value, где value — десятичная запись n. Ключ не может быть пустым или содержать знак '='; при неверном ключе верни dst без изменений. Если ключ верный, разделитель '=' и значение добавляй без пробелов. Используй strconv.AppendInt.\nПример\ndst=nil, key=\"requests\", n=5 → \"requests=5\"",
        "AppendPair(dst []byte, key string, n int64) []byte",
        """if key=="" { return dst }
    for i:=0;i<len(key);i++ { if key[i]=='=' { return dst } }
    dst=append(dst,key...)
    dst=append(dst,'=')
    return strconv.AppendInt(dst,n,10)""",
        """    got:=AppendPair(nil,"requests",5)
    if string(got)!="requests=5" {t.Fatalf("%q",got)}
    got=AppendPair([]byte("a "),"x",-1)
    if string(got)!="a x=-1" {t.Fatalf("%q",got)}
    if got:=AppendPair(nil,"",1); len(got)!=0 {t.Fatal("Пустой ключ")}
    if got:=AppendPair(nil,"a=b",1); len(got)!=0 {t.Fatal("Неверный ключ")}""",
        types='import "strconv"')

errType='type MyErr struct{ Code int }\nfunc (e *MyErr) Error() string { return "my error" }'
variant(129, "entry", "Из указателя в error без ловушки",
        "Верни настоящий nil-интерфейс, если p равен nil. Иначе верни значение p как error. Нельзя возвращать typed nil, потому что сравнение результата с nil будет ложным.\nПример\nToError(nil) == nil → true\nToError(&MyErr{Code:7}) != nil → true",
        "ToError(p *MyErr) error",
        """if p==nil { return nil }
    return p""",
        """    var err error=ToError(nil)
    if err!=nil {t.Fatal("Typed nil")}
    original:=&MyErr{Code:7}
    err=ToError(original)
    if err!=original {t.Fatal("Верни тот же указатель без копирования и обёртки")}
    if err==nil {t.Fatal("Нужна ошибка")}
    var me *MyErr
    if errors.As(err,&me)!=true || me.Code!=7 {t.Fatal("Причина")}""",
        types=errType, test_imports='\n    "errors"')

variant(129, "exam", "Код в цепочке ошибок",
        "Найди в err или в её причинах первое значение *MyErr и верни его Code и true. Если ошибка nil или подходящего типа нет, верни 0 и false. Указатель nil внутри ошибки не считается совпадением. Используй errors.As.\nПример\nfmt.Errorf(\"wrap: %w\", &MyErr{Code:5}) → 5, true",
        "CodeOf(err error) (int, bool)",
        """var p *MyErr
    if err==nil || !errors.As(err,&p) || p==nil { return 0,false }
    return p.Code,true""",
        """    if code,ok:=CodeOf(fmt.Errorf("wrap: %w",&MyErr{Code:5})); !ok || code!=5 {t.Fatal(code,ok)}
    var empty *MyErr
    for _,err:=range []error{nil,empty,fmt.Errorf("outer: %w",empty)} {
        if n,ok:=CodeOf(err); ok || n!=0 {t.Fatal("Пустая причина должна дать 0 и false")}
    }
    if n,ok:=CodeOf(&MyErr{}); !ok || n!=0 {t.Fatal("Код 0 у существующей ошибки допустим")}
    if n,ok:=CodeOf(fmt.Errorf("outer: %w",fmt.Errorf("inner: %w",&MyErr{Code:-9}))); !ok || n != -9 {t.Fatal("Проверь вложенные причины")}
    if _,ok:=CodeOf(errors.New("other")); ok {t.Fatal("Другой тип")}""",
        types='import "errors"\n\n'+errType, test_imports='\n    "errors"\n    "fmt"')


# Independent entry and exit tasks for reliability lessons 85-87.
variant(85, "entry", "Остаток бюджета попытки",
        "Верни, сколько миллисекунд остаётся на следующую попытку. total — общий бюджет, spent — уже потраченное время, reserve — резерв на отправку ответа. Все значения целые миллисекунды от 0 до 60000. Результат не может быть отрицательным.\nПример\nBudgetLeft(500, 300, 50) → 150\nBudgetLeft(500, 480, 50) → 0",
        "BudgetLeft(total, spent, reserve int) int",
        """if total<0 { return 0 }
    left:=total-spent-reserve
    if left<0 { return 0 }
    return left""",
        """    for _,c:=range []struct{t,s,r,w int}{
        {500,300,50,150},{500,480,50,0},{100,0,0,100},{0,0,0,0},{60000,59999,1,0},
    } {
        if got:=BudgetLeft(c.t,c.s,c.r); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(85, "exam", "Временный отказ или постоянный",
        "Верни true только для временных HTTP-статусов 429, 502, 503 и 504. Для остальных кодов и значений вне 100..599 верни false. Такова политика этого клиента. Функция только классифицирует статус. Для реального повтора ещё нужны безопасная операция и запас времени.\nПример\nRetryStatus(503) → true\nRetryStatus(400) → false",
        "RetryStatus(code int) bool",
        """switch code {
    case 429, 502, 503, 504:
        return true
    default:
        return false
    }""",
        """    allowed:=map[int]bool{429:true,502:true,503:true,504:true}
    for code:=-1;code<=610;code++ {
        w:=allowed[code]
        if got:=RetryStatus(code); got!=w {t.Fatalf("%d: %v",code,got)}
    }""")

variant(86, "entry", "Положить в очередь без ожидания",
        "Попробуй немедленно отправить value в открытый канал q. Если отправка прошла, верни true. Если буфер заполнен или q равен nil, верни false, не блокируясь. Закрытый канал в задаче не передаётся.\nПример\nСвободная очередь → true и значение в канале\nЗаполненная очередь → false",
        "TrySend(q chan int, value int) bool",
        """if q==nil { return false }
    select {
    case q<-value:
        return true
    default:
        return false
    }""",
        """    q:=make(chan int,1)
    if !TrySend(q,7) || len(q)!=1 {t.Fatal("Свободный буфер")}
    if TrySend(q,8) {t.Fatal("Заполненный буфер")}
    if got:=<-q; got!=7 {t.Fatal(got)}
    if TrySend(nil,1) {t.Fatal("nil канал")}
    q=make(chan int,3)
    q<-4
    if !TrySend(q,-5) || len(q)!=2 || <-q!=4 || <-q != -5 {t.Fatal("Не затри предыдущее значение очереди")}
    if TrySend(make(chan int),8) {t.Fatal("Нет получателя на небуферизованном канале")}""")

variant(86, "exam", "Свободные места в ограничителе",
        "Канал slots хранит занятые места. Верни количество свободных мест и true, если принять новую работу можно. Для nil-канала верни 0 и false. В задаче используются только открытые буферизованные каналы и nil. Верни снимок текущего состояния без отправки и чтения. Снимок не резервирует место для следующего вызова.\nПример\nmake(chan struct{}, 4) с двумя занятыми местами → 2, true\nЗаполненный канал → 0, false",
        "FreeSlots(slots chan struct{}) (int, bool)",
        """if slots==nil { return 0,false }
    free:=cap(slots)-len(slots)
    if free<0 { free=0 }
    return free,free>0""",
        """    slots:=make(chan struct{},4)
    slots<-struct{}{}; slots<-struct{}{}
    n,ok:=FreeSlots(slots)
    if n!=2 || !ok {t.Fatal(n,ok)}
    slots<-struct{}{}; slots<-struct{}{}
    n,ok=FreeSlots(slots)
    if n!=0 || ok {t.Fatal(n,ok)}
    if n,ok:=FreeSlots(nil); n!=0 || ok {t.Fatal("nil")}""")

variant(87, "entry", "Штатная остановка сервера",
        "Обработай ошибку запуска HTTP-сервера. Для nil верни nil. Для ошибки, равной http.ErrServerClosed или обёрнутой вокруг неё через %w, тоже верни nil. Любую другую ошибку верни без изменений. Используй errors.Is.\nПример\nWaitServer(nil) → nil\nWaitServer(fmt.Errorf(\"stop: %w\", http.ErrServerClosed)) → nil\nWaitServer(errors.New(\"bind failed\")) → та же ошибка",
        "WaitServer(err error) error",
        """if err==nil || errors.Is(err,http.ErrServerClosed) { return nil }
    return err""",
        """    if WaitServer(nil)!=nil {t.Fatal("nil")}
    if WaitServer(fmt.Errorf("stop: %w",http.ErrServerClosed))!=nil {t.Fatal("Обёрнутый ErrServerClosed")}
    if WaitServer(http.ErrServerClosed)!=nil {t.Fatal("Штатная остановка")}
    similar:=errors.New(http.ErrServerClosed.Error())
    if WaitServer(similar)!=similar {t.Fatal("Одинаковый текст не делает ошибки эквивалентными")}
    boom:=errors.New("bind failed")
    if WaitServer(boom)!=boom {t.Fatal("Другая ошибка")}""",
        types='import (\n    "errors"\n    "net/http"\n)',
        test_imports='\n    "errors"\n    "fmt"\n    "net/http"')

variant(87, "exam", "Готовность обработчика",
        "Верни http.Handler для проверки готовности. На GET /health он отвечает 200 и текстом ready, если ready() возвращает true, и 503 и текстом not-ready в противном случае. Сначала проверь путь без параметров запроса. Для любого другого пути верни 404. Если путь совпал, но метод отличается от GET, верни 405. Вызывай ready() ровно один раз для каждого GET /health и только для таких запросов.\nПример\nready=true → GET /health: 200 ready\nready=false → GET /health: 503 not-ready",
        "ReadyHandler(ready func() bool) http.Handler",
        """return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        if r.URL.Path != "/health" { http.NotFound(w,r); return }
        if r.Method != http.MethodGet { w.WriteHeader(http.StatusMethodNotAllowed); return }
        if ready() { w.WriteHeader(200); w.Write([]byte("ready")); return }
        w.WriteHeader(503); w.Write([]byte("not-ready"))
    })""",
        """    state,calls:=true,0
    h:=ReadyHandler(func()bool{calls++;return state})
    if calls!=0 {t.Fatal("Не вызывай ready при создании обработчика")}
    for _,tc:=range []struct{method,path string; ready bool; code int; body string}{
        {"GET","/health?x=1",true,200,"ready"},
        {"GET","/health",false,503,"not-ready"},
        {"POST","/health",true,405,""},
        {"GET","/health/",false,404,""},
        {"POST","/other",true,404,""},
        {"HEAD","/health",true,405,""},
        {"GET","/health",true,200,"ready"},
    } {
        state=tc.ready
        before:=calls
        rr:=httptest.NewRecorder()
        h.ServeHTTP(rr,httptest.NewRequest(tc.method,tc.path,nil))
        wantCalls:=0
        if tc.body!="" {wantCalls=1}
        if rr.Code!=tc.code || (wantCalls==1 && rr.Body.String()!=tc.body) || calls-before!=wantCalls {
            t.Fatalf("%s %s: HTTP %d, тело %q, вызовов ready %d. Нужно HTTP %d, вызовов %d",tc.method,tc.path,rr.Code,rr.Body.String(),calls-before,tc.code,wantCalls)
        }
    }""",
        types='import "net/http"',
        test_imports='\n    "net/http/httptest"')


# Independent entry and exit tasks for network/API lessons 93, 56, 75.
variant(93, "entry", "Длина кадра из заголовка",
        "Первые два байта кадра задают длину тела в порядке от старшего к младшему. Допустима длина от 1 до 1024 включительно. Если байтов меньше двух или длина вне диапазона, верни 0 и false. Вход не меняй.\nПример\n[0x00, 0x02, ...] → 2, true\n[0x04, 0x01] → 0, false",
        "FrameSize(data []byte) (int, bool)",
        """if len(data)<2 { return 0,false }
    n:=int(data[0])*256+int(data[1])
    if n<1 || n>1024 { return 0,false }
    return n,true""",
        """    if n,ok:=FrameSize([]byte{0,2,65}); !ok || n!=2 {t.Fatal(n,ok)}
    if _,ok:=FrameSize([]byte{4,1}); ok {t.Fatal("Размер вне диапазона")}
    for _,short:=range [][]byte{nil,{}, {0}} {
        if n,ok:=FrameSize(short); ok || n!=0 {t.Fatal("Короткий заголовок",n,ok)}
    }
    src:=[]byte{0,2,65}
    _,_ = FrameSize(src)
    if !reflect.DeepEqual(src,[]byte{0,2,65}) {t.Fatal("Вход изменён")}""")

variant(93, "exam", "Отделить тело и остаток потока",
        "Буфер data начинается с кадра: два байта длины от старшего к младшему, затем тело. Длина допустима от 1 до 1024. Если заголовок неверен или тело не помещается целиком, верни пустую строку, nil и false. При успехе верни тело строкой, оставшиеся байты после кадра и true. Исходный срез не меняй.\nПример\n[0,2,'O','K',9] → \"OK\", [9], true",
        "TakeFrame(data []byte) (string, []byte, bool)",
        """if len(data)<2 { return "",nil,false }
    n:=int(data[0])*256+int(data[1])
    if n<1 || n>1024 || len(data)<2+n { return "",nil,false }
    body:=string(data[2:2+n])
    rest:=append([]byte(nil),data[2+n:]...)
    return body,rest,true""",
        """    got,rest,ok:=TakeFrame([]byte{0,2,'O','K',9})
    if !ok || got!="OK" || !reflect.DeepEqual(rest,[]byte{9}) {t.Fatal(got,rest,ok)}
    if _,_,ok:=TakeFrame([]byte{0,3,'O','K'}); ok {t.Fatal("Неполное тело")}
    if body,tail,ok:=TakeFrame([]byte{0,0}); ok || body!="" || tail!=nil {t.Fatal("Нулевая длина должна дать пустую строку, nil и false")}
    src:=[]byte{0,1,'A',7}
    _,rest,_=TakeFrame(src)
    if !reflect.DeepEqual(src,[]byte{0,1,'A',7}) {t.Fatal("Вход изменён")}
    if !reflect.DeepEqual(rest,[]byte{7}) {t.Fatal("Потерян остаток после кадра")}""")

variant(56, "entry", "URL без чувствительных параметров",
        "Разбери URL raw через net/url. Удали из query параметры code, token и state, сохранив остальные. Верни строку URL. Если raw не разбирается как URL, верни исходную строку без изменений.\nПример\nhttps://shop.test/cb?code=1&page=2 → https://shop.test/cb?page=2",
        "StripSecrets(raw string) string",
        """u,err:=url.Parse(raw)
    if err!=nil { return raw }
    q:=u.Query()
    q.Del("code"); q.Del("token"); q.Del("state")
    u.RawQuery=q.Encode()
    return u.String()""",
        """    got:=StripSecrets("https://shop.test/cb?code=1&page=2&token=x")
    if got!="https://shop.test/cb?page=2" {t.Fatal(got)}
    got=StripSecrets("https://shop.test/cb?state=s&a=1&b=2")
    if got!="https://shop.test/cb?a=1&b=2" {t.Fatal(got)}
    if got:=StripSecrets("https://shop.test/cb"); got!="https://shop.test/cb" {t.Fatal(got)}
    if got:=StripSecrets("://bad"); got!="://bad" {t.Fatal("Неверный URL изменён")}""",
        types='import "net/url"')

variant(56, "exam", "Безопасная запись для журнала",
        "Верни новую map[string]string только с разрешёнными ключами sub, iss, aud, method, path. Отсутствующие ключи не добавляй. Остальные ключи, включая token, authorization, password, отбрось. Исходную map не меняй. Для nil входной map верни пустую map.\nПример\n{\"sub\":\"u1\",\"token\":\"secret\"} → {\"sub\":\"u1\"}",
        "SafeClaims(in map[string]string) map[string]string",
        """out:=map[string]string{}
    allowed:=map[string]bool{"sub":true,"iss":true,"aud":true,"method":true,"path":true}
    for k,v:=range in { if allowed[k] { out[k]=v } }
    return out""",
        """    src:=map[string]string{"sub":"u1","token":"secret","method":"GET","password":"x","aud":"orders"}
    got:=SafeClaims(src)
    if !reflect.DeepEqual(got,map[string]string{"sub":"u1","method":"GET","aud":"orders"}) {t.Fatal(got)}
    if _,ok:=src["token"]; !ok {t.Fatal("Исходная map изменена")}
    if got:=SafeClaims(nil); got==nil || len(got)!=0 {t.Fatal("nil map")}""")

variant(75, "entry", "Заголовок Basic Auth",
        "Собери значение заголовка Authorization для пары client id и secret: строка Basic, пробел и base64 от id:secret. Используй encoding/base64 и StdEncoding. Пустые идентификатор или секрет недопустимы: верни пустую строку.\nПример\nBasicHeader(\"user\",\"pass\") → \"Basic dXNlcjpwYXNz\"",
        "BasicHeader(id, secret string) string",
        """if id=="" || secret=="" { return "" }
    return "Basic "+base64.StdEncoding.EncodeToString([]byte(id+":"+secret))""",
        """    if got:=BasicHeader("user","pass"); got!="Basic dXNlcjpwYXNz" {t.Fatal(got)}
    if got:=BasicHeader("","pass"); got!="" {t.Fatal("Пустой id")}
    if got:=BasicHeader("user",""); got!="" {t.Fatal("Пустой секрет")}
    if got:=BasicHeader("a","b"); got!="Basic YTpi" {t.Fatal(got)}""",
        types='import "encoding/base64"')

variant(75, "exam", "Токен из Bearer-заголовка",
        "Извлеки токен из значения Authorization. Допустим только префикс \"Bearer \" с одним пробелом; токен после него должен быть непустым и не содержать пробелов. Иначе верни пустую строку и false. Вход не меняй.\nПример\n\"Bearer abc.def\" → \"abc.def\", true\n\"Basic abc\" → \"\", false",
        "Bearer(header string) (string, bool)",
        """const prefix="Bearer "
    if len(header)<=len(prefix) || header[:len(prefix)]!=prefix { return "",false }
    token:=header[len(prefix):]
    for i:=0;i<len(token);i++ { if token[i]==' ' || token[i]=='\\t' { return "",false } }
    return token,true""",
        """    for _,c:=range []struct{h,t string; ok bool}{
        {"Bearer abc.def","abc.def",true},{"Basic abc","",false},
        {"Bearer ","",false},{"bearer abc","",false},{"Bearer a b","",false},
    } {
        tok,ok:=Bearer(c.h)
        if tok!=c.t || ok!=c.ok {t.Fatalf("%q: %q %v",c.h,tok,ok)}
    }""")


# Independent entry and exit tasks for Go service lessons 39-41, 69, 70.
variant(39, "entry", "Число оплат клиента",
        "Через переданное подключение db посчитай количество заказов client_id = id со статусом paid. Используй контекст ctx и параметризованный запрос. Данные не меняй. Если клиента нет, верни 0 и nil. При отменённом контексте верни ошибку.\nПример\nНа исходных данных клиент 1 имеет три оплаты, клиент 2 — ноль.",
        "PaidCount(ctx context.Context, db *sql.DB, id int) (int, error)",
        """var n int
    err:=db.QueryRowContext(ctx,"SELECT count(*) FROM orders WHERE client_id=$1 AND status='paid'",id).Scan(&n)
    return n,err""",
        """    db,err:=sql.Open("postgres","sslmode=disable")
    if err!=nil {t.Fatal(err)}
    defer db.Close()
    if _,err=db.Exec("DELETE FROM orders WHERE id BETWEEN 701 AND 703"); err!=nil {t.Fatal(err)}
    defer db.Exec("DELETE FROM orders WHERE id BETWEEN 701 AND 703")
    for _,c:=range []struct{id,want int}{{1,3},{2,0},{3,1},{99,0}} {
        got,err:=PaidCount(context.Background(),db,c.id)
        if err!=nil || got!=c.want {t.Fatalf("клиент %d: %d %v",c.id,got,err)}
    }
    ctx,cancel:=context.WithCancel(context.Background()); cancel()
    if _,err:=PaidCount(ctx,db,1); err==nil {t.Fatal("отмена контекста")}
    if _,err=db.Exec("INSERT INTO orders VALUES (701,2,7,'paid',CURRENT_DATE),(702,2,7,'paid',CURRENT_DATE),(703,2,7,'cancelled',CURRENT_DATE)"); err!=nil {t.Fatal(err)}
    for _,tc:=range []struct{id,want int}{{2,2},{1,3},{4,0}} {
        got,e:=PaidCount(context.Background(),db,tc.id)
        if e!=nil || got!=tc.want {t.Fatalf("после новых оплат клиента %d: получили %d и %v, нужно %d",tc.id,got,e,tc.want)}
    }""",
        types='import (\n    "context"\n    "database/sql"\n)',
        test_imports='\n    "context"\n    "database/sql"\n    _ "github.com/lib/pq"')

variant(39, "exam", "Транзакция с откатом",
        "Открой транзакцию через db.BeginTx с контекстом ctx. Если начало не удалось, верни ошибку без вызова fn. Вызови fn один раз. При ошибке fn откати транзакцию и верни именно её ошибку. Если fn вернула nil, вызови Commit и верни его результат. Даже успешная вставка может нарушить отложенное ограничение при фиксации. После возврата WithTx транзакция должна быть завершена.\nПример\nfn вставила строку и вернула ошибку → строка не сохранилась\nfn вставила строку и вернула nil → строка сохранилась",
        "WithTx(ctx context.Context, db *sql.DB, fn func(*sql.Tx) error) error",
        """tx,err:=db.BeginTx(ctx,nil)
    if err!=nil { return err }
    if err:=fn(tx); err!=nil { _=tx.Rollback(); return err }
    return tx.Commit()""",
        """    db,err:=sql.Open("postgres","sslmode=disable")
    if err!=nil {t.Fatal(err)}
    defer db.Close()
    ctx:=context.Background()
    stopped,cancel:=context.WithCancel(ctx)
    cancel()
    calls:=0
    err=WithTx(stopped,db,func(*sql.Tx) error {calls++;return nil})
    if err==nil || calls!=0 {t.Fatalf("отменённый контекст: fn вызвана %d раз, ошибка %v",calls,err)}
    if _,err=db.Exec("DROP TABLE IF EXISTS tx_audit; CREATE TABLE tx_audit(id int UNIQUE DEFERRABLE INITIALLY DEFERRED)"); err!=nil {t.Fatal(err)}
    defer db.Exec("DROP TABLE IF EXISTS tx_audit")
    boom:=errors.New("отказ операции")
    for _,tc:=range []struct{name string; id int; result error}{
        {"фиксация",1,nil},{"откат при ошибке fn",2,boom},{"ошибка на Commit",1,nil},
    } {
        t.Run(tc.name,func(t *testing.T){
            var txUsed *sql.Tx
            var insertErr error
            calls:=0
            got:=WithTx(ctx,db,func(tx *sql.Tx) error{
                calls++
                txUsed=tx
                _,insertErr=tx.Exec("INSERT INTO tx_audit VALUES ($1)",tc.id)
                if insertErr!=nil {return insertErr}
                return tc.result
            })
            if txUsed!=nil {
                if e:=txUsed.Rollback(); !errors.Is(e,sql.ErrTxDone) {t.Fatalf("транзакция осталась открытой: %v",e)}
            }
            if calls!=1 || insertErr!=nil {t.Fatalf("вызовов fn: %d, ошибка вставки %v",calls,insertErr)}
            if tc.name=="ошибка на Commit" {
                var cause *pq.Error
                if !errors.As(got,&cause) || cause.Code!="23505" {t.Fatalf("верни ошибку уникальности из Commit, получено %v",got)}
            } else if got!=tc.result {t.Fatalf("верни %v, получено %v",tc.result,got)}
            var total,valid int
            if e:=db.QueryRow("SELECT count(*), count(*) FILTER(WHERE id=1) FROM tx_audit").Scan(&total,&valid); e!=nil {t.Fatal(e)}
            if total!=1 || valid!=1 {t.Fatalf("после операции в таблице должна остаться только строка 1, всего строк %d",total)}
        })
        if t.Failed() {return}
    }""",
        types='import (\n    "context"\n    "database/sql"\n)',
        test_imports='\n    "context"\n    "database/sql"\n    "errors"\n    "github.com/lib/pq"')

variant(40, "entry", "Счётчик просмотров",
        "Атомарно увеличь на единицу целочисленный счётчик в Redis по ключу visits:<page> и верни новое значение. Используй переданный контекст и клиент. Для новой страницы первый вызов возвращает 1. Сохрани срок жизни существующего ключа. Если значение не является целым числом или ctx отменён, верни ошибку и сохрани прежнее значение.\nПример\nVisit для страницы home дважды → 1, затем 2",
        "Visit(ctx context.Context, rdb *redis.Client, page string) (int64, error)",
        """return rdb.Incr(ctx,"visits:"+page).Result()""",
        """    rdb:=redis.NewClient(&redis.Options{Addr:"127.0.0.1:6379"})
    defer rdb.Close()
    ctx:=context.Background()
    if err:=rdb.FlushDB(ctx).Err(); err!=nil {t.Fatal(err)}
    for want:=int64(1);want<=3;want++ {
        got,err:=Visit(ctx,rdb,"home")
        if err!=nil || got!=want {t.Fatalf("%d %v",got,err)}
    }
    if got,err:=Visit(ctx,rdb,"other"); err!=nil || got!=1 {t.Fatalf("другая страница: %d %v",got,err)}
    if err:=rdb.Set(ctx,"visits:offers",41,time.Minute).Err(); err!=nil {t.Fatal(err)}
    start:=make(chan struct{})
    type result struct {n int64; err error}
    results:=make(chan result,16)
    for i:=0;i<cap(results);i++ {
        go func(){
            <-start
            n,e:=Visit(ctx,rdb,"offers")
            results<-result{n,e}
        }()
    }
    close(start)
    seen:=map[int64]bool{}
    for i:=0;i<cap(results);i++ {
        r:=<-results
        if r.err!=nil {t.Error(r.err)}
        seen[r.n]=true
    }
    for n:=int64(42);n<=57;n++ {if !seen[n] {t.Fatalf("среди ответов не хватает номера %d",n)}}
    if ttl,e:=rdb.PTTL(ctx,"visits:offers").Result(); e!=nil || ttl<=0 || ttl>time.Minute {t.Fatalf("потерян срок ключа: %v %v",ttl,e)}
    stopped,cancel:=context.WithCancel(ctx); cancel()
    if _,e:=Visit(stopped,rdb,"offers"); e==nil {t.Fatal("пропущена отмена")}
    if e:=rdb.Set(ctx,"visits:bad","offline",0).Err(); e!=nil {t.Fatal(e)}
    if _,e:=Visit(ctx,rdb,"bad");e==nil {t.Fatal("ожидалась ошибка Redis для offline")}
    for key,want:=range map[string]string{"offers":"57","home":"3","other":"1","bad":"offline"} {
        if v,e:=rdb.Get(ctx,"visits:"+key).Result(); e!=nil || v!=want {t.Fatalf("visits:%s: %q, нужно %q, ошибка %v",key,v,want,e)}
    }""",
        types='import (\n    "context"\n    "github.com/redis/go-redis/v9"\n)',
        test_imports='\n    "context"\n    "time"\n    "github.com/redis/go-redis/v9"')

variant(40, "exam", "Одноразовая блокировка с TTL",
        "Попробуй установить ключ key со значением value и сроком ttl, только если ключа ещё нет. Верни true при создании и false, если ключ уже существует. Используй SetNX и переданный контекст. ttl положителен и кратен миллисекунде. При отказе сохрани значение и исходный срок чужого ключа. Ошибку клиента передай вызывающему коду.\nПример\nПервый Claim с ключом lock → true, второй → false; значение остаётся первым",
        "Claim(ctx context.Context, rdb *redis.Client, key, value string, ttl time.Duration) (bool, error)",
        """return rdb.SetNX(ctx,key,value,ttl).Result()""",
        """    rdb:=redis.NewClient(&redis.Options{Addr:"127.0.0.1:6379"})
    defer rdb.Close()
    ctx:=context.Background()
    if err:=rdb.FlushDB(ctx).Err(); err!=nil {t.Fatal(err)}
    first:=37500*time.Millisecond
    started:=time.Now()
    ok,err:=Claim(ctx,rdb,"lock","owner-a",first)
    if err!=nil || !ok {t.Fatal("первый захват",ok,err)}
    ok,err=Claim(ctx,rdb,"lock","owner-b",2*time.Minute)
    if err!=nil || ok {t.Fatal("занятый ключ должен дать false и nil",ok,err)}
    if got:=rdb.Get(ctx,"lock").Val(); got!="owner-a" {t.Fatal("значение изменилось",got)}
    ttl,e:=rdb.PTTL(ctx,"lock").Result()
    if e!=nil || ttl<=0 || ttl>first || ttl<first-time.Since(started)-100*time.Millisecond {t.Fatalf("после повторного захвата PTTL=%v, исходный срок %v, ошибка %v",ttl,first,e)}
    if e:=rdb.Set(ctx,"existing","fixed",0).Err(); e!=nil {t.Fatal(e)}
    if ok,e:=Claim(ctx,rdb,"existing","new",time.Minute); ok || e!=nil {t.Fatal("ключ без срока уже занят",ok,e)}
    if rdb.PTTL(ctx,"existing").Val()>=0 || rdb.Get(ctx,"existing").Val()!="fixed" {t.Fatal("изменён бессрочный ключ")}
    stopped,cancel:=context.WithCancel(ctx); cancel()
    if ok,e:=Claim(stopped,rdb,"free","worker",time.Minute); ok || e==nil {t.Fatal("отменённый контекст",ok,e)}
    if ok,e:=Claim(ctx,rdb,"free","worker",time.Minute); !ok || e!=nil {t.Fatal("независимый ключ должен быть свободен",ok,e)}""",
        types='import (\n    "context"\n    "time"\n    "github.com/redis/go-redis/v9"\n)',
        test_imports='\n    "context"\n    "time"\n    "github.com/redis/go-redis/v9"')

variant(41, "entry", "Код gRPC в HTTP-статус",
        "Преобразуй ошибку gRPC в HTTP-код по правилам этого шлюза. Учитывай ошибки, обёрнутые через %w. Для nil верни 200. Для codes.InvalidArgument — 400, codes.NotFound — 404, codes.AlreadyExists — 409, codes.PermissionDenied — 403, для остальных — 500. Используй status.Code(err).\nПример\nstatus.Error(codes.NotFound,\"нет\") → 404\nerrors.New(\"boom\") → 500",
        "HTTPCode(err error) int",
        """if err==nil { return 200 }
    switch status.Code(err) {
    case codes.InvalidArgument: return 400
    case codes.NotFound: return 404
    case codes.AlreadyExists: return 409
    case codes.PermissionDenied: return 403
    default: return 500
    }""",
        """    for _,c:=range []struct{err error; code int}{
        {nil,200},{status.Error(codes.InvalidArgument,"x"),400},
        {status.Error(codes.NotFound,"x"),404},{status.Error(codes.AlreadyExists,"x"),409},
        {status.Error(codes.PermissionDenied,"x"),403},{status.Error(codes.Unavailable,"x"),500},
        {errors.New("plain"),500},
        {fmt.Errorf("rpc: %w",status.Error(codes.NotFound,"missing")),404},
        {errors.New("NotFound"),500},
    } {
        if got:=HTTPCode(c.err); got!=c.code {t.Fatalf("%v: %d",c.err,got)}
    }""",
        types='import (\n    "google.golang.org/grpc/codes"\n    "google.golang.org/grpc/status"\n)',
        test_imports='\n    "errors"\n    "fmt"\n    "google.golang.org/grpc/codes"\n    "google.golang.org/grpc/status"')

variant(41, "exam", "Исходящий идентификатор запроса",
        "Верни контекст, к исходящим метаданным которого добавлено значение id для ключа x-request-id. Если x-request-id уже есть, добавь id после прежних значений. Сохрани другие ключи, значения контекста и отмену родителя. Исходный ctx не меняй. Если id пустой, верни ctx без изменений.\nПример\nПосле вызова metadata.FromOutgoingContext(ctx) содержит x-request-id=[abc], а прежний ctx — нет",
        "WithRequestID(ctx context.Context, id string) context.Context",
        """if id=="" { return ctx }
    return metadata.AppendToOutgoingContext(ctx,"x-request-id",id)""",
        """    base:=metadata.NewOutgoingContext(context.Background(),metadata.Pairs("existing","keep"))
    ctx:=WithRequestID(base,"abc")
    md,ok:=metadata.FromOutgoingContext(ctx)
    if !ok || len(md.Get("x-request-id"))!=1 || md.Get("x-request-id")[0]!="abc" {t.Fatal("новая метка",md)}
    if got:=md.Get("existing"); len(got)!=1 || got[0]!="keep" {t.Fatal("старая метка потеряна",got)}
    old,_:=metadata.FromOutgoingContext(base)
    if len(old.Get("x-request-id"))!=0 {t.Fatal("исходный ctx изменён")}
    same:=WithRequestID(base,"")
    got,_:=metadata.FromOutgoingContext(same)
    if same!=base || len(got.Get("x-request-id"))!=0 {t.Fatal("для пустого id верни исходный контекст")}
    type key struct{}
    parent,cancel:=context.WithCancel(context.WithValue(ctx,key{},42))
    defer cancel()
    next:=WithRequestID(parent,"xyz")
    attrs,_:=metadata.FromOutgoingContext(next)
    check(attrs.Get("x-request-id"),[]string{"abc","xyz"})
    check(attrs.Get("existing"),[]string{"keep"})
    check(next.Value(key{}),42)
    previous,_:=metadata.FromOutgoingContext(parent)
    check(previous.Get("x-request-id"),[]string{"abc"})
    cancel()
    if next.Err()!=context.Canceled {t.Fatal("Отмена родителя потеряна")}""",
        types='import (\n    "context"\n    "google.golang.org/grpc/metadata"\n)',
        test_imports='\n    "context"\n    "google.golang.org/grpc/metadata"')

variant(69, "entry", "Предел процессоров Go",
        "Выбери значение для настройки GOMAXPROCS по правилу учебного сервиса. Не меняй параметры runtime. Верни n, если 1 <= n <= cpus; cpus, если n <= 0 или n > cpus. cpus положителен.\nПример\nClampProcs(0, 8) → 8\nClampProcs(4, 8) → 4\nClampProcs(16, 8) → 8",
        "ClampProcs(n, cpus int) int",
        """if n<1 || n>cpus { return cpus }
    return n""",
        """    for _,c:=range []struct{n,cpus,w int}{{0,8,8},{4,8,4},{16,8,8},{1,1,1},{8,8,8}} {
        if got:=ClampProcs(c.n,c.cpus); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(69, "exam", "Цель кучи по GOGC",
        "В упрощённой модели для 64-битной платформы живая куча занимает live байтов. Коэффициент роста percent задаётся в процентах. Дробную часть прироста в байтах отбрось. Реальный GC учитывает также корни и ограничения памяти. Верни целевую границу кучи live + live*percent/100 без переполнения для live от 0 до 1 ГиБ включительно. В этой функции ограничь percent диапазоном от 0 до 1000. Это условие задачи. В реальной настройке отрицательное значение через debug.SetGCPercent отключает обычный запуск GC по росту кучи, но лимит памяти всё ещё действует.\nПример\nHeapGoal(100, 100) → 200\nHeapGoal(100, -5) → 100",
        "HeapGoal(live, percent int) int",
        """if live<=0 { return 0 }
    if percent<0 { percent=0 }
    if percent>1000 { percent=1000 }
    return live + live*percent/100""",
        """    for _,c:=range []struct{live,pct,w int}{
        {100,100,200},{100,-5,100},{100,1500,1100},{0,100,0},{50,50,75},
    } {
        if got:=HeapGoal(c.live,c.pct); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(70, "entry", "Разбор адреса gRPC",
        "Раздели адрес через net.SplitHostPort. Требуются непустой host и десятичный порт из цифр 0–9 со значением от 1 до 65535. Сохрани исходную запись порта. При ошибке верни две пустые строки и ошибку. Проверять DNS не нужно.\nПример\n\"127.0.0.1:9000\" → \"127.0.0.1\", \"9000\"\n\"::1:9000\" → ошибка",
        "SplitAddress(addr string) (string, string, error)",
        """host,port,err:=net.SplitHostPort(addr)
    if err!=nil { return "","",err }
    if host=="" || port=="" { return "","",errors.New("empty host or port") }
    n,err:=strconv.ParseUint(port,10,16)
    if err!=nil || n==0 { return "","",errors.New("invalid port") }
    return host,port,nil""",
        """    host,port,err:=SplitAddress("127.0.0.1:9000")
    if err!=nil || host!="127.0.0.1" || port!="9000" {t.Fatal(host,port,err)}
    host,port,err=SplitAddress("[::1]:50051")
    if err!=nil || host!="::1" || port!="50051" {t.Fatal(host,port,err)}
    for _,p:=range []string{"00001","1","65535"} {
        if h,v,e:=SplitAddress("rpc.test:"+p); e!=nil || v!=p || h!="rpc.test" {t.Fatalf("порт %q должен сохраниться: %q %q %v",p,h,v,e)}
    }
    for _,bad:=range []string{"host:+9","host: 5","host:1_0","host:000","127.0.0.1","::1:9000",":9000","host:","host:http","host:-1","host:0","host:65536"} {
        if h,p,err:=SplitAddress(bad); err==nil || h!="" || p!="" {t.Fatal("принят неверный адрес",bad)}
    }""",
        types='import (\n    "errors"\n    "net"\n    "strconv"\n)', test_imports='')

variant(70, "exam", "Повтор после сбоя соединения",
        "Сервис выполняет идемпотентное чтение. Определи, разрешает ли его политика рассмотреть повтор. Бюджет времени, паузу и лимит попыток проверяет вызывающий код. Верни true, если ошибка gRPC имеет код Unavailable, DeadlineExceeded или ResourceExhausted. Для nil и остальных кодов верни false. Используй status.Code.\nПример\nstatus.Error(codes.Unavailable,\"down\") → true\nstatus.Error(codes.InvalidArgument,\"bad\") → false",
        "RetryableError(err error) bool",
        """if err==nil { return false }
    switch status.Code(err) {
    case codes.Unavailable, codes.DeadlineExceeded, codes.ResourceExhausted:
        return true
    default:
        return false
    }""",
        """    if RetryableError(nil) || RetryableError(fmt.Errorf("Unavailable")) {t.Fatal("Нужен код статуса, одного текста недостаточно")}
    for code,want:=range map[codes.Code]bool{
        codes.Unavailable:true,codes.DeadlineExceeded:true,codes.ResourceExhausted:true,
        codes.InvalidArgument:false,codes.OK:false,codes.Unknown:false,
    } {
        err:=status.Error(code,"x")
        if got:=RetryableError(err); got!=want {t.Fatalf("%v: %v",code,got)}
        if err!=nil && RetryableError(fmt.Errorf("rpc: %w",err))!=want {t.Fatalf("потерян код обёрнутой ошибки %v",code)}
    }""",
        types='import (\n    "google.golang.org/grpc/codes"\n    "google.golang.org/grpc/status"\n)',
        test_imports='\n    "fmt"\n    "google.golang.org/grpc/codes"\n    "google.golang.org/grpc/status"')


# Independent entry and exit tasks for PostgreSQL application lessons 52, 60, 66, 97.
variant(52, "entry", "Повторять ли транзакцию",
        "Верни true только для SQLSTATE кодов 40001 (serialization_failure) и 40P01 (deadlock_detected). Для остальных строк, пустой строки и неизвестных кодов верни false.\nПример\nRetryCode(\"40001\") → true\nRetryCode(\"23505\") → false",
        "RetryCode(code string) bool",
        """return code=="40001" || code=="40P01\"""",
        """    for code,want:=range map[string]bool{"40001":true,"40P01":true,"23505":false,"":false,"40001 ":false} {
        if got:=RetryCode(code); got!=want {t.Fatalf("%q: %v",code,got)}
    }""")

variant(52, "exam", "Число открытых заявок",
        "Через переданное подключение db посчитай количество строк таблицы traffic со статусом new. Используй контекст ctx. Верни число и ошибку запроса. Данные не меняй.\nПример\nЕсли в таблице 120 строк new, верни 120.",
        "NewCount(ctx context.Context, db *sql.DB) (int, error)",
        """var n int
    err:=db.QueryRowContext(ctx,"SELECT count(*) FROM traffic WHERE status='new'").Scan(&n)
    return n,err""",
        """    db,err:=sql.Open("postgres","sslmode=disable")
    if err!=nil {t.Fatal(err)}
    defer db.Close()
    reset:="TRUNCATE traffic; INSERT INTO traffic SELECT i,i%1000,CASE WHEN i%500=0 THEN 'new' ELSE 'paid' END FROM generate_series(1,60000) i"
    if _,err=db.Exec(reset); err!=nil { t.Fatal(err) }
    defer db.Exec(reset)
    for _,tc:=range []struct{name,change string; want,total int}{
        {"исходная таблица","",120,60000},
        {"часть заявок закрыта","UPDATE traffic SET status='paid' WHERE id<=5000",110,60000},
        {"новых нет","UPDATE traffic SET status='paid' WHERE status='new'",0,60000},
        {"новые клиенты","INSERT INTO traffic VALUES(60001,9,'new'),(60002,9,'new'),(60003,8,'cancelled')",2,60003},
    } {
        if tc.change!="" {
            if _,err=db.Exec(tc.change); err!=nil { t.Fatal(err) }
        }
        got,err:=NewCount(context.Background(),db)
        if err!=nil || got!=tc.want {t.Fatalf("%s: получено %d, ошибка %v, ожидалось %d",tc.name,got,err,tc.want)}
        var total,opened int
        if err:=db.QueryRow("SELECT count(*), count(*) FILTER(WHERE status='new') FROM traffic").Scan(&total,&opened); err!=nil {t.Fatal(err)}
        if opened!=tc.want || total!=tc.total {t.Fatal("Не меняй строки traffic")}
    }
    ctx,cancel:=context.WithCancel(context.Background())
    cancel()
    if _,err=NewCount(ctx,db); err==nil { t.Fatal("Отменённый контекст должен вернуть ошибку") }""",
        types='import (\n    "context"\n    "database/sql"\n)',
        test_imports='\n    "context"\n    "database/sql"\n    _ "github.com/lib/pq"')

# The booking project is assessed independently of the student's Reserve solution.
_db_types = 'import (\n    "context"\n    "database/sql"\n)'
_db_imports = '\n    "context"\n    "database/sql"\n    _ "github.com/lib/pq"'

variant(60, "entry", "Сверка брони после потери ответа",
        "Клиент не получил ответ на POST и хочет проверить результат по ключу. Реализуй LookupBooking. "
        "В requests(key text PRIMARY KEY, amount int) найди точное совпадение key. Передай ctx в запрос. "
        "Для существующей брони верни (amount, true, nil), для отсутствующей — (0, false, nil). "
        "При ошибке БД или отменённом контексте верни (0, false, err). Не меняй данные. "
        "Ключ может содержать пробелы и апострофы.\nПример\n"
        "В requests есть ('cart-9', 3). Ключ cart-9 даёт (3, true, nil), а CART-9 даёт (0, false, nil).",
        "LookupBooking(ctx context.Context, db *sql.DB, key string) (int, bool, error)",
        """var amount int
err := db.QueryRowContext(ctx, "SELECT amount FROM requests WHERE key=$1", key).Scan(&amount)
if err == sql.ErrNoRows {
    return 0, false, nil
}
if err != nil {
    return 0, false, err
}
return amount, true, nil""",
        """    db, err := sql.Open("postgres", "sslmode=disable")
    if err != nil { t.Fatal(err) }
    defer db.Close()
    if _,err = db.Exec("TRUNCATE requests; INSERT INTO requests VALUES ('cart-9',3), ('Sam''s bag',5)"); err!=nil { t.Fatal(err) }
    for _,tc := range []struct{key string; amount int; found bool}{
        {"CART-9",0,false}, {"cart-9",3,true}, {"Sam's bag",5,true}, {"cart-9 ",0,false},
    } {
        t.Run(tc.key, func(t *testing.T){
            n,ok,err := LookupBooking(context.Background(),db,tc.key)
            if err!=nil || n!=tc.amount || ok!=tc.found {
                t.Fatalf("ключ %q: получено (%d, %t, %v), нужно (%d, %t, nil)",tc.key,n,ok,err,tc.amount,tc.found)
            }
        })
    }
    var intact bool
    err=db.QueryRow("SELECT count(*)=2 AND bool_and((key='cart-9' AND amount=3) OR (key='Sam''s bag' AND amount=5)) FROM requests").Scan(&intact)
    if err!=nil || !intact { t.Fatal("Проверь, что исходные брони сохранены",err) }
    ctx,cancel:=context.WithCancel(context.Background())
    cancel()
    if n,ok,e:=LookupBooking(ctx,db,"cart-9"); n!=0 || ok || !errors.Is(e,context.Canceled) {
        t.Fatalf("отмена запроса: получено (%d, %t, %v), ожидается context.Canceled",n,ok,e)
    }""", types=_db_types, test_imports=_db_imports+'\n    "errors"')

variant(60, "exam", "Отмена брони без двойного возврата",
        "Реализуй CancelAPI(db). Обработчик уже подключён к маршруту /booking. Для любого метода кроме DELETE "
        "ответь 405. Для DELETE без непустого заголовка Idempotency-Key ответь 400. В обоих случаях данные не меняй.\n"
        "Ключ однозначно задаёт бронь в requests(key text PRIMARY KEY, amount int). Удали её и прибавь amount "
        "к stock.qty товара id=1 в одной транзакции. Другие товары и брони не меняй. После успешного COMMIT "
        "ответь 204 без тела. Если ключа нет в таблице, в том числе при повторе, ответь 404. "
        "Из одновременных отмен одной брони только одна должна вернуть 204.\n"
        "Если товара нет, запрос к БД завершился ошибкой или транзакцию не удалось зафиксировать, ответь 500. "
        "При ошибке до фиксации откати изменения. Используй контекст HTTP-запроса.\nПример\n"
        "Остаток 2, бронь A на 3 единицы. Первый DELETE с ключом A даёт 204 и остаток 5. Повтор даёт 404 и остаток 5.",
        "CancelAPI(db *sql.DB) http.Handler",
        """return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
    if r.Method != http.MethodDelete {
        w.WriteHeader(405)
        return
    }
    key := r.Header.Get("Idempotency-Key")
    if key == "" {
        w.WriteHeader(400)
        return
    }
    ctx := r.Context()
    tx, err := db.BeginTx(ctx, nil)
    if err != nil {
        w.WriteHeader(500)
        return
    }
    defer tx.Rollback()
    var amount int
    err = tx.QueryRowContext(ctx, "DELETE FROM requests WHERE key=$1 RETURNING amount", key).Scan(&amount)
    if err == sql.ErrNoRows {
        w.WriteHeader(404)
        return
    }
    if err != nil {
        w.WriteHeader(500)
        return
    }
    var qty int
    err = tx.QueryRowContext(ctx, "UPDATE stock SET qty=qty+$1 WHERE id=1 RETURNING qty", amount).Scan(&qty)
    if err != nil || tx.Commit() != nil {
        w.WriteHeader(500)
        return
    }
    w.WriteHeader(204)
})""",
        """    db,err:=sql.Open("postgres","sslmode=disable")
    if err!=nil { t.Fatal(err) }
    defer db.Close()
    exec:=func(query string){
        t.Helper()
        if _,err:=db.Exec(query); err!=nil { t.Fatal(err) }
    }
    exec("TRUNCATE requests,stock; INSERT INTO stock VALUES(1,2),(2,19); INSERT INTO requests VALUES('A',3),('B',1),('C',4)")
    h:=CancelAPI(db)
    send:=func(ctx context.Context,method,key string) int {
        r:=httptest.NewRequest(method,"/booking",nil).WithContext(ctx)
        if key!="" { r.Header.Set("Idempotency-Key",key) }
        w:=httptest.NewRecorder()
        h.ServeHTTP(w,r)
        if w.Code==204 && w.Body.Len()!=0 { t.Errorf("204 не допускает тела ответа") }
        return w.Code
    }
    ctx:=context.Background()
    status:=func(method,key string,want int){
        t.Helper()
        if got:=send(ctx,method,key); got!=want { t.Fatalf("%s ключ %q: HTTP %d, ожидался %d",method,key,got,want) }
    }
    state:=func(want int,keys string){
        t.Helper()
        var qty,other int
        var bookings string
        err:=db.QueryRow("SELECT COALESCE((SELECT qty FROM stock WHERE id=1),-1), (SELECT qty FROM stock WHERE id=2), COALESCE(string_agg(key||'='||amount,',' ORDER BY key),'') FROM requests").Scan(&qty,&other,&bookings)
        if err!=nil { t.Fatal(err) }
        if qty!=want || other!=19 || bookings!=keys {
            t.Fatalf("остатки (%d,%d), брони %q. Ожидались (%d,19), %q",qty,other,bookings,want,keys)
        }
    }
    status("POST","A",405)
    status("GET","",405)
    status("DELETE","",400)
    status("DELETE","missing",404)
    stopped,cancel:=context.WithCancel(ctx)
    cancel()
    if got:=send(stopped,"DELETE","A"); got!=500 { t.Fatalf("отменённый контекст: HTTP %d вместо 500",got) }
    state(2,"A=3,B=1,C=4")
    start:=make(chan struct{})
    results:=make(chan int,8)
    for i:=0;i<cap(results);i++ {
        go func(){ <-start; results<-send(ctx,"DELETE","A") }()
    }
    close(start)
    counts:=map[int]int{}
    for i:=0;i<cap(results);i++ { counts[<-results]++ }
    if counts[204]!=1 || counts[404]!=7 { t.Fatalf("одновременные отмены: %v, нужны один 204 и семь 404",counts) }
    status("DELETE","A",404)
    state(5,"B=1,C=4")
    exec("DELETE FROM stock WHERE id=1")
    status("DELETE","B",500)
    state(-1,"B=1,C=4")
    exec("INSERT INTO stock VALUES(1,2147483647)")
    status("DELETE","C",500)
    state(2147483647,"B=1,C=4")
    exec("UPDATE stock SET qty=0 WHERE id=1")
    status("DELETE","C",204)
    state(4,"B=1")
    status("DELETE","B",204)
    state(5,"")""",
        types='import (\n    "database/sql"\n    "net/http"\n)',
        test_imports=_db_imports+'\n    "net/http/httptest"')

variant(66, "entry", "Сколько событий ждёт отправки",
        "Дан срез флагов sent: true означает уже отправленное событие, false — ожидающее. Верни количество неотправленных событий, сохраняя вход неизменным. Для пустого среза верни 0.\nПример\n[true,false,false] → 2",
        "Pending(sent []bool) int",
        """n:=0
    for _,ok:=range sent { if !ok { n++ } }
    return n""",
        """    for _,c:=range []struct{s []bool; w int}{
        {[]bool{true,false,false},2},{[]bool{true,true},0},{nil,0},{[]bool{false},1},
    } {
        before:=append([]bool(nil),c.s...)
        if got:=Pending(c.s); got!=c.w {t.Fatalf("флаги %v: получено %d, нужно %d",before,got,c.w)}
        if !reflect.DeepEqual(before,c.s) {t.Fatalf("изменён вход: %v → %v",before,c.s)}
    }""")

variant(66, "exam", "Повтор подтверждения отправки",
        "Брокер уже подтвердил приём сообщения. Теперь нужно отметить отправку в PostgreSQL. "
        "Реализуй ConfirmSent для таблицы events(id bigint PRIMARY KEY, order_id int UNIQUE, sent boolean). "
        "Аргумент id — номер события, а не заказа. В этом сценарии sent всегда true или false.\n"
        "Если строка существует и sent=false, установи sent=true и верни (true, nil). Для повтора или "
        "отсутствующей записи верни (false, nil). Не создавай и не удаляй строки. "
        "При одновременных подтверждениях одного события true должен получить только один вызов. "
        "Передай ctx в запрос. При ошибке верни (false, err). Сам брокер в этой задаче не вызывается.\n"
        "Пример\nСобытие 81 для заказа 3 ещё не отмечено. Два вызова с id=81 дают сначала true, затем false. "
        "В таблице остаётся одна строка события 81 с sent=true.",
        "ConfirmSent(ctx context.Context, db *sql.DB, id int64) (bool, error)",
        """result, err := db.ExecContext(ctx, "UPDATE events SET sent=true WHERE id=$1 AND sent=false", id)
if err != nil {
    return false, err
}
n, err := result.RowsAffected()
return n == 1, err""",
        """    db,err:=sql.Open("postgres","sslmode=disable")
    if err!=nil { t.Fatal(err) }
    defer db.Close()
    _,err=db.Exec("TRUNCATE events; INSERT INTO events(id,order_id,sent) OVERRIDING SYSTEM VALUE VALUES (81,3,false),(82,4,true),(83,1,false),(5000000000,6,false)")
    if err!=nil {t.Fatal(err)}
    ctx:=context.Background()
    confirm:=func(id int64,want bool){
        t.Helper()
        got,err:=ConfirmSent(ctx,db,id)
        if err!=nil || got!=want {t.Fatalf("событие %d: получено %t, ошибка %v, ожидалось %t",id,got,err,want)}
    }
    confirm(3,false)
    confirm(82,false)
    stopped,cancel:=context.WithCancel(ctx)
    cancel()
    if ok,e:=ConfirmSent(stopped,db,81); ok || !errors.Is(e,context.Canceled) {
        t.Fatalf("отмена контекста: ожидались false и context.Canceled, получены %t и %v",ok,e)
    }
    type outcome struct{ changed bool; err error }
    start:=make(chan struct{})
    results:=make(chan outcome,8)
    for i:=0;i<cap(results);i++ {
        go func(){
            <-start
            changed,err:=ConfirmSent(ctx,db,81)
            results<-outcome{changed,err}
        }()
    }
    close(start)
    changed:=0
    for i:=0;i<cap(results);i++ {
        result:=<-results
        if result.err!=nil {t.Error(result.err)}
        if result.changed {changed++}
    }
    if changed!=1 { t.Fatalf("из восьми подтверждений true вернули %d, ожидалось одно",changed) }
    confirm(81,false)
    confirm(5000000000,true)
    confirm(5000000000,false)
    var valid bool
    err=db.QueryRow("SELECT count(*)=4 AND bool_and(sent IS NOT DISTINCT FROM (id<>83) AND (id,order_id) IN ((81,3),(82,4),(83,1),(5000000000,6))) FROM events").Scan(&valid)
    if err!=nil || !valid {t.Fatalf("Проверь сохранность id, order_id и флагов отправки: %v",err)}""",
        types=_db_types, test_imports=_db_imports+'\n    "errors"')


variant(97, "entry", "Число обещаний в outbox",
        "Через переданное подключение db посчитай количество строк таблицы dispatch_outbox. Используй контекст ctx. Верни число и ошибку запроса. Таблицу не меняй.\nПример\nЕсли в outbox две строки, верни 2.",
        "OutboxCount(ctx context.Context, db *sql.DB) (int, error)",
        """var n int
    err:=db.QueryRowContext(ctx,"SELECT count(*) FROM dispatch_outbox").Scan(&n)
    return n,err""",
        """    db,err:=sql.Open("postgres","sslmode=disable")
    if err!=nil {t.Fatal(err)}
    defer db.Close()
    if _,err:=db.Exec("DELETE FROM dispatch_outbox"); err!=nil {t.Fatal(err)}
    got,err:=OutboxCount(context.Background(),db)
    if err!=nil || got!=0 {t.Fatalf("%d %v",got,err)}
    if _,err:=db.Exec("INSERT INTO dispatch_outbox(order_id,action) VALUES(42,'ship'),(42,'check')"); err!=nil {t.Fatal(err)}
    defer db.Exec("DELETE FROM dispatch_outbox")
    got,err=OutboxCount(context.Background(),db)
    if err!=nil || got!=2 {t.Fatalf("%d %v",got,err)}
    if _,err=db.Exec("INSERT INTO dispatch_outbox VALUES(77,'check')"); err!=nil {t.Fatal(err)}
    got,err=OutboxCount(context.Background(),db)
    if err!=nil || got!=3 { t.Fatalf("Два заказа, три команды. Получено %d, ошибка %v",got,err) }
    var intact bool
    if err=db.QueryRow("SELECT count(*)=3 AND bool_and((order_id,action) IN ((42,'ship'),(42,'check'),(77,'check'))) FROM dispatch_outbox").Scan(&intact); err!=nil || !intact { t.Fatal("Изменены данные outbox",err) }
    ctx,cancel:=context.WithCancel(context.Background())
    cancel()
    if _,err=OutboxCount(ctx,db); err==nil {t.Fatal("Не потеряй отмену контекста")}""",
        types='import (\n    "context"\n    "database/sql"\n)',
        test_imports='\n    "context"\n    "database/sql"\n    _ "github.com/lib/pq"')

variant(97, "exam", "Текущее состояние доставки",
        "В переданной транзакции tx прочитай state из deliveries для строки id. Используй контекст ctx. Учитывай изменения, ещё не зафиксированные в tx. Не меняй данные, не запрашивай блокировку строки и не завершай транзакцию. Если строки нет, верни пустую строку и sql.ErrNoRows. Остальные ошибки передай вызывающему коду.\nПример\nДля id=42 на исходных данных верни pending.",
        "ReadState(ctx context.Context, tx *sql.Tx, id int) (string, error)",
        """var state string
    err:=tx.QueryRowContext(ctx,"SELECT state FROM deliveries WHERE id=$1",id).Scan(&state)
    return state,err""",
        """    db,err:=sql.Open("postgres","sslmode=disable")
    if err!=nil {t.Fatal(err)}
    defer db.Close()
    tx,err:=db.Begin()
    if err!=nil {t.Fatal(err)}
    defer tx.Rollback()
    for id,want:=range map[int]string{42:"pending",77:"unknown"} {
        got,err:=ReadState(context.Background(),tx,id)
        if err!=nil || got!=want {t.Fatalf("%d: %q %v",id,got,err)}
    }
    if got,err:=ReadState(context.Background(),tx,999); err!=sql.ErrNoRows || got!="" {t.Fatalf("нет строки: %q %v, нужен sql.ErrNoRows",got,err)}
    // A second transaction can lock a row after a plain SELECT, even before tx ends.
    probe,err:=db.Begin()
    if err!=nil { t.Fatal(err) }
    defer probe.Rollback()
    if _,err=probe.Exec("SELECT id FROM deliveries WHERE id IN (42,77) FOR UPDATE NOWAIT"); err!=nil {
        t.Fatalf("Чтение не должно удерживать блокировку строки: %v",err)
    }
    if err=probe.Rollback(); err!=nil {t.Fatal(err)}
    if _,err=tx.Exec("UPDATE deliveries SET state='shipped' WHERE id=42"); err!=nil { t.Fatal(err) }
    if got,err:=ReadState(context.Background(),tx,42); err!=nil || got!="shipped" {
        t.Fatalf("В переданной транзакции состояние уже shipped, получено %q %v",got,err)
    }
    ctx,cancel:=context.WithCancel(context.Background())
    cancel()
    if _,err:=ReadState(ctx,tx,42); err==nil { t.Fatal("Передай ctx в запрос") }""",
        types='import (\n    "context"\n    "database/sql"\n)',
        test_imports='\n    "context"\n    "database/sql"\n    _ "github.com/lib/pq"')


# Independent entry and exit tasks for Kubernetes lesson 59 (without a cluster).
variant(59, "entry", "Имя образа и тег",
        "Разбери строку образа image на имя и тег. Допустим формат name:tag без пробелов, где name и tag непустые, а tag не равен latest. При ошибке верни пустые строки и false. Регистр тега сохраняй.\nПример\nSplitImage(\"busybox:1.36\") → \"busybox\", \"1.36\", true\nSplitImage(\"api:latest\") → \"\", \"\", false\nSplitImage(\"api\") → \"\", \"\", false",
        "SplitImage(image string) (string, string, bool)",
        """i:=strings.LastIndexByte(image,':')
    if i<=0 || i==len(image)-1 || strings.ContainsAny(image," \\t") { return "","",false }
    name,tag:=image[:i],image[i+1:]
    if strings.Contains(name,":") || tag=="latest" { return "","",false }
    return name,tag,true""",
        """    for _,c:=range []struct{img,n,t string; ok bool}{
        {"busybox:1.36","busybox","1.36",true},{"api:latest","","",false},
        {"api","","",false},{":1.36","","",false},{"api:","","",false},{"a:b:c","","",false},
    } {
        name,tag,ok:=SplitImage(c.img)
        if name!=c.n || tag!=c.t || ok!=c.ok {t.Fatalf("%q: %q %q %v",c.img,name,tag,ok)}
    }""",
        types='import "strings"')

variant(59, "exam", "Допустимый запас реплик",
        "В окне обновления n реплик должны оставаться доступны не меньше minAvailable и не больше maxSurge? Верни true, если ready находится в диапазоне [desired-surge, desired+surge] и desired, ready, surge неотрицательны, surge <= desired. Если desired <= 0 или surge < 0, верни false.\nПример\nWithinWindow(4, 4, 0) → true\nWithinWindow(4, 5, 1) → true\nWithinWindow(4, 6, 1) → false",
        "WithinWindow(desired, ready, surge int) bool",
        """if desired<=0 || ready<0 || surge<0 || surge>desired { return false }
    low:=desired-surge
    high:=desired+surge
    return ready>=low && ready<=high""",
        """    for _,c:=range []struct{d,r,s int; w bool}{
        {4,4,0,true},{4,5,1,true},{4,3,1,true},{4,6,1,false},
        {4,2,1,false},{0,0,0,false},{3,3,-1,false},{2,2,3,false},
    } {
        if got:=WithinWindow(c.d,c.r,c.s); got!=c.w {t.Fatalf("%+v: %v",c,got)}
    }""")


# Independent entry and exit tasks for observability and load lessons 57, 58, 71.
variant(57, "entry", "Средняя частота запросов",
        "Верни среднее число завершённых запросов в секунду: requests / seconds. Если seconds <= 0, верни 0. requests неотрицателен, seconds передаётся как float64.\nПример\nRate(12, 4) → 3\nRate(5, 0) → 0",
        "RequestRate(requests int, seconds float64) float64",
        """if seconds<=0 { return 0 }
    return float64(requests)/seconds""",
        """    for _,c:=range []struct{r int; s,w float64}{{12,4,3},{5,0,0},{0,4,0},{7,2,3.5},{3,-1,0}} {
        if got:=RequestRate(c.r,c.s); got!=c.w {t.Fatalf("%+v: %v",c,got)}
    }""")

variant(57, "exam", "Доля медленных запросов",
        "ok — число запросов длительностью не больше 300 мс, slow — число запросов дольше 300 мс. Верни долю медленных запросов от общего числа. Если общее число равно 0, верни 0. Результат от 0 до 1.\nПример\nSlowShare(8, 2) → 0.2\nSlowShare(0, 0) → 0",
        "SlowShare(ok, slow int) float64",
        """total:=ok+slow
    if total<=0 { return 0 }
    return float64(slow)/float64(total)""",
        """    for _,c:=range []struct{ok,slow int; w float64}{{8,2,0.2},{0,4,1},{4,0,0},{0,0,0}} {
        if got:=SlowShare(c.ok,c.slow); got!=c.w {t.Fatalf("%+v: %v",c,got)}
    }""")

variant(58, "entry", "Доля ошибок",
        "Верни долю ошибочных запросов среди n запросов: errors / n. Если n <= 0, верни 0. errors считается не меньше 0 и не больше n.\nПример\nErrorRate(100, 5) → 0.05\nErrorRate(0, 0) → 0",
        "ErrorRate(n, errors int) float64",
        """if n<=0 { return 0 }
    return float64(errors)/float64(n)""",
        """    for _,c:=range []struct{n,e int; w float64}{{100,5,0.05},{0,0,0},{4,4,1},{10,0,0}} {
        if got:=ErrorRate(c.n,c.e); got!=c.w {t.Fatalf("%+v: %v",c,got)}
    }""")

variant(58, "exam", "Превышение порога p95",
        "Верни true, если p95 задержка строго меньше limit и доля ошибок не больше maxErr. n > 0, errors в диапазоне 0..n, maxErr от 0 до 1. При n <= 0 верни false.\nПример\nReleaseOK(100, 2, 120, 200, 0.05) → true\nReleaseOK(100, 6, 120, 200, 0.05) → false",
        "ReleaseOK(n, errors, p95, limitMs int, maxErr float64) bool",
        """if n<=0 { return false }
    return p95<limitMs && float64(errors)/float64(n)<=maxErr""",
        """    for _,c:=range []struct{n,e,p95,lim int; max float64; w bool}{
        {100,2,120,200,0.05,true},{100,6,120,200,0.05,false},
        {100,0,200,200,0.05,false},{0,0,10,100,0.1,false},
        {10,1,99,100,0.1,true},
    } {
        if got:=ReleaseOK(c.n,c.e,c.p95,c.lim,c.max); got!=c.w {t.Fatalf("%+v: %v",c,got)}
    }""")

variant(71, "entry", "Допустимый идентификатор трассы",
        "Trace-идентификатор состоит ровно из 32 шестнадцатеричных символов в нижнем регистре (0-9, a-f). Пустая строка и верхний регистр недопустимы. Верни true для корректного идентификатора.\nПример\nValidTraceID(\"0123456789abcdef0123456789abcdef\") → true\nValidTraceID(\"ABCD\") → false",
        "ValidTraceID(id string) bool",
        """if len(id)!=32 { return false }
    for i:=0;i<len(id);i++ {
        c:=id[i]
        if !((c>='0'&&c<='9')||(c>='a'&&c<='f')) { return false }
    }
    return true""",
        """    good:=strings.Repeat("a1",16)
    if !ValidTraceID(good) {t.Fatal("good")}
    for _,bad:=range []string{"","abc",strings.Repeat("A",32),strings.Repeat("g",32),strings.Repeat("a",31)} {
        if ValidTraceID(bad) {t.Fatal("bad",bad)}
    }""",
        test_imports='\n    "strings"')

variant(71, "exam", "Признак результата кеша",
        "Верни строку hit, если found=true, и miss в противном случае. Пустая или другая строка недопустима.\nПример\nCacheResult(true) → hit\nCacheResult(false) → miss",
        "CacheResult(found bool) string",
        'if found { return "hit" }\n    return "miss"',
        """    if CacheResult(true)!="hit" || CacheResult(false)!="miss" {t.Fatal("неверный результат")}""")
