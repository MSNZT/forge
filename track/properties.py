"""Additional reproducible contracts assembled alongside hand-written examples."""

CASES = {
    "76-add": ("Сумма заказа", """
        fee := rng.Intn(250)
        check([]int{a,fee}, Total(a,fee), a+fee)
    """),
    "76-left": ("Сохранение числа мест", """
        used := rng.Intn(a+1)
        check([]int{a,used}, Free(a,used), a-used)
    """),
    "76-seconds": ("Переход между минутами", """
        sec := rng.Intn(60)
        check([]int{a,sec}, Duration(a,sec), a*60+sec)
    """),
    "76-batch": ("Скидка на каждый билет", """
        discount,n := rng.Intn(a+1), rng.Intn(20)
        check([]int{a,discount,n}, Batch(a,discount,n), a*n-discount*n)
    """),
    "76-deposit": ("Одно удержание за заказ", """
        n := rng.Intn(12)
        repair := rng.Intn(n*a+1)
        check([]int{n,a,repair}, Refund(n,a,repair), n*a-repair)
    """),
    "76-clock": ("Обратный перевод времени", """
        s := rng.Intn(86400)
        m,r := Clock(s)
        check(s, [2]int{m,r}, [2]int{s/60,s%60})
    """),
    "77-limit": ("Включённые границы", """
        limit := a-3
        for _,n := range []int{-1,0,1,limit-1,limit,limit+1} {
            check([]int{n,limit}, Allowed(n,limit), n>0 && n<=limit)
        }
    """),
    "77-label": ("Сохранение написания", """
        name := []string{"","Анна-Мария","李"," Ира ","А Б","0"}[i%6]
        want := "Гость"
        if name!="" {want="Клиент "+name}
        check(name,Label(name),want)
    """),
    "77-cap": ("Предел начисления", """
        n:=rng.Intn(1001)
        if i<40 {n=i}
        check(n,Bonus(n),min(50,2*n))
    """),
    "77-debit": ("Отказ сохраняет остаток", """
        for _,v:=range []int{-1,0,a/2,a,a+1}{
            b,ok:=Debit(a,v)
            want,allowed:=a,v>=0 && v<=a
            if allowed {want-=v}
            check([]int{a,v},[]any{b,ok},[]any{want,allowed})
        }
    """),
    "77-tariff": ("Нулевой тариф и неизвестный код", """
        name:=[]string{"basic","plus","BASIC"," plus","basic ","","trial","plus2"}[i%8]
        want,known:=map[string]int{"basic":90,"plus":0}[name]
        got,ok:=Tariff(name)
        check(name,[]any{got,ok},[]any{want,known})
    """),
    "78-head": ("Нулевой номер и отсутствие доставки", """
        ids:=make([]int,i%9)
        for k:=range ids {ids[k]=rng.Intn(5)}
        want:=0
        if len(ids)>0 {want=ids[0]}
        n,ok:=First(ids)
        check(ids,[]any{n,ok},[]any{want,len(ids)>0})
    """),
    "78-count": ("Ожидание ровно на границе", """
        limit:=rng.Intn(30)+1
        values:=make([]int,i%15)
        want:=0
        for k:=range values {
            values[k]=limit+rng.Intn(3)-1
            if values[k]>limit {want++}
        }
        check([]any{values,limit},Late(values,limit),want)
    """),
    "78-index": ("Первое совпадение среди повторов", """
        ids:=make([]int,i%15)
        target,want:=rng.Intn(6),-1
        for k:=len(ids)-1;k>=0;k-- {
            ids[k]=rng.Intn(5)
            if ids[k]==target {want=k}
        }
        check([]any{ids,target},Find(ids,target),want)
    """),
    "78-streak": ("Серия в начале, середине и конце", """
        xs:=make([]bool,i%16)
        for j:=range xs {xs[j]=rng.Intn(3)!=0}
        want:=0
        for j:=range xs {
            k:=j
            for k<len(xs) && xs[k] {k++}
            if k-j>want {want=k-j}
        }
        check(xs,LongestFailure(xs),want)
    """),
}

for key, name, fn, step in [
    ("78-filter","Порядок и независимость результата","Queue","if v>0 {want=append(want,v)}"),
    ("78-running","Баланс после каждой операции","Balances","sum+=v; want=append(want,sum)"),
]:
    CASES[key]=(name,"""
        src:=make([]int,i%16)
        want:=[]int{}
        sum:=0
        _=sum
        for k:=range src {
            v:=rng.Intn(9)-4
            src[k]=v
            STEP
        }
        input:=append([]int{},src...)
        got:=FN(input)
        check(src,got,want)
        check("вход после вызова",input,src)
        for k:=range got {got[k]+=101}
        check("вход после изменения результата",input,src)
    """.replace("STEP",step).replace("FN",fn))

BRACKETS = """
func TestPrefixes(t *testing.T) {
    t.Run("Все строки длиной до 12",func(t *testing.T){
        for n:=0;n<=12;n++ {
            for mask:=0;mask<1<<n;mask++ {
                buf:=make([]byte,n)
                for k:=range buf {
                    buf[k]="()"[(mask>>k)&1]
                }
                original:=string(buf)
                // Independently remove adjacent matching pairs.
                rest:=original
                for {
                    next:=forgeStrings.ReplaceAll(rest,"()","")
                    if next==rest {break}
                    rest=next
                }
                if got:=Valid(original);got!=(rest==""){
                    t.Fatalf("Valid(%q) → %v, ожидалось %v. Остаток после удаления пар: %q",original,got,rest=="",rest)
                }
            }
        }
    })
}
"""

TEMPLATE = """
func TestAdditionalInputs(t *testing.T) {
    seed:=forgeTime.Now().UnixNano()
    if raw:=forgeOS.Getenv("FORGE_SEED");raw!="" {
        var err error
        seed,err=forgeNum.ParseInt(raw,10,64)
        if err!=nil {t.Fatal("FORGE_SEED должен быть целым числом")}
    }
    t.Run("TITLE",func(t *testing.T){
        t.Logf("Повторить: FORGE_SEED=%d go test -count=1 solution.go contract_test.go",seed)
        rng:=forgeRand.New(forgeRand.NewSource(seed))
        check:=func(input,got,want any){
            t.Helper()
            if !reflect.DeepEqual(got,want) {
                t.Fatalf("Вход %#v. Получено %#v, ожидалось %#v",input,got,want)
            }
        }
        for i:=0;i<96;i++ {
            a:=rng.Intn(500)
            if i<4 {a=i}
            _=a
            BODY
        }
    })
}
"""

def extend(uid, source):
    if uid == "45-balance":
        imports, body = 'import forgeStrings "strings"', BRACKETS
    elif uid in CASES:
        title, code = CASES[uid]
        imports = '''import (
    forgeRand "math/rand"
    forgeOS "os"
    forgeNum "strconv"
    forgeTime "time"
)'''
        body=TEMPLATE.replace("TITLE",title).replace("BODY",code)
    else:
        return source
    return source.replace("package lab","package lab\n"+imports,1)+body
