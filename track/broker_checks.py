"""Extra Go contracts, using the same real broker fixtures as the exercises."""

from pathlib import Path

CASES = {
    "64-entry": ("Начало и конец пакета", """
        first := a - 150
        last := first + rng.Intn(19) - 6
        check([]int{first,last}, NextOffset(first,last), max(0, first, last+1))
    """),
    "64-exam": ("Порядок первого появления", """
        var src, want []string
        pool := []string{"","42","042","A","a","платёж","a.b","a b"}
        for j:=0; j<i%29; j++ {
            id:=pool[rng.Intn(len(pool))]
            src=append(src,id)
            if !forgeSlices.Contains(want,id) {want=append(want,id)}
        }
        if i%29==0 {src=[]string{}}
        before:=forgeSlices.Clone(src)
        check(before,UniqueEvents(src),want)
        check("Исходные события",src,before)
    """),
    "65-entry": ("Сколько сообщений осталось до новых публикаций", """
        ready,taken:=a,rng.Intn(520)
        if i%9==0 {ready=-1-a}
        if i%7==0 {taken=-1-taken}
        want:=max(ready-taken,0)
        if ready<0 || taken<0 {want=-1}
        check([]int{ready,taken},Available(ready,taken),want)
    """),
    "65-exam": ("Граница сегмента ключа маршрутизации", """
        route:="pay-"+forgeNum.Itoa(a)+".v2"
        bad:=[]string{".","..","_","A"," ","#","*","я","/"}
        check(route,ValidRoute(route),true)
        pos:=rng.Intn(len(route)+1)
        mark:=bad[i%len(bad)]
        broken:=route[:pos]+mark+route[pos:]
        if mark=="." {broken=route+"."}
        check(broken,ValidRoute(broken),false)
    """),
    "66-entry": ("Уже отправленные события и повторы", """
        flags:=make([]bool,i)
        sent:=0
        for j:=range flags {
            flags[j]=rng.Intn(4)!=0
            if flags[j]{sent++}
        }
        before:=forgeSlices.Clone(flags)
        check(before,Pending(flags),len(flags)-sent)
        check("Исходные флаги",flags,before)
    """),
}

