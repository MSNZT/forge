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
    for _,e:=range events { cur+=e.d; if cur>best {best=cur} }
    return best""".replace("events","ev"),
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
        "После пакетной обработки записей с позициями от first до last включительно нужно сохранить следующий offset. Верни last+1. Если пакет пуст (last < first) верни first. Если first отрицателен, верни 0. Записи считаются успешно обработанными в порядке возрастания.\nПример\nNextOffset(10, 10) → 11\nNextOffset(4, 3) → 4\nNextOffset(-3, 2) → 3",
        "NextOffset(first, last int) int",
        """if first<0 { first=0 }
    if last<first { return first }
    return last+1""",
        """    for _,c:=range []struct{f,l,w int}{{10,10,11},{4,3,4},{-3,2,3},{-4,-1,0},{0,0,1},{7,8,9}} {
        if got:=NextOffset(c.f,c.l); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(64, "exam", "Повторная доставка ключей",
        "На вход приходят идентификаторы событий events в порядке доставки. Верни срез уникальных идентификаторов в порядке первого появления. Пустой вход даёт nil. Вход не меняй. Время линейное по числу событий.\nПример\n[\"a\",\"b\",\"a\",\"c\",\"b\"] → [\"a\",\"b\",\"c\"]",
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
        "В очереди ready сообщений, а обработчик забрал taken и ещё не подтвердил их. Верни размер доступной для новых доставок глубины с учётом неподтверждённых: ready - taken, но не меньше 0. Если ready или taken отрицательны, верни -1.\nПример\nAvailable(12, 4) → 8\nAvailable(3, 5) → 0",
        "Available(ready, taken int) int",
        """if ready<0 || taken<0 { return -1 }
    left:=ready-taken
    if left<0 { left=0 }
    return left""",
        """    for _,c:=range []struct{r,t,w int}{{12,4,8},{3,5,0},{0,0,0},{-1,2,-1},{4,-2,-1}} {
        if got:=Available(c.r,c.t); got!=c.w {t.Fatalf("%+v: %d",c,got)}
    }""")

variant(65, "exam", "Проверка маршрута",
        "Маршрут состоит из сегментов, разделённых точкой, например billing.paid.vip. Верни true, если все сегменты непусты и каждый состоит только из строчных латинских букв, цифр или дефиса. Пустая строка и двойная точка запрещены. Верхний регистр недопустим.\nПример\nValidRoute(\"billing.paid\") → true\nValidRoute(\"billing..paid\") → false\nValidRoute(\"Billing.paid\") → false",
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
