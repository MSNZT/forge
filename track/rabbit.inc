conn,e:=amqp.Dial("amqp://guest:guest@127.0.0.1:5672/")
if e!=nil{t.Fatal("Ошибка подключения к RabbitMQ",e)}
defer conn.Close()
newChannel:=func()*amqp.Channel{c,e:=conn.Channel();if e!=nil{t.Fatal(e)};return c}
ch:=newChannel()
q:=fmt.Sprintf("work-%d",time.Now().UnixNano())
declare:=func(name string,args amqp.Table){
 if _,e:=ch.QueueDeclare(name,false,false,false,false,args);e!=nil{t.Fatal(e)}
}
send:=func(exchange,key,body string){
 if e:=ch.Publish(exchange,key,false,false,amqp.Publishing{Body:[]byte(body),MessageId:body});e!=nil{t.Fatal(e)}
}
get:=func(c *amqp.Channel,name string)amqp.Delivery{
 until:=time.Now().Add(3*time.Second)
 for time.Now().Before(until){d,ok,e:=c.Get(name,false);if e!=nil{t.Fatal(e)};if ok{return d};time.Sleep(25*time.Millisecond)}
 t.Fatal("Пустая очередь "+name);return amqp.Delivery{}
}
empty:=func(name string){_,ok,e:=ch.Get(name,true);if ok||e!=nil{t.Fatal("В очереди остались задания либо канал закрыт",e)}}
_,_,_,_,_=q,declare,send,get,empty
