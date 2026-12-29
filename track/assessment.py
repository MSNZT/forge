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
