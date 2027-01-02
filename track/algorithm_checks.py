"""Small independent oracles for the algorithm assessments, emitted into Go tests."""

ARRAY = """
        values:=make([]int,i%18)
        for j:=range values {values[j]=rng.Intn(13)-6}
        before:=append([]int{},values...)
"""
UNCHANGED = '        check("исходный срез",values,before)\n'

TREE = """
        root:=&TNode{V:a}
        pending:=[]*TNode{root}
        depths:=[]int{1}
        leaves,best:=0,100
        for j:=0;j<len(pending);j++ {
            v:=pending[j]
            for _,link:=range []**TNode{&v.L,&v.R} {
                if len(pending)<32 && rng.Intn(3)!=0 {
                    *link=&TNode{V:rng.Intn(3)}
                    pending=append(pending,*link)
                    depths=append(depths,depths[j]+1)
                }
            }
            if v.L==nil && v.R==nil {
                leaves++
                if depths[j]<best {best=depths[j]}
            }
        }
"""

# All-pairs distances give an independent reference for BFS and Dijkstra.
GRAPH = """
        n:=1+rng.Intn(8)
        const inf=10000
        d:=make([][]int,n)
        for u:=range d {
            d[u]=make([]int,n)
            for v:=range d[u] {if u!=v {d[u][v]=inf}}
        }
        GRAPH_DATA
        for k:=range d {
            for u:=range d {for v:=range d {
                if cost:=d[u][k]+d[k][v]; cost<d[u][v] {d[u][v]=cost}
            }}
        }
"""
DIRECTED = GRAPH.replace("GRAPH_DATA","""
        g:=make([][]int,n)
        for u:=range g {for v:=n-1;v>=0;v-- {
            if rng.Intn(4)==0 {
                g[u]=append(g[u],v)
                if u!=v {d[u][v]=1}
            }
        }}
""")

LIST = """
        build:=func(size int) []*ListNode {
            nodes:=make([]*ListNode,size)
            value:=-5
            for j:=range nodes {
                value+=rng.Intn(3)
                nodes[j]=&ListNode{Val:value}
                if j>0 {nodes[j-1].Next=nodes[j]}
            }
            return nodes
        }
        head:=func(nodes []*ListNode)*ListNode {
            if len(nodes)==0 {return nil}
            return nodes[0]
        }
        verify:=func(want []*ListNode, run func()*ListNode){
            t.Helper()
            original:=make([]int,len(want))
            for j,node:=range want {original[j]=node.Val}
            cur:=run()
            for j,node:=range want {
                if cur!=node {t.Fatalf("Случай %d, позиция %d: нужен исходный узел со значением %d. Проверь порядок и ссылки",i,j,original[j])}
                check(j,cur.Val,original[j])
                cur=cur.Next
            }
            if cur!=nil {t.Fatalf("Случай %d: после %d узлов нужен nil. Возможен цикл",i,len(want))}
        }
"""

