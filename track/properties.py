"""Additional reproducible contracts assembled alongside hand-written examples."""

from .algorithm_checks import CASES as ALGORITHM_CASES
from .broker_checks import CASES as BROKER_CASES, additional_test

CASES = {
    **ALGORITHM_CASES,
    **BROKER_CASES,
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

# These Go variants already import reflect via assessment.variant.
CASES.update({
    "69-entry": ("Ограничение числа исполнителей", """
        cpus:=1+rng.Intn(32)
        requests:=[]int{-a-1,0,1,cpus-1,cpus,cpus+1,a}
        for _,n:=range requests {
            want:=cpus
            if n>0 && n<cpus {want=n}
            check([]int{n,cpus},ClampProcs(n,cpus),want)
        }
    """),
    "69-exam": ("Граница кучи и округление", """
        live:=rng.Intn(1<<30)
        if i<4 {live=[]int{0,1,101,1<<30}[i]}
        for _,pct:=range []int{-a,0,1,99,100,1000,1001,a} {
            p:=max(0,min(1000,pct))
            want:=live+(live/100)*p+(live%100)*p/100
            check([]int{live,pct},HeapGoal(live,pct),want)
        }
    """),
    "85-entry": ("Бюджет на границе", """
        total:=rng.Intn(60001)
        spent:=rng.Intn(total+1)
        for _,reserve:=range []int{a,total-spent,min(total-spent+1,60000),60000} {
            check([]int{total,spent,reserve},BudgetLeft(total,spent,reserve),max(0,total-spent-reserve))
        }
    """),
    "86-exam": ("Снимок без захвата слота", """
        capacity:=1+rng.Intn(24)
        busy:=i%(capacity+1)
        slots:=make(chan struct{},capacity)
        for j:=0;j<busy;j++ {slots<-struct{}{}}
        n,ok:=FreeSlots(slots)
        check([]int{capacity,busy},n,capacity-busy)
        check("доступность",ok,busy<capacity)
        check("занято после вызова",len(slots),busy)
    """),
    "93-entry": ("Границы сетевой длины", """
        size:=rng.Intn(1400)
        if i<7 {size=[]int{0,1,255,256,1024,1025,65535}[i]}
        raw:=[]byte{byte(size>>8),byte(size),byte(a)}
        original:=append([]byte(nil),raw...)
        n,ok:=FrameSize(raw)
        valid:=size>=1 && size<=1024
        check(size,ok,valid)
        if !valid {size=0}
        check(original,n,size)
        check("сохранность заголовка",raw,original)
    """),
    "93-exam": ("Полный кадр, обрыв и следующий кадр", """
        n:=1+rng.Intn(1024)
        if i<5 {n=[]int{1,255,256,1024,1025}[i]}
        body:=make([]byte,n)
        rng.Read(body)
        packet:=append([]byte{byte(n>>8),byte(n)},body...)
        tail:=[]byte{0,1,byte(a)}
        for _,limit:=range []int{0,1,2,len(packet)-1,len(packet),len(packet)+3} {
            raw:=append(append([]byte{},packet...),tail...)[:limit]
            snapshot:=string(raw)
            got,rest,ok:=TakeFrame(raw)
            check("исходный буфер изменён",string(raw)==snapshot,true)
            input:=[]int{n,limit}
            valid:=n<=1024 && limit>=len(packet)
            check(input,ok,valid)
            if !valid {
                check(input,got,"")
                check(input,rest,[]byte(nil))
                continue
            }
            if got!=string(body) {t.Fatalf("Длина %d: тело кадра изменено",n)}
            check(input,string(rest),snapshot[2+n:])
        }
    """),
    "121-entry": ("Младший байт и старший байт", """
        expected:=rng.Intn(65536)
        if i<4 {expected=[]int{0,255,256,65535}[i]}
        data:=[]byte{byte(expected),byte(expected>>8),byte(a)}
        before:=string(data)
        got,ok:=Little(data)
        check(expected,ok,true)
        check(expected,got,uint16(expected))
        check("вход",string(data),before)
    """),
    "121-exam": ("Общий байт и касание границ", """
        x,y:=rng.Intn(20),rng.Intn(20)
        n,m:=rng.Intn(12),rng.Intn(12)
        shared:=false
        for j:=x;j<x+n;j++ { if j>=y && j<y+m {shared=true} }
        for _,base:=range []uint64{0,1<<63,^uint64(0)-32} {
            u,v:=base+uint64(x),base+uint64(y)
            check([]uint64{u,uint64(n),v,uint64(m)},Overlap(u,uint64(n),v,uint64(m)),shared)
        }
    """),
    "123-entry": ("Чередование независимых замыканий", """
        start:=[]int{a,-a,a}
        add:=[]func(int)int{NewAdder(a),NewAdder(-a),NewAdder(a)}
        for j:=0;j<12;j++ {
            k,d:=rng.Intn(3),rng.Intn(201)-100
            start[k]+=d
            check([]int{i,j,k,d},add[k](d),start[k])
        }
    """),
    "123-exam": ("Буфер с резервом и без него", """
        n:=i%19
        data:=make([]byte,n,n+i%3)
        rng.Read(data)
        before:=string(data)
        flag:=byte(a%2)
        got:=AppendFlag(data,flag==1)
        check(i,string(got),before+string([]byte{flag}))
        check("префикс",string(data),before)
    """),
    "124-entry": ("Пустое окно и собственная память", """
        src:=make([]byte,i%17)
        rng.Read(src)
        before:=string(src)
        for _,n:=range []int{-1,0,len(src)/2,len(src),len(src)+1} {
            got:=CopyPrefix(src,n)
            if n<0 || n>len(src) {check(n,got,[]byte(nil));continue}
            check(n,got!=nil,true)
            check(n,string(got),before[:n])
            for j:=range got {got[j]^=255}
            check("исходные байты",string(src),before)
        }
    """),
    "124-exam": ("Правки копии не меняют оригинал", """
        src,want:=map[string]int{},map[string]int{}
        for j:=0;j<i%15;j++ {
            k:=forgeNum.Itoa(j)
            src[k]=a-j
            want[k]=a-j
        }
        got:=CloneCounts(src)
        check(i,got,want)
        delete(got,"0")
        got["new"]=1
        check("исходные счётчики",src,want)
    """),
    "127-exam": ("Очистка в пределах исходной длины", """
        n:=i%20
        buf:=make([]int,n+1)
        buf[n]=77
        want:=make([]int,n+1)
        want[n]=77
        size:=0
        for j:=0;j<n;j++ {
            buf[j]=rng.Intn(5)-2
            if buf[j]!=0 {want[size]=buf[j];size++}
        }
        before:=append([]int(nil),buf[:n]...)
        got:=Compact(buf[:n])
        check(before,len(got),size)
        check(before,buf,want)
        if size>0 {check("общий массив",&got[0]==&buf[0],true)}
    """),
    "128-entry": ("Формат числа и префикс", """
        n:=rng.Int63()
        if i%2==0 {n = -n}
        if i<3 {n=[]int64{0,-1<<63,1<<63-1}[i]}
        prefix:=forgeNum.Itoa(a)+" "
        check(n,string(AppendSize([]byte(prefix),n)),prefix+"size="+forgeNum.FormatInt(n,10))
    """),
    "128-exam": ("Недопустимый ключ и непустой префикс", """
        prefix:=forgeNum.Itoa(a)+" "
        n:=rng.Int63()
        if i%2==0 {n = -n}
        for _,key:=range []string{"","x=","=y","a=b","bytes","размер"} {
            want:=prefix
            if key=="bytes" || key=="размер" {want+=key+"="+forgeNum.FormatInt(n,10)}
            check(key,string(AppendPair([]byte(prefix),key,n)),want)
        }
    """),
})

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
    source += additional_test(uid)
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
        if "forgeSlices." in code:
            imports += '\nimport forgeSlices "slices"'
        body=TEMPLATE.replace("TITLE",title).replace("BODY",code)
    else:
        return source
    return source.replace("package lab","package lab\n"+imports,1)+body
