import {useState} from "react"

export type ExampleResult={ok:boolean;output:string;columns?:string[];rows?:(string|null)[][];more?:boolean}
export type Runner=(source:string)=>Promise<ExampleResult>
const indent=(s:string)=>s.split("\n").map(line=>line?"    "+line:"").join("\n")

// Only known teaching fragments get a harness. Do not guess missing variables
// in arbitrary Go, parse pseudo-code or run anything when the view mounts.
export function program(id:string,raw:string){
  const code=raw.trim()
  const file=(decl:string,body:string,imports="")=>{
    const packages=["fmt",...imports.split(" ").filter(Boolean)]
    return 'package main\n\nimport (\n'+packages.map(x=>'    "'+x+'"').join("\n")+'\n)\n\n'+
      (decl?decl+"\n\n":"")+"func main() {\n"+indent(body)+"\n}\n"
  }
  const call=(expr:string,imports="")=>file(code,"fmt.Println("+expr+")",imports)
  const inside=(after="",before="",imports="")=>file("",[before,code,after].filter(Boolean).join("\n"),imports)
  const first=code.split("\n")[0]
  switch(id+" "+first){
    case "34 var orders []int": return file("func compare() error {\n"+indent(code)+"\n    return nil\n}",
      "if err := compare(); err != nil { fmt.Println(err) }","encoding/json")
    case "84 func Measure(s string, f func(string) int) int {": {
      const [decl,body]=code.split("// Внутри другой функции\n")
      return body?file(decl,body+"\nfmt.Println(n)"):undefined
    }
    case "35 s := bufio.NewScanner(r)":
    case "35 buf := make([]byte, 5)":
    case "35 data, err := io.ReadAll(io.LimitReader(r, 101))": {
      const imports=first.startsWith("s :=")?"bufio":first.startsWith("data")?"errors":""
      const print=imports==="errors"?'    fmt.Println(string(data))\n':""
      return file("func read(r io.Reader) error {\n"+indent(code)+"\n"+print+"    return nil\n}",
        'if err := read(strings.NewReader("one\\ntwo")); err != nil { fmt.Println(err) }',"io strings "+imports)
    }
    case "36 for app != nil || desk != nil {": return inside("",
      "app, desk := make(chan int, 1), make(chan int, 1)\napp <- 1\ndesk <- 2\nclose(app)\nclose(desk)")
    case "37 func (s *Stats) Snapshot() map[string]int {": return file(
      "type Stats struct { mu sync.Mutex; counts map[string]int }\n"+code,
      's := Stats{counts:map[string]int{"ok":1}}\ncopy := s.Snapshot()\ncopy["ok"]++\nfmt.Println(copy, s.Snapshot())',"sync")
    case "38 mux := http.NewServeMux()": return inside("fmt.Print(w.Body.String())","","net/http net/http/httptest")
    case '38 w.Header().Set("Content-Type", "application/json")': return inside(
      "fmt.Println(w.Code, w.Header(), w.Body.String(), err)","w := httptest.NewRecorder()","net/http net/http/httptest encoding/json strconv")
    case "38 const max = 1024": return file("func check(w http.ResponseWriter, r *http.Request) {\n"+indent(code)+"\n}",
      'w := httptest.NewRecorder()\ncheck(w, httptest.NewRequest("POST", "/", strings.NewReader(strings.Repeat("x", 1025))))\nfmt.Println(w.Code)',
      "net/http net/http/httptest strings io")
    case '38 var order struct { Seats int `json:"seats"` }': return file("func decode(r io.Reader) error {\n"+indent(code)+"\n    fmt.Println(order.Seats)\n    return nil\n}",
      'if err := decode(strings.NewReader(`{"seats":3}`)); err != nil { fmt.Println(err) }',"io strings encoding/json errors")
    case "76 package lab":
      if(code.includes("func Double(price int) int"))return file(code.replace(/^package lab\s*/, ""), "fmt.Println(Double(7))")
      break
    case "34 all := []int{10, 20, 30}": return inside("fmt.Println(all, part)")
    case "84 type Order struct { ID int; Items []string }": return file(code,"orders[7] = Order{ID:7}\nfmt.Println(orders[7])")
    case "83 type Cart struct { Total int }": return 'package main\n\nimport "fmt"\n\n'+code
    case "76 func Sum(a, b int) int {": return call("Sum(2, 5)")
    case "76 func Cost(price int, count int) int {": return call("Cost(80, 3)")
    case "76 func Pack(items int) (int, int) {": return call("Pack(17)")
    case "77 func Delivery(total int) int {": return call("Delivery(999), Delivery(1000)")
    case "77 var fee int": return inside("fmt.Println(fee)","total := 700")
    case "77 total := 2 * 450": return inside("fmt.Println(free, total)")
    case "77 func Row(label string) (int, bool) {": return file(code,'fmt.Println(Row("A"))\nfmt.Println(Row("C"))')
    case "77 func ChildFare(age int) bool {": return call("ChildFare(7), ChildFare(14)")
    case "77 func CanShip(paid bool, blocked bool) bool {": return call("CanShip(true, false), CanShip(true, true)")
    case "78 prices := []int{15, 20, 35}":
      return inside(code===first?"fmt.Println(prices[0], len(prices))":'fmt.Println("Элементов:", len(prices))')
    case "78 prices := make([]int, 2)": return inside("fmt.Println(prices)")
    case "78 func Sum(prices []int) int {": return call("Sum([]int{15, 20, 35})")
    case "78 out := []int{}": return inside("fmt.Println(out)","prices := []int{80, 100, 145}")
    case "78 for i, price := range prices {":
      return file("func find(prices []int) int {\n"+indent(code)+"\n}","fmt.Println(find([]int{40, 20, 15}))")
    case "79 type Ticket struct { Seat int }": return file(code,"t := Ticket{Seat: 1}\nMove(&t, 5)\nfmt.Println(t.Seat)")
    case "79 a := Order{ID: 7}": return inside("fmt.Println(a, b)","type Order struct { ID int; Paid bool }")
    case '79 prices := map[string]int{"box": 0}': return inside("fmt.Println(a, foundA)\nfmt.Println(b, foundB)")
    case '79 seats := map[string]int{"A": 3}':
    case "34 a := []int{1,2,3}":
    case '34 buf := []byte("ABCD-rest")':
    case '34 s := "ЯA"':
    case '34 s := "AЯ🙂"': return inside()
    case "34 rows := [][]int{{4, 5}, {6}}": return inside("","","slices")
    case '34 key, value, ok := strings.Cut("token=a=b", "=")': return inside("","","strings")
    case "83 type Pickup struct{}": return call("Total(500, 3, Pickup{})")
    case "83 type Tariff interface { Fee() int }": return call("Total(500, Flat(90))")
    case "83 type Counter int": return file(code,"var c Counter\nc.Inc()\nfmt.Println(c)")
    case "83 type Access interface { Paid(id int) bool }": return call("Show(Passes{7:true}, 7)")
    case "83 type Wallet struct { Coins int }": {
      const [decl,body]=code.split("// Внутри функции\n")
      return body?file(decl,body):undefined
    }
    case "84 func First[T any](xs []T) (T, bool) {": return file(code,'fmt.Println(First([]int{}))\nfmt.Println(First([]int{0, 7}))')
    case "84 seen := make(map[string]bool)": return inside("fmt.Println(labels)")
    case "84 type Order struct { ID int; Shop string }": return call('Group([]Order{{1, "A"}, {2, "B"}, {3, "A"}})')
    case "84 func Apply[A, B any](x A, f func(A) B) B {": return call('Apply("чай", func(s string) int { return len([]rune(s)) })')
    case "84 var visited []int": return inside("for _, n := range []int{4, 12, 19} { if accept(n) { break } }\nfmt.Println(visited)")
    case "84 codes := []int{42, 7}": return inside("fmt.Printf(\"%q\\n\", labels)","","strconv")
    case "35 func Header(r io.Reader) ([]byte, error) {": return call('Header(strings.NewReader("AB"))',"io strings")
    case "35 type Fault struct{}": return call("read() == nil")
    case "35 var header [4]byte": return inside("","","io strings errors")
    case '35 base := errors.New("offline")': return inside("","","errors")
    case "35 var pathErr *os.PathError": return inside("",'_, err := os.Open("missing.txt")',"os errors io/fs")
    case "36 result := make(chan int)": return inside("fmt.Println(answer)")
    case "36 out := make(chan string)":
    case "36 ch := make(chan int, 1)": return inside()
    case "36 func produce() <-chan int {": return call("<-produce()")
    case "36 ctx, stop := context.WithCancelCause(parent)": return inside("","parent := context.Background()","context errors")
    case "36 select {":
      if(code.includes("case queue <- event:"))return inside("",'queue := make(chan string, 1)\nevent := "paid"')
      if(code.includes("case out <- value:"))return file("func send(ctx context.Context, out chan int, value int) error {\n"+indent(code)+"\n}",
        "out := make(chan int, 1)\nfmt.Println(send(context.Background(), out, 42))\nfmt.Println(<-out)","context")
      break
    case "37 var n atomic.Int64":
    case "37 var slots atomic.Int64": return inside("","","sync/atomic")
    case "37 var wg sync.WaitGroup": return inside("",'jobs := []func(){func(){ fmt.Println("A") }, func(){ fmt.Println("B") }}',"sync")
    case "37 func (q *Queue) Join() bool {": return file("type Queue struct { mu sync.Mutex; size, capacity int }\n"+code,
      "q := Queue{capacity:1}\nfmt.Println(q.Join(), q.Join())","sync")
    case "37 type Rate struct {": return file(code,"r := Rate{value:3}\nr.Warm()\nfmt.Println(r.value)","sync")
    case "38 func Version(next http.Handler) http.Handler {": return file(code,
      'w := httptest.NewRecorder()\nVersion(http.NotFoundHandler()).ServeHTTP(w, httptest.NewRequest("GET", "/", nil))\nfmt.Println(w.Code, w.Header().Get("X-Version"))',"net/http net/http/httptest")
    case "38 params := r.URL.Query()": return inside("fmt.Println(first, all)",'r := httptest.NewRequest("GET", "/?tag=a&tag=b", nil)',"net/http/httptest")
    case "38 func Removed(w http.ResponseWriter, r *http.Request) {": return file(code,
      'w := httptest.NewRecorder()\nRemoved(w, httptest.NewRequest("GET", "/", nil))\nfmt.Println(w.Code, w.Header().Get("Allow"))',"net/http net/http/httptest")
    case "38 res, err := client.Do(req)": return file("func fetch(client *http.Client, req *http.Request) ([]byte, error) {\n"+indent(code)+"\n}",
      'srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "ok") }))\ndefer srv.Close()\nreq, _ := http.NewRequest("GET", srv.URL, nil)\nbody, err := fetch(srv.Client(), req)\nfmt.Println(string(body), err)',"net/http net/http/httptest io")
  }
}