CASES = {
    "42-entry": ("Два максимума и повторные значения", ARRAY + """
        order:=append([]int{},values...)
        forgeSlices.Sort(order)
        x,y,ok:=TopTwo(values)
        n:=len(order)
        var first,second int
        if n>=2 {first,second=order[n-1],order[n-2]}
        check(before,ok,n>=2)
        check(before,[2]int{x,y},[2]int{first,second})
""" + UNCHANGED),
    "42-exam": ("Покупка до продажи", ARRAY + """
        profit:=0
        for j:=range values {
            values[j]+=10
            for k:=0;k<j;k++ {profit=max(profit,values[j]-values[k])}
        }
        check(values,BestGain(values),profit)
        _=before
"""),
    "43-entry": ("Пересечение без повторов", ARRAY + """
        other:=make([]int,rng.Intn(20))
        for j:=range other {other[j]=rng.Intn(13)-6}
        saved:=append([]int{},other...)
        count:=0
        for v:=-6;v<=6;v++ {
            if forgeSlices.Contains(values,v) && forgeSlices.Contains(other,v) {count++}
        }
        check([][]int{before,saved},CommonCount(values,other),count)
        check("второй срез",other,saved)
""" + UNCHANGED),
    "43-exam": ("Первое одиночное значение", ARRAY + """
        want:=-1
        for j,v:=range values {
            count:=0
            for _,x:=range values {if x==v {count++}}
            if count==1 {want=j;break}
        }
        check(before,FirstSingle(values),want)
""" + UNCHANGED),
    "44-entry": ("Все пары различных позиций", ARRAY + """
        forgeSlices.Sort(values)
        goal:=rng.Intn(17)-8
        pairs:=0
        for j:=range values {for k:=0;k<j;k++ {
            if values[j]+values[k]==goal {pairs++}
        }}
        check([]any{values,goal},PairCount(values,goal),pairs)
        _=before
"""),
    "44-exam": ("Не более одного нуля", """
        raw:=make([]byte,i%24)
        for j:=range raw {raw[j]='0'+byte(rng.Intn(2))}
        best:=0
        for left:=range raw {
            zeros:=0
            for right:=left;right<len(raw);right++ {
                if raw[right]=='0' {zeros++}
                if zeros<=1 {best=max(best,right-left+1)}
            }
        }
        check(string(raw),LongestOnes(string(raw)),best)
"""),
    "45-entry": ("Повторное удаление и Unicode", """
        chars:=[]rune("aя界🙂")
        buf:=make([]rune,i%25)
        for j:=range buf {buf[j]=chars[rng.Intn(len(chars))]}
        input:=string(buf)
        for j:=1;j<len(buf); {
            if buf[j-1]==buf[j] {buf=append(buf[:j-1],buf[j+1:]...);j=1} else {j++}
        }
        check(input,Collapse(input),string(buf))
"""),
    "45-exam": ("Ближайшее строго большее", ARRAY + """
        want:=make([]int,len(values))
        for j,v:=range values {
            for k:=j+1;k<len(values);k++ {
                if values[k]>v {want[j]=k-j;break}
            }
        }
        got:=Warmer(values)
        check(before,len(got),len(want))
        if len(got)>0 {check(before,got,want)}
"""),
    "46-entry": ("Сохранение исходных узлов", LIST + """
        nodes:=build(1+i%13)
        n:=1+rng.Intn(len(nodes))
        j:=len(nodes)-n
        want:=append([]*ListNode{},nodes[:j]...)
        want=append(want,nodes[j+1:]...)
        verify(want,func()*ListNode{return RemoveNth(head(nodes),n)})
"""),
    "46-exam": ("Устойчивое слияние по адресам", LIST + """
        left,right:=build(i%9),build(rng.Intn(10))
        want:=append(append([]*ListNode{},left...),right...)
        forgeSlices.SortStableFunc(want,func(x,y *ListNode)int{return x.Val-y.Val})
        verify(want,func()*ListNode{return MergeLists(head(left),head(right))})
"""),
    "47-entry": ("Верхняя граница серии", ARRAY + """
        forgeSlices.Sort(values)
        copy(before,values)
        x:=rng.Intn(17)-8
        want:=0
        for _,v:=range values {if v<=x {want++}}
        check([]any{before,x},UpperBound(values,x),want)
""" + UNCHANGED),
    "47-exam": ("Ранг с повторами", ARRAY + """
        if len(values)==0 {continue}
        k:=1+rng.Intn(len(values))
        got:=Kth(values,k)
        less,equal:=0,0
        for _,v:=range before {
            if v<got {less++}
            if v==got {equal++}
        }
        if less>=k || less+equal<k {t.Fatalf("Для %v ранг %d не соответствует %d",before,k,got)}
""" + UNCHANGED),
    "48-entry": ("Листья несимметричных деревьев", TREE + """
        check(i,Leaves(root),leaves)
"""),
    "48-exam": ("Глубина до настоящего листа", TREE + """
        check(i,MinDepth(root),best)
"""),
    "49-entry": ("Достижимость в циклическом графе", DIRECTED + """
        u,v:=rng.Intn(n),rng.Intn(n)
        check([]any{g,u,v},Reachable(g,u,v),d[u][v]!=inf)
"""),
    "49-exam": ("Равные расстояния и порядок обхода", DIRECTED + """
        start:=rng.Intn(n)
        best,longest:=0,-1
        for v,dist:=range d[start] {
            if dist!=inf && dist>longest {best,longest=v,dist}
        }
        check([]any{g,start},Farthest(g,start),best)
"""),
    "50-entry": ("Покрытие целочисленных участков", """
        raw:=make([][2]int,i%15)
        var used [20]bool
        for j:=range raw {
            x,y:=rng.Intn(21),rng.Intn(21)
            raw[j]=[2]int{x-10,y-10}
            for k:=x;k<y;k++ {used[k]=true}
        }
        original:=append([][2]int{},raw...)
        var want [][2]int
        for j:=0;j<len(used); {
            if !used[j] {j++; continue}
            start:=j
            for j<len(used) && used[j] {j++}
            want=append(want,[2]int{start-10,j-10})
        }
        got:=MergeIntervals(raw)
        if !forgeSlices.Equal(got,want) {t.Fatalf("%v: получено %v, нужно %v",original,got,want)}
        check("исходные интервалы",raw,original)
"""),
    "50-exam": ("Нулевые веса и параллельные рёбра", GRAPH.replace("GRAPH_DATA","""
        g:=make([][][2]int,n)
        for j:=0;j<2*n;j++ {
            u,v,w:=rng.Intn(n),rng.Intn(n),rng.Intn(8)
            g[u]=append(g[u],[2]int{v,w})
            d[u][v]=min(d[u][v],w)
        }
""") + """
        start:=rng.Intn(n)
        want:=d[start]
        for j,v:=range want {if v==inf {want[j]=-1}}
        check([]any{g,start},MinTimes(g,start),want)
"""),
    "51-entry": ("Наборы монет без учёта перестановок", """
        coins:=make([]int,i%8)
        var denominations []int
        for j:=range coins {
            coins[j]=1+rng.Intn(7)
            if !forgeSlices.Contains(denominations,coins[j]) {denominations=append(denominations,coins[j])}
        }
        var count func(int,int) int
        count=func(j,left int)int{
            if left==0 {return 1}
            if j==len(denominations) {return 0}
            total:=0
            for v:=left;v>=0;v-=denominations[j] {total+=count(j+1,v)}
            return total
        }
        target:=rng.Intn(18)
        check([]any{coins,target},ChangeWays(coins,target),count(0,target))
"""),
    "51-exam": ("Строго возрастающий отрезок", ARRAY + """
        best:=0
        for j:=range values {
            k:=j+1
            for k<len(values) && values[k]>values[k-1] {k++}
            best=max(best,k-j)
        }
        check(before,IncreasingRun(values),best)
""" + UNCHANGED),
    "130-entry": ("Отрицательные и большие координаты", """
        x,y,u,v:=rng.Intn(16),rng.Intn(16),rng.Intn(16),rng.Intn(16)
        var want int64
        for j:=x;j<y;j++ {if u<=j && j<v {want++}}
        base:=int64(-8)
        if i%2==0 {base=1<<40}
        ends:=[4]int64{base+int64(x),base+int64(y),base+int64(u),base+int64(v)}
        check(ends,Overlap(ends[0],ends[1],ends[2],ends[3]),want)
"""),
    "130-exam": ("Простой на краях окна", """
        start:=int64(rng.Intn(20)-10)
        end:=start+int64(1+rng.Intn(17))
        busy:=make([][2]int64,i%12)
        for j:=range busy {busy[j]=[2]int64{int64(rng.Intn(36)-15),int64(rng.Intn(36)-15)}}
        var run,best int64
        for tick:=start;tick<end;tick++ {
            run++
            for _,b:=range busy {if b[0]<=tick && tick<b[1] {run=0;break}}
            best=max(best,run)
        }
        check([]any{start,end,busy},LongestIdle(start,end,busy),best)
"""),
    "131-entry": ("Суммы блоков и независимость копии", """
        n:=1+rng.Intn(20)
        raw:=make([]int64,n+1)
        for j:=1;j<=n;j++ {raw[j]=int64(rng.Intn(17)-8)}
        build:=func() []int64 {
            tree:=make([]int64,n+1)
            for j:=1;j<=n;j++ {
                width:=1
                for j%(2*width)==0 {width*=2}
                for k:=j-width+1;k<=j;k++ {tree[j]+=raw[k]}
            }
            return tree
        }
        tree:=build()
        original:=build()
        pos:=rng.Intn(n+2)
        delta:=int64(a)-150
        if pos>=1 && pos<=n {raw[pos]+=delta}
        got:=Add(tree,n,pos,delta)
        check([]any{original,pos,delta},got,build())
        got[1]++
        check("независимость копии",tree,original)
"""),
    "131-exam": ("Пересекающиеся прибавления и отмены", """
        n:=1+rng.Intn(17)
        raw:=make([]int64,n)
        ops:=make([][3]int64,i%12)
        for j:=range ops {
            x,y:=rng.Intn(n),rng.Intn(n)
            value:=int64(rng.Intn(31)-15)
            if j==0 {x,y,value=0,n-1,1<<34}
            ops[j]=[3]int64{int64(x),int64(y),value}
            for k:=x;k<=y;k++ {raw[k]+=value}
        }
        var total int64
        for _,v:=range raw {total+=v}
        check([]any{n,ops},RangeTotal(n,ops),total)
"""),
    "132-entry": ("Несколько складов в разных компонентах", GRAPH.replace("GRAPH_DATA","""
        g:=make([][]int,n)
        for u:=range g {for v:=0;v<u;v++ {
            if rng.Intn(4)==0 {
                g[u]=append(g[u],v)
                g[v]=append(g[v],u)
                d[u][v],d[v][u]=1,1
            }
        }}
""") + """
        sources:=make([]int,i%5)
        for j:=range sources {sources[j]=rng.Intn(n)}
        want:=make([]int,n)
        for j:=range want {
            dist:=inf
            for _,src:=range sources {dist=min(dist,d[src][j])}
            if dist==inf {dist=-1}
            want[j]=dist
        }
        check([]any{g,sources},DistanceTo(g,sources),want)
"""),
    "132-exam": ("Порядок соседей при равных путях", DIRECTED + """
        sources:=make([]int,i%4)
        for j:=range sources {sources[j]=rng.Intn(n)}
        start:=rng.Intn(n)
        want:=[]int{start}
        for v:=start; ; {
            best:=inf
            for _,src:=range sources {best=min(best,d[v][src])}
            if best==inf {want=nil;break}
            if best==0 {break}
            // Among neighbours which preserve a shortest path take the first.
            next:=-1
            for _,u:=range g[v] {
                for _,src:=range sources {if d[u][src]==best-1 {next=u;break}}
                if next>=0 {break}
            }
            if next<0 {t.Fatal("Нет перехода по матрице расстояний")}
            want=append(want,next)
            v=next
        }
        check([]any{g,sources,start},Route(g,sources,start),want)
"""),
    "133-entry": ("Все совместимые подмножества броней", """
        slots:=make([][2]int,i%10)
        for j:=range slots {slots[j]=[2]int{rng.Intn(14)-9,rng.Intn(14)-9}}
        original:=append([][2]int{},slots...)
        best:=0
        subsets:
        for mask:=0;mask<1<<len(slots);mask++ {
            count:=0
            for j,b:=range slots {
                if mask&(1<<j)==0 {continue}
                if b[0]>=b[1] {continue subsets}
                for k,prev:=range slots[:j] {
                    if mask&(1<<k)!=0 && prev[0]<b[1] && b[0]<prev[1] {continue subsets}
                }
                count++
            }
            best=max(best,count)
        }
        check(original,MaxBookings(slots),best)
        check("исходные брони",slots,original)
"""),
    "133-exam": ("Выручка всех допустимых расписаний", """
        n:=1+rng.Intn(9)
        bookings:=make([][3]int,i%10)
        for j:=range bookings {
            x,y:=rng.Intn(n),rng.Intn(n)
            bookings[j]=[3]int{min(x,y),max(x,y)+1,rng.Intn(60)}
        }
        best:=0
        subsets:
        for mask:=0;mask<1<<len(bookings);mask++ {
            used:=make([]bool,n)
            total:=0
            for j,b:=range bookings {
                if mask&(1<<j)==0 {continue}
                for k:=b[0];k<b[1];k++ {
                    if used[k] {continue subsets}
                    used[k]=true
                }
                total+=b[2]
            }
            best=max(best,total)
        }
        check([]any{n,bookings},BestRevenue(n,bookings),best)
"""),
}
