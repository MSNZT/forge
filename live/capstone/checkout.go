// Built inside the exercise container from the same source the learner can read.
package main

import (
    "bytes"
    "context"
    "database/sql"
    "encoding/json"
    "fmt"
    "io"
    "log"
    "net/http"
    "os"
    "regexp"
    "strconv"
    "time"

    _ "github.com/lib/pq"
    "github.com/redis/go-redis/v9"
    "github.com/twmb/franz-go/pkg/kgo"
    "github.com/prometheus/client_golang/prometheus"
    "github.com/prometheus/client_golang/prometheus/promhttp"
    "go.opentelemetry.io/otel/attribute"
    "go.opentelemetry.io/otel/codes"
    "go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracehttp"
    "go.opentelemetry.io/otel/sdk/resource"
    sdk "go.opentelemetry.io/otel/sdk/trace"
    "go.opentelemetry.io/otel/trace"
)

var (
    db *sql.DB
    cache *redis.Client
    tracer trace.Tracer
    keyPattern=regexp.MustCompile("^[a-zA-Z0-9_-]{1,60}$")
    events=make(chan map[string]any,512)
    requests=prometheus.NewCounterVec(prometheus.CounterOpts{Name:"checkout_requests_total",Help:"Completed HTTP requests."},[]string{"route","code"})
    durations=prometheus.NewHistogramVec(prometheus.HistogramOpts{Name:"checkout_duration_seconds",Help:"Handler wall time.",Buckets:[]float64{.005,.01,.025,.05,.1,.25,.5,1,2}},[]string{"route"})
    pending=prometheus.NewGauge(prometheus.GaugeOpts{Name:"checkout_outbox_pending",Help:"PostgreSQL events not yet sent."})
    delivered=prometheus.NewCounter(prometheus.CounterOpts{Name:"checkout_projected_total",Help:"Kafka records written to Redis, including replays."})
    failed=prometheus.NewCounterVec(prometheus.CounterOpts{Name:"checkout_failures_total",Help:"Dependency failures."},[]string{"stage"})
    hits=prometheus.NewCounterVec(prometheus.CounterOpts{Name:"checkout_reads_total",Help:"Projection lookups."},[]string{"source"})
    dependency=prometheus.NewGaugeVec(prometheus.GaugeOpts{Name:"checkout_dependency_up",Help:"Last application ping: 1 for success, 0 for failure."},[]string{"dependency"})
    connections=prometheus.NewGauge(prometheus.GaugeOpts{Name:"checkout_db_in_use",Help:"PostgreSQL connections currently checked out."})
    active=prometheus.NewGauge(prometheus.GaugeOpts{Name:"checkout_inflight",Help:"HTTP requests in progress."})
)

// Both changes commit or roll back together. The key is the client's operation ID.
func book(ctx context.Context,key string)(int,string){
    ctx,span:=tracer.Start(ctx,"postgres.reserve")
    defer span.End()
    tx,err:=db.BeginTx(ctx,nil)
    if err!=nil{return 503,"postgres"}
    defer tx.Rollback()
    result,err:=tx.ExecContext(ctx,"INSERT INTO booking(id) VALUES($1) ON CONFLICT DO NOTHING",key)
    if err!=nil{return 503,"postgres"}
    n,err:=result.RowsAffected()
    if err!=nil{return 503,"postgres"}
    if n==0{return 200,"replay"}
    if _,err=tx.ExecContext(ctx,"INSERT INTO dispatch(id) VALUES($1)",key);err!=nil{return 503,"outbox"}
    if err=tx.Commit();err!=nil{return 503,"commit"}
    return 201,"created"
}

func read(ctx context.Context,key string)(int,string){
    // Redis and the database are sequential children of checkout.read.
    lookupCtx,lookup:=tracer.Start(ctx,"redis.lookup")
    value,err:=cache.Get(lookupCtx,"booking:"+key).Result()
    lookup.End()
    if err==nil && value=="booked"{hits.WithLabelValues("redis").Inc();return 200,"redis"}
    if err!=nil && err!=redis.Nil {failed.WithLabelValues("redis").Inc()}
    hits.WithLabelValues("postgres").Inc()
    dbCtx,fallback:=tracer.Start(ctx,"postgres.fallback")
    defer fallback.End()
    var exists bool
    if err=db.QueryRowContext(dbCtx,"SELECT EXISTS(SELECT 1 FROM booking WHERE id=$1)",key).Scan(&exists);err!=nil{return 503,"postgres"}
    if !exists{return 404,"missing"}
    return 200,"postgres"
}

func serve(w http.ResponseWriter,r *http.Request){
    start:=time.Now()
    active.Inc()
    defer active.Dec()
    route,key:="read",r.PathValue("key")
    if r.Method=="POST"{route,key="book",r.Header.Get("Idempotency-Key")}
    ctx,cancel:=context.WithTimeout(r.Context(),2*time.Second)
    defer cancel()
    ctx,span:=tracer.Start(ctx,"checkout."+route)
    defer span.End()
    code,reason:=400,"invalid"
    if keyPattern.MatchString(key){
        until,_:=os.ReadFile("/tmp/checkout-fail")
        deadline,_:=strconv.ParseInt(string(until),10,64)
        switch {
        case deadline>time.Now().Unix():
            _,child:=tracer.Start(ctx,"inventory.timeout")
            time.Sleep(140*time.Millisecond)
            child.End()
            code,reason=503,"inventory_timeout"
        case route=="book":code,reason=book(ctx,key)
        default:code,reason=read(ctx,key)
        }
    }
    id:=span.SpanContext().TraceID().String()
    span.SetAttributes(attribute.String("booking.id",key),attribute.Int("http.response.status_code",code))
    if code>=500 {span.SetStatus(codes.Error,reason)}
    requests.WithLabelValues(route,strconv.Itoa(code)).Inc()
    durations.WithLabelValues(route).Observe(time.Since(start).Seconds())
    row:=map[string]any{"trace_id":id,"route":route,"status":code,"reason":reason,"key":key}
    select{case events<-row:default:failed.WithLabelValues("log_queue").Inc()}
    w.Header().Set("Content-Type","application/json")
    w.Header().Set("X-Trace-ID",id)
    w.WriteHeader(code)
    json.NewEncoder(w).Encode(row)
}

