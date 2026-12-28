ctx,cancel:=context.WithTimeout(context.Background(),9*time.Second);defer cancel()
issuer:="http://127.0.0.1:8080/realms/forge"
endpoint:=issuer+"/protocol/openid-connect/token"
issue:=func(name string)string{
 conf:=clientcredentials.Config{ClientID:name,ClientSecret:"demo-"+name,TokenURL:endpoint}
 token,e:=conf.Token(ctx);if e!=nil{t.Fatal("Не удалось получить токен стенда",e)}
 return token.AccessToken
}
lookup:=func(raw string)(id string,ok bool){
 req,e:=http.NewRequestWithContext(ctx,"POST",endpoint+"/introspect",strings.NewReader(url.Values{"token":{raw}}.Encode()))
 if e!=nil{return "",false}
 req.SetBasicAuth("billing","demo-billing");req.Header.Set("Content-Type","application/x-www-form-urlencoded")
 res,e:=http.DefaultClient.Do(req);if e!=nil{return "",false};defer res.Body.Close()
 var doc struct{Active bool; Iss,Typ,Aud string; ClientID string `json:"client_id"`}
 if res.StatusCode!=200||json.NewDecoder(res.Body).Decode(&doc)!=nil||!doc.Active||doc.Iss!=issuer||doc.Typ!="Bearer"||doc.Aud!="orders-api"{return "",false}
 return doc.ClientID,true
}
_,_=issue,lookup