export function GoPlayground({source,run}:{source:string;run?:Runner}){
  const [text,edit]=useState(source)
  const [open,show]=useState(false)
  const [busy,setBusy]=useState(false)
  const [result,set]=useState<{ok:boolean;output:string}>()
  async function execute(){
    if(!run||busy)return
    setBusy(true)
    set(undefined)
    try{const result=await run(text);set(result);if(!result.ok)show(true)}
    catch(e){set({ok:false,output:e instanceof Error?e.message:String(e)})}
    finally{setBusy(false)}
  }
  return <section className="tryGo" aria-label="Отдельный пример Go">
    <div>
      {run&&<button type="button" disabled={busy} onClick={execute}>{busy?"Выполняется…":"Запустить пример"}</button>}
      <button type="button" aria-expanded={open} onClick={()=>show(!open)}>{open?"Свернуть main.go":"Открыть main.go"}</button>
      {text!==source&&<button type="button" disabled={busy} onClick={()=>{edit(source);set(undefined)}}>Сбросить пример</button>}
    </div>
    <small>{run?"Запуск в отдельной папке стенда. Измени данные в main.go и нажми ⌘/Ctrl + Enter в этом поле.":"Для запуска сохрани полный пример в отдельной папке и выполни go run main.go."}</small>
    {open&&<textarea value={text} readOnly={busy} spellCheck={false} aria-label="Код примера main.go" rows={Math.min(18,text.split("\n").length+1)}
      onChange={e=>{edit(e.target.value);set(undefined)}}
      onKeyDown={e=>{if((e.metaKey||e.ctrlKey)&&e.key==="Enter"&&!e.nativeEvent.isComposing){e.preventDefault();void execute()}}}/>}
    <output aria-live="polite" className={result&&!result.ok?"failed":""}>{result&&(result.output||(result.ok?"Программа завершилась без вывода.":"Не удалось выполнить пример."))}</output>
  </section>
}