KAFKA = {
    "64-write": """
    key := topic + "-id"
    body := "строка 1\\nстрока 2"
    offset, err := Publish(ctx,producer,topic,key,body)
    if err!=nil {t.Fatal(err)}
    tail:=put("next","marker")
    if offset!=0 || tail.Offset!=1 {t.Fatalf("Ожидалась ровно одна запись до маркера, offsets %d и %d",offset,tail.Offset)}
    rec:=take(reader(0))
    if string(rec.Key)!=key || string(rec.Value)!=body {t.Fatal("Сохрани ключ и все байты сообщения")}
    """,
    "64-batch": """
    states:=[]string{"paid","paid","cancelled","paid"}
    if err:=History(ctx,producer,topic,"007",states);err!=nil {t.Fatal(err)}
    if err:=History(ctx,producer,topic,"008",[]string{});err!=nil {t.Fatal(err)}
    tail:=put("end","stop")
    if tail.Offset!=4 {t.Fatalf("Повтор статуса тоже является событием. До маркера получено %d записей",tail.Offset)}
    c:=reader(0)
    for i,want:=range []string{"paid","paid","cancelled","paid"} {
        rec:=take(c)
        if string(rec.Key)!="007" || string(rec.Value)!=want {t.Fatalf("Запись %d: нужен ключ 007 и статус %q",i,want)}
    }
    """,
    "64-seek": """
    for _,v:=range []string{"x","y","","новая цена","tail"} {put("k",v)}
    for _,pos:=range []int64{3,2,3} {
        got,err:=ReadAt(ctx,"127.0.0.1:9092",topic,pos)
        want:="новая цена"
        if pos==2 {want=""}
        if err!=nil || got!=want {t.Fatalf("offset %d: ожидалось %q без ошибки, получено %q (%v)",pos,want,got,err)}
    }
    """,
    "64-filter": """
    put("100","не совпадает")
    put("10","")
    put("10","повтор")
    put("end","маркер")
    c:=reader(0)
    for _,want:=range []string{"","повтор"} {
        got,err:=Find(ctx,c,"10")
        if err!=nil || got!=want {t.Fatalf("Ключ 10: ожидалось %q, получено %q (%v)",want,got,err)}
    }
    if string(take(c).Key)!="end" {t.Fatal("Оставь следующую запись для клиента")}
    """,
    "64-group": """
    put("order","saved")
    put("order","failed")
    put("order","tail")
    failure:=errors.New("storage unavailable")
    for step,want:=range []string{"saved","failed","failed","tail"} {
        c:=client(kgo.ConsumerGroup(topic), kgo.ConsumeTopics(topic), kgo.DisableAutoCommit(), kgo.ConsumeResetOffset(kgo.NewOffset().AtStart()))
        calls:=0
        err:=Process(ctx,c,func(body []byte) error {
            calls++
            if string(body)!=want {t.Fatalf("Шаг %d: ожидалось %q, прочитано %q",step+1,want,body)}
            if step==1 {return failure}
            return nil
        })
        c.Close()
        if calls!=1 || (step==1 && !errors.Is(err,failure)) || (step!=1 && err!=nil) {
            t.Fatalf("Шаг %d: save вызван %d раз, ошибка %v",step+1,calls,err)
        }
    }
    """,
    "66-relay": """
    execSQL("TRUNCATE events RESTART IDENTITY; INSERT INTO events(order_id) VALUES(3),(6)")
    // Force the acknowledgement update to fail after Kafka has accepted the record.
    execSQL("ALTER TABLE events DROP CONSTRAINT IF EXISTS lab_block_sent; ALTER TABLE events ADD CONSTRAINT lab_block_sent CHECK (NOT sent)")
    defer db.Exec("ALTER TABLE events DROP CONSTRAINT IF EXISTS lab_block_sent")
    if err:=Relay(ctx,db,producer,topic,2);err==nil {t.Fatal("Верни ошибку записи sent из PostgreSQL")}
    var pending int
    if err:=db.QueryRow("SELECT count(*) FROM events WHERE NOT sent").Scan(&pending);err!=nil || pending!=2 {t.Fatal("Обе строки должны остаться в ожидании")}
    execSQL("ALTER TABLE events DROP CONSTRAINT lab_block_sent")
    for range 2 {
        if err:=Relay(ctx,db,producer,topic,2);err!=nil {t.Fatal(err)}
    }
    if tail:=put("end","stop"); tail.Offset!=2 {t.Fatalf("Ожидались первая публикация и один повтор, получено %d",tail.Offset)}
    c:=reader(0)
    for range 2 {
        rec:=take(c)
        if string(rec.Key)!="6" || string(rec.Value)!="2" {t.Fatal("В обоих сообщениях нужен ключ заказа 6 и ID события 2")}
    }
    var ok bool
    if err:=db.QueryRow("SELECT count(*)=2 AND bool_and(sent=(id=2)) FROM events").Scan(&ok);err!=nil || !ok {t.Fatal("Отметь только отправленное событие")}
    """,
    "66-replay": """
    execSQL("TRUNCATE requests; INSERT INTO requests VALUES ('kafka/seen',1),('outside',7); UPDATE stock SET qty=12 WHERE id=1")
    for _,v:=range []string{"seen","new","new","next"} {put("same-order",v)}
    c:=reader(0)
    if err:=Project(ctx,db,c,3);err!=nil {t.Fatal(err)}
    if string(take(c).Value)!="next" {t.Fatal("Дубликаты входят в count. Оставь четвёртую запись непрочитанной")}
    var ok bool
    if err:=db.QueryRow("SELECT qty=13 AND (SELECT count(*)=3 AND bool_and((key,amount) IN (('kafka/seen',1),('kafka/new',1),('outside',7))) FROM requests) FROM stock WHERE id=1").Scan(&ok);err!=nil || !ok {
        t.Fatal("Учитывай ранее сохранённый ID. Ключ заказа не заменяет ID события. Сохрани сторонние записи")
    }
    """,
}