func shipLogs(){
    client:=http.Client{Timeout:2*time.Second}
    for event:=range events{
        line,_:=json.Marshal(event)
        log.Println(string(line))
        payload,_:=json.Marshal(map[string]any{"streams":[]any{map[string]any{
            "stream":map[string]string{"service":"checkout"},
            "values":[][]string{{fmt.Sprint(time.Now().UnixNano()),string(line)}},
        }}})
        res,err:=client.Post("http://127.0.0.1:3100/loki/api/v1/push","application/json",bytes.NewReader(payload))
        if err!=nil{failed.WithLabelValues("loki").Inc();continue}
        io.Copy(io.Discard,res.Body)
        res.Body.Close()
        if res.StatusCode!=204 {failed.WithLabelValues("loki").Inc()}
    }
}

// One publisher. A crash between acknowledgement and UPDATE may cause replay.
func publish(k *kgo.Client){
    for range time.Tick(350*time.Millisecond){
        var count int
        if err:=db.QueryRow("SELECT count(*) FROM dispatch WHERE NOT sent").Scan(&count);err!=nil{failed.WithLabelValues("db").Inc();continue}
        pending.Set(float64(count))
        if count==0{continue}
        if _,err:=os.Stat("/tmp/pause-publisher");err==nil{continue}
        var id string
        if err:=db.QueryRow("SELECT id FROM dispatch WHERE NOT sent ORDER BY seq LIMIT 1").Scan(&id);err!=nil{continue}
        ctx,cancel:=context.WithTimeout(context.Background(),8*time.Second)
        err:=k.ProduceSync(ctx,&kgo.Record{Topic:"booked",Key:[]byte(id),Value:[]byte(id)}).FirstErr()
        cancel()
        if err!=nil{failed.WithLabelValues("kafka").Inc();log.Print(err);continue}
        if _,err=db.Exec("UPDATE dispatch SET sent=true WHERE id=$1",id);err!=nil{failed.WithLabelValues("db").Inc()}
    }
}

func project(k *kgo.Client){
    for {
        batch:=k.PollFetches(context.Background())
        if len(batch.Errors())>0{failed.WithLabelValues("consumer").Inc();time.Sleep(time.Second)}
        batch.EachRecord(func(rec *kgo.Record){
            // The one-partition training topic replays from the start on restart.
            for cache.Set(context.Background(),"booking:"+string(rec.Value),"booked",0).Err()!=nil{
                failed.WithLabelValues("redis").Inc()
                time.Sleep(time.Second)
            }
            delivered.Inc()
        })
    }
}

// These probes describe connectivity from the API, not overall service health.
func probeDependencies(k *kgo.Client){
    probes:=map[string]func(context.Context)error{
        "postgres":db.PingContext,
        "redis":func(ctx context.Context)error{return cache.Ping(ctx).Err()},
        "kafka":k.Ping,
    }
    for {
        connections.Set(float64(db.Stats().InUse))
        for name,probe:=range probes{
            ctx,cancel:=context.WithTimeout(context.Background(),time.Second)
            ok:=0.0
            if probe(ctx)==nil {ok=1}
            cancel()
            dependency.WithLabelValues(name).Set(ok)
        }
        time.Sleep(3*time.Second)
    }
}

func main(){
    var err error
    db,err=sql.Open("postgres","host=/tmp user=student dbname=postgres sslmode=disable")
    if err!=nil{log.Fatal(err)}
    db.SetMaxOpenConns(10)
    if err=db.Ping();err!=nil{log.Fatal(err)}
    cache=redis.NewClient(&redis.Options{Addr:"127.0.0.1:6379"})
    exporter,err:=otlptracehttp.New(context.Background(),otlptracehttp.WithEndpoint("127.0.0.1:4318"),otlptracehttp.WithInsecure())
    if err!=nil{log.Fatal(err)}
    tp:=sdk.NewTracerProvider(sdk.WithBatcher(exporter,sdk.WithBatchTimeout(time.Second)),
        sdk.WithResource(resource.NewSchemaless(attribute.String("service.name","checkout"))))
    tracer=tp.Tracer("forge")
    k,err:=kgo.NewClient(kgo.SeedBrokers("127.0.0.1:9092"),kgo.AllowAutoTopicCreation(),
        kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{"booked":{0:kgo.NewOffset().AtStart()}}))
    if err!=nil{log.Fatal(err)}
    prometheus.MustRegister(requests,durations,pending,delivered,hits,failed,active,dependency,connections)
    go probeDependencies(k)
    for _,route:=range []string{"read","book"}{
        for _,code:=range []string{"200","201","400","404","503"}{requests.WithLabelValues(route,code)}
    }
    go shipLogs()
    go publish(k)
    go project(k)
    http.Handle("GET /metrics",promhttp.Handler())
    http.HandleFunc("POST /orders",serve)
    http.HandleFunc("GET /orders/{key}",serve)
    log.Fatal(http.ListenAndServe("127.0.0.1:8088",nil))
}
