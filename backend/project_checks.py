"""Extra contracts for project packages. Only the current exercise is installed."""
from .spec import write


def generated(package, path, title, body):
    source = '''package PACKAGE_test

import (
    "math/rand"
    "os"
    "strconv"
    "testing"
    "time"
    "slices"
    "PATH"
)

func TestGenerated(t *testing.T) {
    t.Run("TITLE", func(t *testing.T) {
        seed := time.Now().UnixNano()
        if raw := os.Getenv("FORGE_SEED"); raw != "" {
            var err error
            seed, err = strconv.ParseInt(raw, 10, 64)
            if err != nil { t.Fatal("FORGE_SEED должен быть целым числом") }
        }
        t.Logf("Повторить из /lab: FORGE_SEED=%d go test -count=1 ./internal/PACKAGE", seed)
        rng := rand.New(rand.NewSource(seed))
        for trial := 0; trial < 64; trial++ {
BODY
        }
    })
}'''
    source = (source.replace("PACKAGE", package).replace("TITLE", title)
              .replace("PATH", "example.test/" + path + "/internal/" + package)
              .replace("BODY", body))
    return write("internal/" + package + "/forge_generated_test.go", source)


# Short integer spans allow an independent oracle: mark each occupied unit.
COVERAGE = """
            spans := make([][2]int, 1+rng.Intn(12))
            var used [16]bool
            for i := range spans {
                a,b := rng.Intn(17)-8, rng.Intn(17)-8
                spans[i] = [2]int{a,b}
                for x:=a; x<b; x++ { used[x+8] = true }
            }
            before := slices.Clone(spans)
"""
MERGE = generated("windows","planner","Покрытие и порядок интервалов", COVERAGE + """
            want := make([][2]int,0)
            for i:=0; i<len(used); {
                if !used[i] { i++; continue }
                start := i
                for i<len(used) && used[i] { i++ }
                want = append(want,[2]int{start-8,i-8})
            }
            got := windows.Merge(spans)
            if !slices.Equal(spans,before) { t.Fatalf("Изменён вход %v → %v",before,spans) }
            if !slices.Equal(got,want) { t.Fatalf("Merge(%v) = %v, ожидалось %v",before,got,want) }
""")
TOTAL = generated("windows","planner","Длина объединения", COVERAGE + """
            want := 0
            for _,v := range used { if v { want++ } }
            got := windows.TotalCovered(spans)
            if !slices.Equal(spans,before) { t.Fatalf("Изменён вход %v → %v",before,spans) }
            if got != want { t.Fatalf("TotalCovered(%v) = %d, ожидалось %d",before,got,want) }
""")


def optimum(weighted):
    # Enumerate at most 256 subsets. No sorting or recurrence from the solution.
    body = """
            slots := make([][2]int, 1+rng.Intn(8))
            weights := make([]int,len(slots))
            for i := range slots {
                slots[i] = [2]int{rng.Intn(13)-6,rng.Intn(13)-6}
                weights[i] = WEIGHT
            }
            want := 0
            subsets:
            for mask:=1; mask < 1<<len(slots); mask++ {
                total := 0
                for i,s := range slots {
                    if mask & (1<<i) == 0 { continue }
                    if s[0]>=s[1] { continue subsets }
                    for j,p := range slots[:i] {
                        if mask & (1<<j) != 0 && p[0]<s[1] && s[0]<p[1] { continue subsets }
                    }
                    total += weights[i]
                }
                want = max(want,total)
            }
"""
    if weighted:
        body = body.replace("WEIGHT","rng.Intn(23)-5") + """
            input := make([]schedule.Job,len(slots))
            for i,s := range slots { input[i] = schedule.Job{Start:s[0],End:s[1],Value:weights[i]} }
            before := slices.Clone(input)
            got := schedule.Best(input)
"""
    else:
        body = body.replace("WEIGHT","1") + """
            input := slots
            before := slices.Clone(input)
            got := schedule.MaxCount(input)
"""
    return generated("schedule","planner","Сравнение с полным перебором",body + """
            if !slices.Equal(before,input) { t.Fatalf("Изменён вход %v → %v",before,input) }
            if got!=want { t.Fatalf("Для %v получено %d, ожидалось %d",before,got,want) }
""")