RABBIT = {
    "65-durable": """
    if err:=Ensure(ch,q);err!=nil {t.Fatal(err)}
    send("",q,"already queued")
    if err:=Ensure(ch,q);err!=nil {t.Fatal(err)}
    d:=get(ch,q)
    if string(d.Body)!="already queued" {t.Fatal("Повторное объявление должно сохранить сообщение")}
    if err:=d.Ack(false);err!=nil {t.Fatal(err)}
    other:=q+".transient"
    declare(other,nil)
    if err:=Ensure(newChannel(),other);err==nil {t.Fatal("Сообщи об ошибке брокера при несовместимом durable")}
    """,
    "65-confirm": """
    declare(q,nil)
    ctx,cancel:=context.WithTimeout(context.Background(),4*time.Second)
    defer cancel()
    data:=[]byte{0,255,1,0}
    if !Send(ctx,ch,q,"receipt-19",data) {t.Fatal("Ожидалось подтверждение публикации")}
    d:=get(ch,q)
    if d.MessageId!="receipt-19" || !reflect.DeepEqual(d.Body,[]byte{0,255,1,0}) || d.DeliveryMode!=amqp.Persistent {
        t.Fatal("Проверь MessageId, двоичные данные и DeliveryMode")
    }
    if err:=d.Ack(false);err!=nil {t.Fatal(err)}
    empty(q)
    """,
    "65-routing": """
    declare(q,nil)
    ex:=q+".payments"
    if err:=Bind(ch,ex,q);err!=nil {t.Fatal(err)}
    for _,key:=range []string{"paid.eu","PAID","unpaid","paid","paid"} {send(ex,key,key)}
    for range 2 {
        d:=get(ch,q)
        if string(d.Body)!="paid" {t.Fatalf("direct требует точного совпадения. В очереди %q",d.Body)}
        if err:=d.Ack(false);err!=nil {t.Fatal(err)}
    }
    empty(q)
    if err:=Bind(newChannel(),ex,q+".absent");err==nil {t.Fatal("Верни ошибку привязки отсутствующей очереди")}
    """,
    "65-recover": """
    declare(q,nil)
    publish("receipt-19","body-7")
    first,next:=newChannel(),newChannel()
    id,err:=Recover(first,next,q)
    if err!=nil || id!="receipt-19" || !first.IsClosed() || next.IsClosed() {
        t.Fatalf("После повтора нужен MessageId, а не тело. Получено %q, ошибка %v",id,err)
    }
    if err:=next.Close();err!=nil {t.Fatal(err)}
    empty(q)
    """,
    "65-dlx": """
    dead:=q+".dead"
    declare(dead,nil)
    declare(q,amqp.Table{"x-dead-letter-exchange":"","x-dead-letter-routing-key":dead})
    send("",q,"pending")
    send("",q,"same")
    send("",q,"same")
    pending:=get(ch,q)
    for _,accept:=range []bool{false,true} {
        d:=get(ch,q)
        calls:=0
        err:=Settle(d,func(body []byte)bool{
            calls++
            if string(body)!="same" {t.Fatal("Передай valid тело текущего сообщения")}
            return accept
        })
        if err!=nil || calls!=1 {t.Fatalf("valid должен вызываться один раз. Вызовов %d, ошибка %v",calls,err)}
    }
    if err:=pending.Ack(false);err!=nil {t.Fatal(err)}
    // A multiple ack of a previous tag makes the next synchronous command fail.
    empty(q)
    rejected:=get(ch,dead)
    if string(rejected.Body)!="same" || rejected.Headers["x-death"]==nil {t.Fatal("В карантине должна быть одна отклонённая доставка")}
    if err:=rejected.Ack(false);err!=nil {t.Fatal(err)}
    empty(dead)
    """,
    "66-inbox": """
    execSQL("TRUNCATE requests; UPDATE stock SET qty=0 WHERE id=1")
    declare(q,nil)
    publish("purchase-18","payload")
    c:=newChannel()
    d:=get(c,q)
    called:=false
    err:=Apply(db,d,func()error{called=true;return nil})
    if err==nil || called {t.Fatal("При ошибке списания верни ошибку и не вызывай ack")}
    expectStock(1,0,0)
    if err:=c.Close();err!=nil {t.Fatal(err)}
    execSQL("UPDATE stock SET qty=3 WHERE id=1")
    for step,id:=range []string{"purchase-18","purchase-18","purchase-19"} {
        if step>0 {publish(id,"payload")}
        d:=get(ch,q)
        if step==0 && !d.Redelivered {t.Fatal("После отката нужна повторная доставка")}
        calls:=0
        err:=Apply(db,d,func()error{
            calls++
            want:=[]int{2,2,1}[step]
            expectStock(1,want,3-want)
            return d.Ack(false)
        })
        if err!=nil || calls!=1 {t.Fatalf("Шаг %d: ack вызван %d раз, ошибка %v",step+1,calls,err)}
    }
    empty(q)
    var valid bool
    if err:=db.QueryRow("SELECT count(*)=2 AND bool_and(key IN ('purchase-18','purchase-19')) FROM requests").Scan(&valid);err!=nil || !valid {
        t.Fatal("Ключом регистрации должен быть MessageId")
    }
    """,
    "66-retry": """
    execSQL("TRUNCATE requests; UPDATE stock SET qty=1 WHERE id=2")
    declare(q,nil)
    for _,id:=range []string{"sale-1","sale-1","sale-2"} {
        publish(id,"same payload")
        d:=get(ch,q)
        if d.MessageId!=id {t.Fatal("Дубликат нужно подтвердить даже при нулевом остатке")}
        if err:=Attempt(db,d);err!=nil {t.Fatal(err)}
        expectStock(2,0,1)
    }
    execSQL("UPDATE stock SET qty=1 WHERE id=2")
    again:=get(ch,q)
    if !again.Redelivered || again.MessageId!="sale-2" {t.Fatal("В очередь нужно вернуть только новую продажу при нехватке товара")}
    if err:=Attempt(db,again);err!=nil {t.Fatal(err)}
    expectStock(2,0,2)
    if err:=ch.Close();err!=nil {t.Fatal(err)}
    ch=newChannel()
    empty(q)
    """,
}

