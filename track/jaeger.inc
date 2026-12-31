ctx,cancel:=context.WithTimeout(context.Background(),8*time.Second);defer cancel()
exp,e:=otlptracehttp.New(ctx,otlptracehttp.WithEndpoint("127.0.0.1:4318"),otlptracehttp.WithInsecure())
if e!=nil{t.Fatal(e)}
p:=sdk.NewTracerProvider(sdk.WithSyncer(exp),sdk.WithSampler(sdk.AlwaysSample()),sdk.WithResource(resource.NewSchemaless(attribute.String("service.name","shop"))))
defer p.Shutdown(ctx)
tr:=p.Tracer("forge")
ctx,parent:=tr.Start(ctx,"checkout")
id:=parent.SpanContext().TraceID().String()
read:=func(minSpans int)[]map[string]any{
 parent.End()
 for i:=0;i<30;i++{
  res,err:=http.Get("http://127.0.0.1:16686/api/traces/"+id)
  if err!=nil{t.Fatal(err)}
  var doc struct{Data []struct{Spans []map[string]any}}
  json.NewDecoder(res.Body).Decode(&doc);res.Body.Close()
  if len(doc.Data)>0&&len(doc.Data[0].Spans)>=minSpans{t.Log("Trace ID",id);return doc.Data[0].Spans}
  time.Sleep(120*time.Millisecond)
 }
 t.Fatal("Не все операции появились в Jaeger");return nil
}
span:=func(name string)map[string]any{
 for _,s:=range read(2){if s["operationName"]==name{refs:=s["references"].([]any);must(len(refs)>0);eq(refs[0].(map[string]any)["spanID"],parent.SpanContext().SpanID().String());return s}}
 t.Fatal("Не найден span "+name);return nil
}
tags:=func(s map[string]any)map[string]any{m:=map[string]any{};for _,it:=range s["tags"].([]any){x:=it.(map[string]any);m[x["key"].(string)]=x["value"]};return m}
_,_,_=span,tags,tr
