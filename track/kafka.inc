ctx,cancel:=context.WithTimeout(context.Background(),25*time.Second);defer cancel()
topic:=fmt.Sprintf("orders-%d",time.Now().UnixNano())
client:=func(opts ...kgo.Opt)*kgo.Client{
 base:=[]kgo.Opt{kgo.SeedBrokers("127.0.0.1:9092"),kgo.AllowAutoTopicCreation(),kgo.ProducerBatchCompression(kgo.NoCompression()),kgo.FetchMaxWait(100*time.Millisecond)}
 c,e:=kgo.NewClient(append(base,opts...)...);if e!=nil{t.Fatal(e)};t.Cleanup(c.Close);return c
}
producer:=client()
if e:=producer.Ping(ctx);e!=nil{t.Fatal("Нет ответа от Kafka",e)}
put:=func(id,v string)*kgo.Record{r:=&kgo.Record{Topic:topic,Key:[]byte(id),Value:[]byte(v)};if e:=producer.ProduceSync(ctx,r).FirstErr();e!=nil{t.Fatal(e)};return r}
reader:=func(offset int64)*kgo.Client{return client(kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{topic:{0:kgo.NewOffset().At(offset)}}))}
take:=func(c *kgo.Client)*kgo.Record{
 f:=c.PollRecords(ctx,1);if e:=f.Err();e!=nil{t.Fatal("Не прочитана запись",e)};if len(f.Records())!=1{t.Fatal("Ожидалась запись Kafka")};return f.Records()[0]
}
_,_,_=put,reader,take