PUBLISH = """
    publish:=func(id,body string){
        t.Helper()
        if err:=ch.Publish("",q,false,false,amqp.Publishing{MessageId:id,Body:[]byte(body)});err!=nil {t.Fatal(err)}
        if _,err:=ch.QueueInspect(q);err!=nil {t.Fatal(err)}
    }
"""

DATABASE = """
    db,errDB:=sql.Open("postgres","sslmode=disable")
    if errDB!=nil {t.Fatal(errDB)}
    defer db.Close()
    execSQL:=func(query string){
        t.Helper()
        if _,err:=db.Exec(query);err!=nil {t.Fatal(err)}
    }
"""

STOCK = """
    expectStock:=func(product,qty,count int){
        t.Helper()
        var actual,keys int
        err:=db.QueryRow("SELECT qty,(SELECT count(*) FROM requests WHERE amount=1) FROM stock WHERE id=$1",product).Scan(&actual,&keys)
        if err!=nil || actual!=qty || keys!=count {
            t.Fatalf("Товар %d: ожидался остаток %d и регистраций %d. Получено %d и %d, ошибка %v",product,qty,count,actual,keys,err)
        }
    }
"""


def additional_test(uid):
    if uid not in KAFKA and uid not in RABBIT:
        return ""
    broker, cases = ("kafka", KAFKA) if uid in KAFKA else ("rabbit", RABBIT)
    fixture = Path(__file__).with_name(broker + ".inc").read_text()
    code = [fixture]
    if uid.startswith("66-"):
        code.append(DATABASE)
    if uid in {"65-recover", "66-inbox", "66-retry"}:
        code.append(PUBLISH)
    if uid in {"66-inbox", "66-retry"}:
        code.append(STOCK)
    code.append(cases[uid])
    return "\nfunc TestBrokerScenario(t *testing.T) {\n" + "".join(code) + "\n}\n"