HEADER = generated("frame","audit","Порядок байтов и допустимые размеры","""
            n := rng.Intn(1500)
            if trial<6 { n=[]int{0,255,256,1023,1024,1025}[trial] }
            data := []byte{byte(1+rng.Intn(255)),byte(n>>8),byte(n),99}
            if trial%8 == 7 { data[0] = 0 }
            before := slices.Clone(data)
            k,size,ok := frame.Header(data)
            if !slices.Equal(before,data) { t.Fatalf("Изменён заголовок %v → %v",before,data) }
            valid := data[0]!=0 && n<=1024
            if ok!=valid || valid && (size!=n || k!=data[0]) || !valid && (size!=0 || k!=0) {
                t.Fatalf("Header(%v) = (%d,%d,%t), длина в заголовке %d, допустим %t",data,k,size,ok,n,valid)
            }
""")
APPEND = generated("pool","audit","Знак, разряды и сохранение префикса","""
            n := int(rng.Int63() - (1<<61))
            if trial<2 { n = []int{-1<<(strconv.IntSize-1),1<<(strconv.IntSize-1)-1}[trial] }
            prefix := make([]byte,rng.Intn(12),32)
            rng.Read(prefix)
            want := append(slices.Clone(prefix),strconv.Itoa(n)...)
            if got := pool.AppendInt(prefix,n); !slices.Equal(got,want) {
                t.Fatalf("Для %d получено %q, ожидалось %q",n,got,want)
            }
""")

# Use a compiled binary so a compiler or "go run" diagnostic cannot count
# as the student's error message. Every run gets a fresh input file.
def cli(program, cases):
    return f"""tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
go build -o "$tmp/app" ./cmd/{program}
python3 - "$tmp" <<'FORGE_CLI'
import json, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1])
def run(label, *args):
    try:
        return subprocess.run([root/'app', *args], capture_output=True, timeout=4)
    except subprocess.TimeoutExpired:
        raise AssertionError(label + ': программа не завершилась за 4 секунды') from None

def reject(label, *args):
    result = run(label, *args)
    assert result.returncode > 0, (label, 'нужен ненулевой код выхода', result.returncode)
    assert not result.stdout, (label, 'stdout должен остаться пустым', result.stdout[:200])
    assert result.stderr.strip(), (label, 'объясни ошибку в stderr')

def example(name, raw, expected=None):
    path = root/name
    path.write_bytes(raw)
    if expected is None:
        return reject(name, path)
    result = run(name, path)
    assert result.returncode == 0, (name, result.stderr[:300])
    try:
        got = json.loads(result.stdout)
    except (ValueError, UnicodeError):
        raise AssertionError((name, 'нужен один объект JSON', result.stdout[:200])) from None
    assert json.dumps(got,sort_keys=True)==json.dumps(expected,sort_keys=True), (name, 'ожидалось',expected,'получено',got)

reject('отсутствует аргумент')
reject('нет файла', root/'missing')
{cases}
FORGE_CLI"""


PLANNER_CLI = cli("planner", """
def plan(name, jobs, best, summary):
    data = [dict(start=a,end=b,value=v) for a,b,v in jobs]
    example(name, json.dumps(dict(jobs=data)).encode(), dict(best=best,by_start=summary))
plan('sample.json', [(0,3,5),(3,5,7),(2,4,20)],20,{'0':5,'2':20,'3':7})
plan('empty.json', [],0,{})
plan('adjacent.json', [(3,6,9),(-2,3,6),(-2,6,12),(3,4,-3),(5,5,99)],15,{'-2':18,'3':6,'5':99})
example('broken.json', b'{"jobs":[')
example('wrong-type.json', b'{"jobs":42}')
""")
AUDIT_CLI = cli("audit", """
def packet(kind, body):
    return bytes([kind])+len(body).to_bytes(2,'big')+body
first = packet(1,b'AB')
example('demo.bin',first+packet(2,b'C'),dict(packets=2,bytes=3,by_kind={'1':2,'2':1}))
example('empty.bin',b'',dict(packets=0,bytes=0,by_kind={}))
example('mixed.bin',first+packet(255,b'')+packet(1,bytes(256)),dict(packets=3,bytes=258,by_kind={'1':258,'255':0}))
example('truncated.bin',first+packet(4,b'XYZ')[:-1])
example('invalid-kind.bin',packet(0,b''))
example('oversize.bin',packet(2,bytes(1025)))
""")
