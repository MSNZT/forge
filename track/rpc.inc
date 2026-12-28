ln,e:=net.Listen("tcp","127.0.0.1:0");if e!=nil{t.Fatal(e)}
ctx,cancel:=context.WithTimeout(context.Background(),4*time.Second);defer cancel()
srv:=grpc.NewServer()
h:=health.NewServer()
h.SetServingStatus("api",pb.HealthCheckResponse_SERVING)
h.SetServingStatus("db",pb.HealthCheckResponse_NOT_SERVING)
pb.RegisterHealthServer(srv,h)
go srv.Serve(ln)
defer srv.Stop()
addr:=ln.Addr().String()
conn,e:=grpc.NewClient(addr,grpc.WithTransportCredentials(insecure.NewCredentials()))
if e!=nil{t.Fatal(e)}
defer conn.Close()
client:=pb.NewHealthClient(conn)
_,_=client,ctx
