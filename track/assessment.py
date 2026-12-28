"""Go entry and exit problems. Reference code stays in the server task registry."""

bank = {}


def variant(lesson, phase, title, goal, signature, body, cases, types=""):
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
