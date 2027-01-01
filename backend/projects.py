"""Large applied projects for the upgraded programs."""
from .authoring import add_lesson, prediction, opening_item, case_study, flag
from . import project_checks as contracts
from .spec import modules, task, write, sql
from .analytics import snapshot
from functools import partial

GO_SETUP = """mkdir -p internal/policy internal/upstream internal/gate internal/httpapi cmd/relay
cat > go.mod <<'FORGE_EOF'
module example.test/relay

go 1.24
FORGE_EOF"""


def go_task(slug, title, goal, note, hint, answer, check, setup="", path=""):
    if path:
        goal = f"Рабочий файл /lab/{path}. Из терминала открой его командой nano {path}.\n\n" + goal
        pkg = answer.splitlines()[0].split()[-1]
        starter = "package " + pkg + "\n\n// Реализуй контракт из условия.\n"
        setup = setup + "\n" + write(path, starter)
        answer = write(path, answer)
    task(slug, title, goal, note, hint, answer, check, setup)
    flag(modules[-1]["id"] + "-" + slug, sdk=True, stack="Go · терминал · /lab")


# ---------------------------------------------------------------------------
# 147 · Проект «Устойчивый сервис»
# ---------------------------------------------------------------------------
lesson147 = add_lesson(
    147,
    "Надёжность",
    "Проект · устойчивый сервис",
    "Собери небольшой сервис из пакетов: повторы, ограничитель нагрузки и HTTP-обработчик с дедлайном.",
    [
        "У запроса к сервису есть два ограничения. Клиент готов ждать лишь определённое время, а сервер может выполнять лишь ограниченное число операций одновременно. Если зависимость отвечает медленно, новые запросы продолжают приходить. При 50 запросах в секунду и среднем времени работы 2 секунды в устойчивом режиме одновременно выполняются в среднем 100 операций. Если время вырастет до 10 секунд, при том же потоке понадобится уже 500 мест. В проекте ты отдельно реализуешь расчёт паузы, повтор запроса, допуск к работе и HTTP-обработчик. Каждый этап запускается в собственной копии модуля.",
        "Пусть первый запрос вернул 503. Перед первым повтором берём паузу с номером 0. При базе 100 мс и пределе 350 мс последовательность будет 100, 200, 350, 350 мс. Четыре попытки означают три паузы, после последнего ответа ждать незачем. У time.Duration есть верхняя граница. Если сначала удвоить слишком большое значение, результат может стать отрицательным ещё до сравнения с пределом. Поэтому перед удвоением сравни текущее значение с половиной предела. В рабочей системе паузу часто немного меняют случайным образом, чтобы клиенты не повторяли запрос одновременно. Здесь время задано точно.",
        "Для http.Client статус 503 означает, что сервер ответил. Если соединение оборвалось до получения ответа, вызов Do вернёт ошибку. В этом упражнении повторяем GET только при 502, 503 и 504. Это выбранная политика сервиса. В другом API допустимые повторы зависят от договора с поставщиком и безопасности повторной операции. Закрой resp.Body после каждой попытки. Если откладывать Close через defer в теле длинного цикла, все тела останутся открытыми до выхода из функции. Для повторного использования соединения HTTP/1.x обычно нужно ещё дочитать тело до конца. Во время паузы жди таймер и ctx.Done() через select, иначе отменённый запрос будет занимать ресурсы до конца паузы.",
        "У канала ёмкости 2 пустой буфер означает два свободных места. Каждая отправка занимает одно, чтение освобождает одно. В TryAcquire ветка default позволяет немедленно отказать третьему запросу. В Acquire вместо default нужна ветка ожидания ctx.Done(). Если место освободилось одновременно с отменой, Go может выбрать любую готовую ветку select. После успешной отправки проверь ctx.Err() повторно. Если отмена уже видна, освободи только что занятое место. За каждый успешный захват отвечает один Release. Защита от чтения пустого канала не позволяет определить, какому запросу принадлежит занятое место.",
        "Создай ограничитель в New до возврата функции обработчика. Тогда все вызовы одного обработчика видят общий лимит. При создании ограничителя внутри ServeHTTP каждый запрос получил бы собственные свободные места. Маршрут /health не занимает слот. Для /work отсутствие места означает 503. После успешного захвата сразу запланируй освобождение через defer. Дедлайн создавай от r.Context(), чтобы сохранить отмену при отключении клиента. Истечение срока сигнализирует операции об отмене, принудительно остановить work оно не может. Если операция возвращает ошибку после истечения срока, обработчик отвечает 504. Обычная ошибка даёт 500.",
        "Проверка каждого этапа запускает тесты пакета. Тесты создают настоящие HTTP-запросы через httptest и проверяют коды, тела, число обращений к вышестоящему серверу и максимальное число одновременных работ. Особенно важны случаи на границе: ровно истёкший срок, повтор после 503, занятое место и повторный Release. Запускай go test ./... из корня модуля.",
    ],
    [
        "Задача и границы пакета",
        "Повтор с ограничением паузы",
        "Клиент с временными отказами",
        "Ограничитель параллельной работы",
        "Соединяем всё в HTTP-обработчике",
        "Проверка проекта",
    ],
    [
        opening_item(
            "Сервис, который переживает временный отказ",
            "Сервис заказа обращается к складу и при временной ошибке повторяет запрос. Если повторять без ограничения паузы, сотни обработчиков одновременно создают новую нагрузку. Если не ограничить число параллельных операций, память и соединения заканчиваются раньше, чем приходит ответ.",
            "Надёжность складывается из небольших правил: известный дедлайн, ограниченное число попыток, ограниченное число одновременных работ и явный статус для клиента. В проекте эти правила разложены по пакетам, чтобы каждое можно было проверить отдельно.",
        ),
        opening_item(
            "Что уже должно быть знакомо",
            "Понадобятся горутины, каналы, context, ошибки, интерфейсы и пакет net/http. Если эти темы ещё не проходились, сначала вернись к урокам 35–38 и 85–87.",
        ),
    ],
    prediction(
        "Где проверять отмену контекста",
        "Обработчик ждёт свободное место в ограничителе.",
        "select {\ncase sem <- struct{}{}:\n    return nil\ncase <-ctx.Done():\n    return ctx.Err()\n}",
        "Если контекст уже отменён, а место свободно, Go может выбрать любой готовый случай. Поэтому после получения места проверь ctx.Err() ещё раз перед началом работы.",
        "Обработчик уже занял место, а затем контекст отменился до начала работы. Что должен вернуть Acquire?",
        "ctx.Err(), не занимая место",
        "nil, потому что место уже получено",
        "Место ещё не передано работе. Если вернуть nil при отменённом контексте, работа начнётся вопреки отмене, а вызывающий код решит, что всё в порядке.",
        0,
    ),
    (
        "func Backoff(attempt int, base, limit time.Duration) time.Duration {\n    if attempt < 0 || base <= 0 || limit <= 0 { return 0 }\n    d := base\n    for i := 0; i < attempt && d < limit; i++ {\n        if d > limit/2 { return limit }\n        d *= 2\n    }\n    if d > limit { return limit }\n    return d\n}",
        "Функция удваивает паузу, пока не достигнет предела. Проверка d > limit/2 не даёт переполнить time.Duration на большом attempt. При attempt = 4, base = 100ms и limit = 1s цикл даст 200, 400, 800 и 1s.",
        "Почему цикл останавливается, когда d уже достигает предела?",
        "Дальнейшее удвоение только увеличит значение; предел уже достигнут.",
    ),
    case_study(
        "Повтор после 503",
        "Вышестоящий сервис вернул 503. Клиент повторил запрос через 100 мс и получил 503 снова. На третьей попытке пришёл 200. Сколько попыток и пауз было?",
        "Три попытки: первая, вторая после 100 мс и третья после 200 мс. Всего две паузы. Если считать паузы попытками, код сделает на одну попытку меньше, чем ожидает условие.",
    ),
    env="linux",
    setup=GO_SETUP,
)

lesson147["guide"] = [[
    "Почему нельзя повторять любые ошибки",
    "Повторять имеет смысл только то, что может измениться само. Ошибка формата JSON или 400 не исправится ожиданием. Повторная отправка платежа без ключа идемпотентности создаст второй платёж, поэтому клиент повторяет только безопасные операции.",
    "HTTP 503\nRetry-After: 1\n",
    "Заголовок Retry-After подсказывает паузу, но общий дедлайн и ограничение частоты всё равно важнее.",
    2,
], [
    "Файлы проекта в терминале",
    "Проект состоит из нескольких пакетов, поэтому редактор одного файла здесь не открывается. Правь подготовленные файлы в терминале, например nano internal/policy/policy.go. После выхода из nano запускай go test ./... из /lab. Каждое задание начинается с отдельной копии проекта, переносить файлы вручную не нужно.",
    "nano internal/policy/policy.go\ngo test ./...",
    "Для сохранения в nano нажми Ctrl+O и Enter, для выхода — Ctrl+X. Проверка сама записывает скрытый тест в нужный пакет.",
    1,
]]

backoff_answer = """package policy

import "time"

func Backoff(attempt int, base, limit time.Duration) time.Duration {
    if attempt < 0 || base <= 0 || limit <= 0 { return 0 }
    d := base
    for i := 0; i < attempt && d < limit; i++ {
        if d > limit/2 { return limit }
        d *= 2
    }
    if d > limit { return limit }
    return d
}"""

go_task(
    "backoff",
    "Пауза с пределом",
    "Создай пакет internal/policy в модуле example.test/relay. Объяви функцию Backoff(attempt int, base, limit time.Duration) time.Duration. Для attempt от 0 она возвращает base × 2 в степени attempt, но не больше limit. При attempt < 0, base <= 0 или limit <= 0 верни 0. Большой attempt не должен приводить к переполнению.\nПример\nBackoff(0, 100ms, 1s) → 100ms\nBackoff(3, 100ms, 1s) → 800ms\nBackoff(8, 100ms, 1s) → 1s",
    "Проверяй предел до умножения, чтобы не выйти за диапазон int64.",
    "Удваивай значение в цикле и не выходи за limit.",
    backoff_answer,
    "\n".join([
        "set -e",
        write("internal/policy/forge_test.go", '''package policy_test

import (
    "testing"
    "time"
    "example.test/relay/internal/policy"
)

func TestBackoff(t *testing.T) {
    ms := time.Millisecond
    cases := []struct{ n int; base, limit, want time.Duration }{
        {0, 100*ms, 1000*ms, 100*ms},
        {1, 100*ms, 1000*ms, 200*ms},
        {3, 100*ms, 1000*ms, 800*ms},
        {4, 100*ms, 1000*ms, 1000*ms},
        {90, time.Second, 30*time.Second, 30*time.Second},
        {0, 9, 2, 2},
        {1, 1<<62, 1<<63-1, 1<<63-1},
        {2, 3, 7, 7},
        {-1, 100*ms, 1000*ms, 0},
        {2, 0, 1000*ms, 0},
        {2, 100*ms, 0, 0},
    }
    for _, c := range cases {
        if got := policy.Backoff(c.n, c.base, c.limit); got != c.want {
            t.Fatalf("Backoff(%d,%v,%v)=%v, want %v", c.n, c.base, c.limit, got, c.want)
        }
    }
}'''),
        "go test -timeout=10s -count=1 ./internal/policy",
    ]),
    GO_SETUP,
    path="internal/policy/policy.go",
)

client_answer = """package upstream

import (
    "context"
    "net/http"
    "time"
)

func Fetch(ctx context.Context, c *http.Client, url string, attempts int, pause time.Duration) (int, error) {
    if attempts < 1 { attempts = 1 }
    if c == nil { c = http.DefaultClient }
    for i := 0; i < attempts; i++ {
        if err := ctx.Err(); err != nil { return 0, err }
        req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
        if err != nil { return 0, err }
        resp, err := c.Do(req)
        if err != nil { return 0, err }
        resp.Body.Close()
        code := resp.StatusCode
        if code != 502 && code != 503 && code != 504 || i == attempts-1 {
            return code, nil
        }
        if pause > 0 {
            timer := time.NewTimer(pause)
            select {
            case <-ctx.Done():
                timer.Stop()
                return 0, ctx.Err()
            case <-timer.C:
            }
        }
    }
    return 0, ctx.Err()
}"""

go_task(
    "client",
    "Клиент с повтором",
    "Создай пакет internal/upstream с функцией Fetch(ctx context.Context, c *http.Client, url string, attempts int, pause time.Duration) (int, error). Выполни GET через переданный клиент. Повторяй запрос только при кодах 502, 503 и 504, не больше attempts вызовов всего. Значение attempts меньше 1 считай одной попыткой. Тело каждого ответа закрывай до следующего вызова или возврата. Верни последний полученный HTTP-код и nil, если ответ получен. При ошибке соединения верни 0 и ошибку без повтора. Перед каждой попыткой и во время паузы учитывай ctx.\nПример\nОтветы 503, 502, 200 при attempts=3 → код 200, три обращения\nТри ответа 503 при attempts=2 → код 503, два обращения",
    "Ответ 503 — это полученный ответ, а не ошибка транспорта.",
    "После закрытия тела решай, повторять ли код; таймер паузы ждёт ctx.Done.",
    client_answer,
    "\n".join([
        "set -e",
        write("internal/policy/policy.go", backoff_answer),
        write("internal/upstream/forge_test.go", '''package upstream_test

import (
    "context"
    "fmt"
    "net/http"
    "net/http/httptest"
    "sync/atomic"
    "testing"
    "time"
    "example.test/relay/internal/upstream"
)

func TestFetch(t *testing.T) {
    var calls atomic.Int32
    codes := []int{503, 502, 200}
    srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        i := int(calls.Add(1)) - 1
        if i < len(codes) { w.WriteHeader(codes[i]) } else { w.WriteHeader(503) }
    }))
    defer srv.Close()
    code, err := upstream.Fetch(context.Background(), srv.Client(), srv.URL, 3, time.Millisecond)
    if err != nil || code != 200 || calls.Load() != 3 { t.Fatalf("code=%d err=%v calls=%d", code, err, calls.Load()) }
    calls.Store(0)
    always503 := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        calls.Add(1); w.WriteHeader(503)
    }))
    defer always503.Close()
    code, err = upstream.Fetch(context.Background(), always503.Client(), always503.URL, 2, time.Millisecond)
    if err != nil || code != 503 || calls.Load() != 2 { t.Fatalf("503 code=%d err=%v calls=%d", code, err, calls.Load()) }
    calls.Store(0)
    always := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        calls.Add(1); w.WriteHeader(404)
    }))
    defer always.Close()
    code, err = upstream.Fetch(context.Background(), always.Client(), always.URL, 4, time.Millisecond)
    if err != nil || code != 404 || calls.Load() != 1 { t.Fatalf("404 code=%d calls=%d", code, calls.Load()) }
    ctx, cancel := context.WithCancel(context.Background())
    cancel()
    code, err = upstream.Fetch(ctx, srv.Client(), srv.URL, 2, time.Millisecond)
    if err == nil || code != 0 { t.Fatalf("cancel code=%d err=%v", code, err) }
    for _,status:=range []int{400,429,500,504} {
        t.Run(fmt.Sprintf("HTTP_%d",status),func(t *testing.T) {
            var count atomic.Int32
            host:=httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter,r *http.Request){
                if count.Add(1)==1 {w.WriteHeader(status)} else {w.WriteHeader(201)}
            }))
            defer host.Close()
            got,e:=upstream.Fetch(context.Background(),host.Client(),host.URL,3,0)
            want,n:=status,int32(1)
            if status==504 { want,n=201,2 }
            if e!=nil || got!=want || count.Load()!=n { t.Fatalf("код %d, обращений %d, ошибка %v. Нужно %d и %d",got,count.Load(),e,want,n) }
        })
    }
    calls.Store(0)
    if got,e:=upstream.Fetch(context.Background(),always503.Client(),always503.URL,0,0); got!=503 || e!=nil || calls.Load()!=1 { t.Fatal("Нулевой бюджет означает одну попытку",got,e,calls.Load()) }
}'''),
        "go test -timeout=10s -count=1 ./internal/upstream",
    ]),
    GO_SETUP + "\n" + write("internal/policy/policy.go", backoff_answer),
    path="internal/upstream/client.go",
)

gate_answer = """package gate

import "context"

type Limiter struct {
    slots chan struct{}
}

func New(n int) *Limiter {
    if n < 1 { n = 1 }
    return &Limiter{slots: make(chan struct{}, n)}
}

func (l *Limiter) TryAcquire() bool {
    if l == nil || l.slots == nil { return false }
    select {
    case l.slots <- struct{}{}:
        return true
    default:
        return false
    }
}

func (l *Limiter) Acquire(ctx context.Context) error {
    if l == nil || l.slots == nil { return context.Canceled }
    if err := ctx.Err(); err != nil { return err }
    select {
    case l.slots <- struct{}{}:
        if err := ctx.Err(); err != nil {
            l.Release()
            return err
        }
        return nil
    case <-ctx.Done():
        return ctx.Err()
    }
}

func (l *Limiter) Release() {
    if l == nil || l.slots == nil { return }
    select {
    case <-l.slots:
    default:
    }
}"""

go_task(
    "gate",
    "Ограничитель параллельной работы",
    "Создай пакет internal/gate. Тип Limiter хранит ёмкость ограничителя. New(n int) *Limiter создаёт ограничитель; n меньше 1 считай равным 1. Метод TryAcquire() bool занимает место без ожидания. Метод Acquire(ctx context.Context) error ждёт место, но возвращает ctx.Err(), если контекст отменён или уже отменён; после получения места при уже отменённом контексте место нужно освободить. Метод Release() освобождает место; лишний вызов не должен паниковать. Одновременно занятых мест не больше ёмкости.\nПример\nNew(2): TryAcquire дважды → true, третий → false\nПосле Release следующий TryAcquire → true\nAcquire с отменённым ctx → ошибка без занятия места",
    "Буферизованный канал хранит занятые места; Release читает из него.",
    "В Acquire используй select по отправке и ctx.Done; проверь ctx после отправки.",
    gate_answer,
    "\n".join([
        "set -e",
        write("internal/policy/policy.go", backoff_answer),
        write("internal/gate/forge_test.go", '''package gate_test

import (
    "context"
    "testing"
    "time"
    "example.test/relay/internal/gate"
)

func TestLimiter(t *testing.T) {
    l := gate.New(2)
    if !l.TryAcquire() || !l.TryAcquire() { t.Fatal("два места должны быть свободны") }
    if l.TryAcquire() { t.Fatal("третье место занято") }
    l.Release()
    if !l.TryAcquire() { t.Fatal("после Release место свободно") }
    l.Release(); l.Release(); l.Release()
    if !l.TryAcquire() { t.Fatal("лишний Release не должен менять учёт в минус") }
    l.Release()
    l = gate.New(1)
    if err := l.Acquire(context.Background()); err != nil { t.Fatal(err) }
    ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
    defer cancel()
    done := make(chan error, 1)
    go func() { done <- l.Acquire(ctx) }()
    select {
    case err := <-done:
        if err == nil { t.Fatal("ожидание при занятом месте должно вернуть ошибку контекста") }
    case <-time.After(time.Second):
        t.Fatal("Acquire не проснулся после отмены")
    }
    l.Release()
    ctx2, cancel2 := context.WithCancel(context.Background())
    cancel2()
    if err := l.Acquire(ctx2); err != context.Canceled { t.Fatal("ожидалась отмена",err) }
    if !l.TryAcquire() { t.Fatal("Отменённый Acquire занял место") }
    l.Release()
    zero:=gate.New(0)
    if !zero.TryAcquire() || zero.TryAcquire() {t.Fatal("New(0) должен предоставить одно место")}
    got := 0
    l2 := gate.New(4)
    for i := 0; i < 40; i++ {
        if l2.TryAcquire() { got++ }
    }
    if got != 4 { t.Fatalf("занято %d мест при ёмкости 4", got) }
}'''),
        "go test -timeout=10s -count=1 ./internal/gate",
    ]),
    GO_SETUP + "\n" + write("internal/policy/policy.go", backoff_answer),
    path="internal/gate/gate.go",
)

api_answer = """package httpapi

import (
    "context"
    "io"
    "net/http"
    "time"
)

func New(limit int, timeout time.Duration, work func(context.Context) (string, error)) http.Handler {
    sem := make(chan struct{}, max(1, limit))
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        if r.URL.Path == "/health" {
            if r.Method != http.MethodGet { w.WriteHeader(http.StatusMethodNotAllowed); return }
            w.WriteHeader(http.StatusOK)
            io.WriteString(w, "ok")
            return
        }
        if r.URL.Path != "/work" {
            http.NotFound(w, r)
            return
        }
        if r.Method != http.MethodGet {
            w.WriteHeader(http.StatusMethodNotAllowed)
            return
        }
        select {
        case sem <- struct{}{}:
            defer func() { <-sem }()
        default:
            w.WriteHeader(http.StatusServiceUnavailable)
            io.WriteString(w, "busy")
            return
        }
        ctx := r.Context()
        if timeout > 0 {
            var cancel context.CancelFunc
            ctx, cancel = context.WithTimeout(ctx, timeout)
            defer cancel()
        }
        result, err := work(ctx)
        if err != nil {
            if ctx.Err() == context.DeadlineExceeded {
                w.WriteHeader(http.StatusGatewayTimeout)
                io.WriteString(w, "timeout")
                return
            }
            w.WriteHeader(http.StatusInternalServerError)
            io.WriteString(w, "error")
            return
        }
        w.WriteHeader(http.StatusOK)
        io.WriteString(w, result)
    })
}"""

api_check = "\n".join([
    "set -e",
    write("internal/policy/policy.go", backoff_answer),
    write("internal/httpapi/forge_test.go", '''package httpapi_test

import (
    "context"
    "errors"
    "io"
    "net/http"
    "net/http/httptest"
    "sync/atomic"
    "testing"
    "time"
    "example.test/relay/internal/httpapi"
)

func TestAPI(t *testing.T) {
    release := make(chan struct{})
    started := make(chan struct{})
    var calls atomic.Int32
    h := httpapi.New(1, 70*time.Millisecond, func(ctx context.Context) (string, error) {
        n := calls.Add(1)
        switch n {
        case 1:
            close(started)
            <-release
            return "ok", nil
        case 2:
            <-ctx.Done()
            return "", ctx.Err()
        default:
            return "", errors.New("bad")
        }
    })
    srv := httptest.NewServer(h)
    defer srv.Close()
    defer func(){ select { case <-release: default: close(release) } }()
    client := &http.Client{Timeout: 2*time.Second}
    resp, err := client.Get(srv.URL + "/health")
    if err != nil || resp.StatusCode != 200 { t.Fatalf("health %v %v", resp, err) }
    b, _ := io.ReadAll(resp.Body); resp.Body.Close()
    if string(b) != "ok" { t.Fatalf("health body %q", b) }
    done := make(chan int, 1)
    go func() {
        r, err := client.Get(srv.URL + "/work")
        if err != nil { done <- 0; return }
        io.Copy(io.Discard, r.Body); r.Body.Close(); done <- r.StatusCode
    }()
    select { case <-started: case <-time.After(2*time.Second): t.Fatal("GET /work не вызвал work") }
    r2, err := client.Get(srv.URL + "/work")
    if err != nil { t.Fatal(err) }
    b2, _ := io.ReadAll(r2.Body); r2.Body.Close()
    if r2.StatusCode != 503 || string(b2) != "busy" { t.Fatalf("busy %d %q", r2.StatusCode, b2) }
    close(release)
    if code := <-done; code != 200 { t.Fatalf("first %d", code) }
    r3, err := client.Get(srv.URL + "/work")
    if err != nil { t.Fatal(err) }
    b3, _ := io.ReadAll(r3.Body); r3.Body.Close()
    if r3.StatusCode != 504 || string(b3) != "timeout" { t.Fatalf("timeout %d %q", r3.StatusCode, b3) }
    r4, err := client.Get(srv.URL + "/work")
    if err != nil { t.Fatal(err) }
    io.Copy(io.Discard, r4.Body); r4.Body.Close()
    if r4.StatusCode != 500 { t.Fatalf("error %d", r4.StatusCode) }
    rr := httptest.NewRecorder()
    h.ServeHTTP(rr, httptest.NewRequest("POST", "/work", nil))
    if rr.Code != 405 { t.Fatalf("method %d", rr.Code) }
    rr = httptest.NewRecorder()
    h.ServeHTTP(rr, httptest.NewRequest("GET", "/missing", nil))
    if rr.Code != 404 { t.Fatalf("missing %d", rr.Code) }
}'''),
    "go test -timeout=8s -count=1 ./internal/httpapi",
])
go_task(
    "api",
    "HTTP-обработчик с дедлайном",
    "Создай пакет internal/httpapi с функцией New(limit int, timeout time.Duration, work func(context.Context) (string, error)) http.Handler. Ограничитель мест общий для всех запросов одного обработчика; limit меньше 1 считай равным 1. GET /health отвечает 200 и текстом ok без занятия места. GET /work пытается занять место без ожидания: при занятости верни 503 и текст busy. Иначе вызови work с контекстом запроса, ограниченным timeout, если timeout > 0. При ошибке work из-за истёкшего срока верни 504 и текст timeout, при другой ошибке — 500 и текст error. При успехе верни 200 и строку результата. Для не-GET верни 405; неизвестный путь — 404.\nПример\nЗанятая единственная операция: второй запрос получает 503 busy\nwork ждёт дольше timeout → 504 timeout\nwork вернул \"40\" → 200 40",
    "Ограничитель должен быть создан один раз до возврата HandlerFunc.",
    "Создай канал мест до возврата http.HandlerFunc; проверяй ctx.Err после work.",
    api_answer,
    api_check,
    GO_SETUP + "\n" + write("internal/policy/policy.go", backoff_answer),
    path="internal/httpapi/api.go",
)

# Entry and exam for lesson 147 are independent tasks, not copies of practice.
entry_answer = """package policy

import "time"

func Plan(attempts int, base, limit time.Duration) []time.Duration {
    if attempts < 1 || base <= 0 || limit <= 0 { return []time.Duration{} }
    out := make([]time.Duration, 0, attempts)
    d := base
    for i := 0; i < attempts; i++ {
        if d > limit { d = limit }
        out = append(out, d)
        if d >= limit { continue }
        if d > limit/2 { d = limit } else { d *= 2 }
    }
    return out
}"""
go_task(
    "entry",
    "План пауз",
    "Создай пакет internal/policy с функцией Plan(attempts int, base, limit time.Duration) []time.Duration. Верни срез длиной attempts с паузами base×2^i, ограниченными limit. При attempts <= 0, base <= 0 или limit <= 0 верни пустой не-nil срез. Большие attempts не должны переполнять time.Duration.\nПример\nPlan(4, 50ms, 300ms) → [50ms 100ms 200ms 300ms]\nPlan(0, 50ms, 300ms) → []",
    "Проверяй переполнение до умножения.",
    "Заполняй срез в цикле и ограничивай значение.",
    entry_answer,
    "\n".join([
        "set -e",
        write("internal/policy/forge_test.go", '''package policy_test
import ("testing"; "time"; "example.test/relay/internal/policy")
func TestPlan(t *testing.T) {
    ms:=time.Millisecond
    got:=policy.Plan(4,50*ms,300*ms)
    want:=[]time.Duration{50*ms,100*ms,200*ms,300*ms}
    if len(got)!=len(want){t.Fatal(got)}
    for i:=range want {if got[i]!=want[i]{t.Fatal(got)}}
    for _,n:=range []int{0,-2}{v:=policy.Plan(n,ms,10*ms);if v==nil||len(v)!=0{t.Fatal(v)}}
    for _,args:=range [][2]time.Duration{{0,1},{1,0},{-1,1},{1,-1}} {
        if result:=policy.Plan(3,args[0],args[1]); result==nil || len(result)!=0 { t.Fatal("Некорректная пауза",args,result) }
    }
    if out:=policy.Plan(2,1<<62,1<<63-1); len(out)!=2 || out[0]!=1<<62 || out[1]!=1<<63-1 { t.Fatal("Переполнение длительности",out) }
    v:=policy.Plan(80,ms,250*ms);if len(v)!=80||v[79]!=250*ms{t.Fatal(v)}
}'''),
        "go test -timeout=10s -count=1 ./internal/policy",
    ]),
    GO_SETUP,
    path="internal/policy/plan.go",
)

exam_answer = """package gate

import (
    "context"
    "sync"
)

func RunAll(ctx context.Context, limit int, jobs []func(context.Context) error) []error {
    if limit < 1 { limit = 1 }
    errs := make([]error, len(jobs))
    sem := make(chan struct{}, limit)
    var wg sync.WaitGroup
    for i, job := range jobs {
        if job == nil { continue }
        if err := ctx.Err(); err != nil { errs[i] = err; continue }
        wg.Add(1)
        go func(i int, job func(context.Context) error) {
            defer wg.Done()
            select {
            case sem <- struct{}{}:
                if err := ctx.Err(); err != nil {
                    <-sem
                    errs[i] = err
                    return
                }
                defer func() { <-sem }()
            case <-ctx.Done():
                errs[i] = ctx.Err()
                return
            }
            errs[i] = job(ctx)
        }(i, job)
    }
    wg.Wait()
    return errs
}"""
go_task(
    "exam",
    "Ограниченный запуск задач",
    "Создай пакет internal/gate с функцией RunAll(ctx context.Context, limit int, jobs []func(context.Context) error) []error. Запускай задачи параллельно, занимая свободные места, пока есть работа. Одновременно могут выполняться не более limit задач; limit меньше 1 считай равным 1. Верни срез ошибок той же длины и в том же порядке, что и jobs; nil-задача не выполняется и даёт nil. Если контекст отменён до получения места, верни ctx.Err() для этой позиции. После отмены контекста новые задачи не должны начинать работу.\nПример\nДве задачи с limit=1 выполняются по очереди\nОшибка второй задачи стоит в результате на позиции 1",
    "Сохрани позиции результата и используй WaitGroup.",
    "Перед запуском job жди место или ctx.Done; записывай в errs[i].",
    exam_answer,
    "\n".join([
        "set -e",
        write("internal/policy/policy.go", backoff_answer),
        write("internal/gate/forge_test.go", '''package gate_test
import ("context"; "errors"; "sync/atomic"; "testing"; "time"; "example.test/relay/internal/gate")
func TestRunAll(t *testing.T) {
    var active, peak atomic.Int32
    boom:=errors.New("boom")
    jobs:=make([]func(context.Context) error,5)
    for i:=range jobs {
        i:=i
        jobs[i]=func(ctx context.Context) error {
            n:=active.Add(1); defer active.Add(-1)
            for old:=peak.Load(); n>old; old=peak.Load(){ if peak.CompareAndSwap(old,n){break} }
            time.Sleep(10*time.Millisecond)
            if i==3{return boom}
            return nil
        }
    }
    errs:=gate.RunAll(context.Background(),2,jobs)
    if len(errs)!=5 || errs[3]!=boom || peak.Load()>2 { t.Fatalf("errs=%v peak=%d",errs,peak.Load()) }
    ctx,cancel:=context.WithCancel(context.Background());cancel()
    errs=gate.RunAll(ctx,1,jobs[:1])
    if len(errs)!=1 || errs[0]!=context.Canceled { t.Fatal("отмена",errs) }
    t.Run("Одновременная работа и порядок результатов",func(t *testing.T){
        started:=make(chan int,3)
        release:=make(chan struct{})
        defer func(){select {case <-release: default: close(release)}}()
        marker:=errors.New("первая")
        batch:=make([]func(context.Context) error,4)
        for _,id:=range []int{0,2,3} {
            batch[id]=func(context.Context)error{
                started<-id
                <-release
                if id==0 {return marker}
                return nil
            }
        }
        done:=make(chan []error,1)
        go func(){done<-gate.RunAll(context.Background(),2,batch)}()
        for i:=0;i<2;i++ {
            select { case <-started: case <-time.After(2*time.Second): t.Fatal("При limit=2 должны стартовать две задачи до завершения первой") }
        }
        close(release)
        select {
        case result:=<-done:
            if len(result)!=4 || result[0]!=marker || result[1]!=nil || result[2]!=nil || result[3]!=nil {t.Fatal("Нарушен порядок ошибок или обработка nil",result)}
        case <-time.After(2*time.Second): t.Fatal("После освобождения мест RunAll не завершился")
        }
    })
}'''),
        "go test -timeout=10s -count=1 ./internal/gate",
    ]),
    GO_SETUP + "\n" + write("internal/policy/policy.go", backoff_answer),
    path="internal/gate/run.go",
)


# ---------------------------------------------------------------------------
# 148 · Проект «Отчётность магазина»
# ---------------------------------------------------------------------------
lesson148 = add_lesson(
    148,
    "Продуктовая аналитика",
    "Проект · отчётность магазина",
    "Собери недельную выручку, когорты повторных покупок, сегменты клиентов и накопительный итог.",
    [
        "Одна строка orders — один заказ. Поле day содержит дату, client_id — номер клиента, amount — сумму в копейках. Деньги получены только у заказов со status = 'paid'. На исходных данных за неделю с понедельника 29 декабря шесть заказов, из них оплачены четыре. Их суммы 100, 300, 200 и 100 дают 700 копеек. Три оплаты принадлежат клиенту 1 и одна клиенту 3. Поэтому в одном отчёте нужны и count(*) для числа оплат, и count(DISTINCT client_id) для числа покупателей. Группируй по дате понедельника через date_trunc('week', day)::date. Номер недели без года может объединить разные периоды.",
        "Когорта объединяет покупателей по дате первой оплаты. Сначала оставь только оплаты и вычисли min(day) для каждого client_id. Теперь у каждого клиента одна строка. Для клиента 1 первая оплата прошла 1 января. Две оплаты 3 января попали в окно возврата с 2 по 4 января. В отчёте это один вернувшийся человек. Если соединить первую оплату со всеми повторными, две строки могут удвоить вес этого клиента. Подзапрос EXISTS отвечает на вопрос, есть ли хотя бы одна подходящая строка, сохраняя исходную единицу подсчёта.",
        "Считай данные полными по 6 января включительно, даже если за последний день нет заказов. Для возврата за три дня после первой оплаты нужны дни +1, +2 и +3. При старте 3 января это 4, 5 и 6 января. При старте 4 января не хватает 7 января, поэтому исключаем всю такую когорту, включая тех, кто уже успел вернуться. Иначе в выборку попадут только быстрые возвраты. Для метрики следующего дня нужен всего один день наблюдения, поэтому последняя допустимая первая оплата сдвигается на 5 января.",
        "Сегмент назначается клиенту по сумме его оплат за весь период. Например, две оплаты по 150 копеек дают 300. Это один покупатель regular. Если применить CASE к каждой строке до суммирования, обе покупки окажутся в small. Начни с суммы по client_id. Проверяй пороги сверху вниз, поскольку клиент с 1000 копеек подходит и под условие суммы от 300. После выбора сегмента можно группировать строки клиентов, считать их количество и складывать их суммы.",
        "За 1, 2 и 3 января дневная выручка равна 100, 0 и 600 копеек. Накопленная выручка составляет 100, 100 и 700. На первом шаге GROUP BY day сворачивает заказы в строки дней. На втором sum(revenue) OVER (ORDER BY day) оставляет каждую строку на месте и суммирует выручку с начала периода до текущей даты. Порядок внутри OVER управляет вычислением. Чтобы гарантировать порядок строк для получателя отчёта, отдельно задай ORDER BY day в конце запроса.",
        "День без оплат и день без заказов дают разные результаты. Если были только отмены, группе есть из чего сформироваться. FILTER убирает отмены внутри агрегата, а COALESCE заменяет отсутствующую сумму нулём. Если заказов не было вообще, строки за эту дату в отчёте нет. Для непрерывного календаря пришлось бы отдельно построить ряд дат и присоединить заказы. В этом проекте такой ряд не нужен. Если в расчёте возврата нет ни одного подходящего клиента, доля не определена. Возвращай NULL для общего процента. Ноль означает, что клиенты были, но никто не вернулся.",
    ],
    [
        "Недельная выручка и покупатели",
        "Когорта и окно возврата",
        "Неполные наблюдения",
        "Сегменты по сумме",
        "Накопительная выручка",
        "Границы и пустые данные",
    ],
    [
        opening_item(
            "Один отчёт для решений",
            "Руководитель магазина спрашивает, растёт ли выручка и возвращаются ли новые покупатели. На эти вопросы нельзя ответить одним числом: нужны разные разрезы, разные окна наблюдения и понятные определения.",
            "В проекте четыре запроса используют одну базу заказов. Каждый запрос решает отдельную задачу, но вместе они требуют аккуратно различать строки заказов, клиентов, даты и периоды.",
        ),
        opening_item(
            "Что проверить в начале",
            "Убедись, что понимаешь GROUP BY, FILTER, CTE, EXISTS и даты PostgreSQL. Если окно и когорта вызывают затруднение, вернись к урокам 91 и 92.",
        ),
    ],
    prediction(
        "Клиент с покупкой 6 января",
        "Выгрузка полна по 6 января. Клиент впервые заплатил 6 января.",
        "Окно возврата — три дня после первой покупки: 7, 8 и 9 января.",
        "В данных нет записей после 6 января. Отсутствие оплаты 7 января не значит, что клиент не вернётся: день ещё не наступил в выгрузке.",
        "Включать ли клиента с первой оплатой 6 января в расчёт трёхдневного возврата по данным до 6 января?",
        "Нет, окно ещё не наблюдается",
        "Да, раз оплат после нет",
        "Для наблюдаемого окна нужны все дни 7–9 января. По данным, обрезанным 6 января, знаменатель исказится.",
        0,
    ),
    (
        "SELECT day, coalesce(sum(amount) FILTER (WHERE status='paid'), 0) AS revenue\nFROM orders\nGROUP BY day\nORDER BY day;",
        "Если за день не было ни одной оплаты, сумма будет NULL. coalesce заменяет NULL нулём только после агрегации. FILTER относится к конкретной агрегатной функции, а не ко всему запросу.",
        "Что произойдёт с днём, где есть только отменённые заказы?",
        "GROUP BY сохранит день. После FILTER у суммы не останется значений, SUM вернёт NULL, а COALESCE заменит его нулём.",
    ),
    case_study('Пропущенная неделя', 'В отчёте за неделю нет строки для дня без оплат. Что проверить?', 'Если день есть в orders, GROUP BY day сохранит его. Пропуск строки означает, что отчёт строился не по orders или фильтр status=paid стоял в WHERE до группировки.'),
    env="pg",
)

lesson148["guide"] = [[
    "Порядок вычисления оконной функции",
    "Сначала выполняются FROM, WHERE и GROUP BY, затем оконные функции, затем ORDER BY и LIMIT. Поэтому окно, которое ссылается на выражение агрегата, должно стоять снаружи или использовать тот же уровень группировки. В примере считаем все заказы по дням, затем накапливаем их число.",
    "WITH daily AS (\n  SELECT day, count(*) AS orders_count\n  FROM orders GROUP BY day\n)\nSELECT day, sum(orders_count) OVER (ORDER BY day)\nFROM daily ORDER BY day;",
    "Оконная функция не сворачивает строки: каждая дата остаётся отдельной строкой с накопленным значением.",
    3,
]]

# Each snapshot is independent of the preceding standard SQL cases.
report_query = partial(sql, snapshots=(
    snapshot("(11,'Ada'),(12,'Ada'),(13,'Max'),(14,'Lin'),(15,'Eva'),(16,'Dan')",
        """(31,11,100,'paid','2026-01-03'),(32,11,200,'paid','2026-01-06'),
           (33,12,299,'paid','2026-01-03'),(34,12,50,'cancelled','2026-01-04'),
           (35,13,300,'paid','2026-01-03'),(36,13,699,'paid','2026-01-03'),
           (37,14,500,'paid','2026-01-05'),(38,14,300,'paid','2026-01-06'),
           (39,14,200,'paid','2026-01-06'),(40,15,700,'paid','2026-01-06'),
           (41,16,650,'paid','2026-01-04'),(42,16,400,'paid','2026-01-05')"""),
    snapshot("(21,'Ada'),(22,'Lin'),(23,'Max')",
        """(51,21,50,'new','2025-12-28'),(52,21,299,'paid','2025-12-29'),
           (53,21,1,'paid','2026-01-02'),(54,22,601,'paid','2026-01-03'),
           (55,22,399,'paid','2026-01-04'),(56,23,10,'new','2026-01-05')"""),
    snapshot("(31,'Eva')", "(61,31,300,'paid','2026-01-06')"),
))

report_query(
    "weekly",
    "Выручка по неделям",
    "В answer.sql верни по одной строке на каждую неделю, в которой есть хотя бы один заказ любого статуса. Выведи дату понедельника недели, число оплаченных заказов, сумму оплат в копейках и число различных клиентов с оплатой. Для недели только с неоплаченными заказами верни дату и три нуля. Сортируй по дате по возрастанию.\nПример\nЗаказы 1 и 3 января попадают в одну неделю с понедельником 2025-12-29. За эту неделю было 4 оплаты на 700 копеек от 2 покупателей.",
    "Сумму и количество покупателей ограничивай FILTER, но группируй все строки.",
    "date_trunc('week', day)::date даёт понедельник; coalesce(sum(...) FILTER (...),0).",
    "SELECT date_trunc('week',day)::date AS week, count(*) FILTER (WHERE status='paid') AS paid_orders, coalesce(sum(amount) FILTER (WHERE status='paid'),0) AS revenue, count(DISTINCT client_id) FILTER (WHERE status='paid') AS buyers FROM orders GROUP BY 1 ORDER BY 1;",
)

report_query(
    "cohorts",
    "Трёхдневное возвращение",
    "Для каждого покупателя найди дату первой оплаты. Включи только покупателей с первой оплатой не позже 3 января 2026 года. Клиент вернулся, если у него есть оплаченный заказ в один из дней с first_day+1 по first_day+3 включительно. По дате первой оплаты верни дату, размер когорты, число вернувшихся и процент вернувшихся, округлённый до двух знаков. Сортируй по дате.\nПример\nДля исходных данных клиент 1 оплатил первый заказ 1 января и два заказа 3 января. День +2 входит в окно. Засчитываем один возврат. Итог по когорте 1 января: размер 1, вернувшихся 1, 100.00.",
    "День +2 входит в окно +1…+3, а день +0 не входит.",
    "Сначала CTE first_buy, затем EXISTS по условиям day > d AND day <= d + 3.",
    "WITH first_buy AS (SELECT client_id,min(day) AS d FROM orders WHERE status='paid' GROUP BY client_id), observed AS (SELECT f.d, EXISTS(SELECT 1 FROM orders o WHERE o.client_id=f.client_id AND o.status='paid' AND o.day > f.d AND o.day <= f.d + 3) AS back FROM first_buy f WHERE f.d <= DATE '2026-01-03') SELECT d, count(*), count(*) FILTER (WHERE back), round(100.0*count(*) FILTER (WHERE back)/count(*),2) FROM observed GROUP BY d ORDER BY d;",
)

report_query(
    "segments",
    "Сегменты покупателей",
    "По оплаченным заказам посчитай для каждого клиента сумму amount. Клиент с суммой от 1000 входит в vip, от 300 до 999 — в regular, меньше 300 — в small. Клиенты без оплат в отчёт не входят. Верни сегмент, число клиентов и общую сумму оплат в сегменте. Сортируй по названию сегмента по возрастанию.\nПример\nКлиент с оплатами 200 и 200 попадёт в regular с суммой 400. Два клиента по 150 дадут small: 2 клиента, сумма 300.",
    "Суммируй по клиенту до применения CASE.",
    "Сделай CTE totals, затем CTE с CASE и сгруппируй снаружи.",
    "WITH totals AS (SELECT client_id,sum(amount) AS total FROM orders WHERE status='paid' GROUP BY client_id), seg AS (SELECT CASE WHEN total>=1000 THEN 'vip' WHEN total>=300 THEN 'regular' ELSE 'small' END AS segment, total FROM totals) SELECT segment,count(*),sum(total) FROM seg GROUP BY segment ORDER BY segment;",
)

report_query(
    "running",
    "Накопительная выручка",
    "Для каждой даты, встречающейся в orders, верни день, выручку по оплаченным заказам этой даты и накопительную выручку всех оплаченных заказов с начала истории до этого дня включительно. Дни без оплат сохраняй с нулевой дневной выручкой. Сортируй по дню.\nПример\nНа исходных данных строки (2026-01-01,100,100), (2026-01-02,0,100), (2026-01-03,600,700).",
    "Сначала получи одну строку на день, затем примени оконную сумму.",
    "WITH daily AS (...) SELECT day, revenue, sum(revenue) OVER (ORDER BY day).",
    "WITH daily AS (SELECT day, coalesce(sum(amount) FILTER (WHERE status='paid'),0) AS revenue FROM orders GROUP BY day) SELECT day,revenue,sum(revenue) OVER (ORDER BY day) FROM daily ORDER BY day;",
)

report_query(
    "entry",
    "Новые покупатели по неделям",
    "В answer.sql выведи по одной строке на неделю, в которой есть первая оплата хотя бы у одного клиента. Первая оплата клиента — минимальная дата его заказа со статусом paid. Верни дату понедельника недели и число клиентов, чья первая оплата попала в эту неделю. Сортируй по дате.\nПример\nЕсли двое клиентов впервые заплатили 1 января, а один 3 января, все трое попадут в неделю с понедельником 2025-12-29; результат — одна строка с числом 3.",
    "Сначала найди одну дату на клиента, затем группируй по неделе.",
    "CTE с GROUP BY client_id и min(day), снаружи date_trunc и count(*).",
    "WITH f AS (SELECT client_id,min(day) AS d FROM orders WHERE status='paid' GROUP BY client_id) SELECT date_trunc('week',d)::date,count(*) FROM f GROUP BY 1 ORDER BY 1;",
)

report_query(
    "exam",
    "Возврат на следующий день",
    "Верни одним числом общий процент покупателей, которые заплатили хотя бы один раз ровно на следующий календарный день после своей первой оплаты. Учитывай каждого покупателя с первой оплатой не позже 5 января 2026 года один раз. Статус оплаты — paid. Оплаты 6 января могут быть возвратом. Округли процент до двух знаков. Если подходящих покупателей нет, верни NULL.\nПример\nЕсли из двух наблюдаемых покупателей вернулся один, результат 50.00.",
    "Ограничь наблюдаемость первой даты, а не даты возврата.",
    "first_buy с min(day), EXISTS по day=d+1, условие d <= DATE '2026-01-05'.",
    "WITH f AS (SELECT client_id,min(day) AS d FROM orders WHERE status='paid' GROUP BY client_id), o AS (SELECT EXISTS(SELECT 1 FROM orders x WHERE x.client_id=f.client_id AND x.status='paid' AND x.day=f.d+1) AS back FROM f WHERE f.d <= DATE '2026-01-05') SELECT round(100.0*avg(back::int),2) FROM o;",
)


# ---------------------------------------------------------------------------
# 149 · Проект «Выпуск и откат»
# ---------------------------------------------------------------------------
release_tool = r'''#!/bin/bash
set -eu
case "${1:-}" in
  status)
    current=$(cat current)
    echo "active=$current"
    cat "releases/$current"
    ;;
  history) cat releases.log ;;
  probe)
    target=${2:-$(cat current)}
    case "$target" in v1|v2|v3|v4) ;; *) echo "Укажи версию v1…v4"; exit 2;; esac
    echo "$target" >> probes.log
    echo "probe ${2:-active} $target" >> actions.log
    if grep -qx 'catalog=ready' "releases/$target" && grep -qx 'schema=2' "releases/$target"; then
      echo "$target /catalog 200"
    else
      echo "$target /catalog 503"
      exit 1
    fi
    ;;
  check)
    target=${2:-}
    case "$target" in v1|v2|v3|v4) ;; *) echo "Укажи версию v1…v4"; exit 2;; esac
    echo "check $target" >> actions.log
    if grep -qx 'tests=pass' "checks/$target"; then
      echo "$target tests passed"
    else
      echo "$target tests failed"
      exit 1
    fi
    ;;
  switch)
    case "${2:-}" in v1|v2|v3|v4) ;; *) echo "Укажи версию v1…v4"; exit 2;; esac
    current=$(cat current)
    echo "switch $2" >> actions.log
    echo "$2" > current.new
    mv current.new current
    echo "$current -> $2" >> releases.log
    echo "active=$2"
    ;;
  *) echo 'Команды: status, history, probe [версия], check версия, switch версия'; exit 2;;
esac'''
release_setup = "\n".join([
    write("release", release_tool),
    "chmod +x release",
    "mkdir releases checks",
    write("releases/v1", "catalog=ready\nschema=2"),
    write("releases/v2", "catalog=missing\nschema=2"),
    write("releases/v3", "catalog=ready\nschema=2"),
    write("releases/v4", "catalog=ready\nschema=2"),
    write("checks/v1", "tests=pass"),
    write("checks/v2", "tests=pass"),
    write("checks/v3", "tests=pass"),
    write("checks/v4", "tests=fail"),
    write("current", "v2"),
    write("releases.log", "initial -> v1\nv1 -> v2"),
    "touch probes.log actions.log",
])

lesson149 = add_lesson(
    149,
    "Git · выпуск",
    "Проект · выпуск и откат",
    "Собери проверяемый конвейер выпуска: тесты, проверка кандидата, атомарное переключение и аудит версии.",
    [
        "Артефакт выпуска — подготовленная версия программы, которую можно проверить и установить без повторной сборки. Здесь её представляет файл releases/vN с двумя свойствами. Каталог работает при catalog=ready и schema=2. Файл current хранит номер активной версии. Выполни ./release status и сравни его с ./release history. В начале лаборатории активна v2, а в истории виден переход с v1 на v2. Стенд моделирует выпуск локальными файлами. Числа 200 и 503 печатает утилита по содержимому файла. Реальные HTTP-запросы ты отправишь в проекте Nginx.",
        "Команда ./release check v3 читает сохранённый результат тестов checks/v3. Команда ./release probe v3 оценивает готовность именно этого кандидата. Без аргумента ./release probe берёт версию из current и проверяет активный каталог. Попробуй сравнить v2 и v4. У v2 тесты успешны, но каталог недоступен. У v4 каталог открывается, но тесты провалены. Для выпуска требуются обе проверки. После каждой команды код завершения можно увидеть через echo $?.",
        "Переключение активной версии должно быть атомарным для читателей. Сначала запиши новый номер во временный файл рядом, затем переименуй его через mv в current. В пределах одной файловой системы переименование заменяет имя одной операцией. Открытый ранее процесс продолжает видеть старый объект, а новый читатель получает новый. Если записать current напрямую через >, читатель между усечением и записью может увидеть пустой файл.",
        "До переключения достаточно остановить скрипт при отказе. После переключения остановка оставит пользователей на сломанной версии. Сохрани значение current заранее. Если активный каталог недоступен, верни предыдущую версию командой switch и проверь её без аргумента. Даже при успешном откате сам выпуск провалился. Верни ненулевой код, иначе следующий шаг автоматизации сочтёт кандидата установленным. В Bash условие if позволяет обработать отказ явно даже при set -e. Одиночная команда под set -e завершила бы скрипт до отката.",
        "В releases.log записываются переходы, а в actions.log — вызовы check, probe и switch. Если в журнале есть переход на v3, за которым следует откат на v1, последней активной версией должна быть v1. Поиск v3 по всему журналу не обнаружит ошибочно оставленный current. Сравнивай именно конец последней строки. Для аудита без побочных эффектов прочитай свойства файла версии напрямую. Вызов probe оставил бы новую запись в журнале действий.",
        "Проверка проекта запускает твои скрипты в отдельных копиях стенда. Поэтому нельзя рассчитывать на текущую версию из своей лаборатории или на оставшиеся файлы. Скрипт получает версию аргументом или читает current внутри копии. Не печатай лишний текст в стандартный вывод проверок: успешный код возврата важнее текста. Для диагностики выводи короткую строку с версией и результатом.",
    ],
    [
        "Кандидаты и наблюдаемое поведение",
        "Два независимых шага проверки",
        "Атомарное переключение",
        "Скрипт выпуска и остановка на ошибке",
        "Аудит после выпуска",
        "Проверка скриптов в копии стенда",
    ],
    [
        opening_item(
            "Выпуск, который можно остановить",
            "На стенде активна версия v2: процесс работает, но каталог пуст. Рядом лежат четыре версии, у каждой свой набор проверок. Задача дежурного — не просто переключить файл, а не пропустить следующую неисправную версию.",
            "Версия считается готовой только после проверки тестов и поведения. Активная версия меняется атомарно, а решение о переключении сохраняется в журнале. Если проверка не прошла, выпуск останавливается и текущая версия остаётся работать.",
        ),
        opening_item(
            "Что понадобится",
            "Нужны основы Bash: код возврата, переменные, перенаправления и mv. Повтори уроки 31, 62 и 104, если эти команды ещё не стали привычными.",
        ),
    ],
    prediction(
        "Порядок шагов выпуска",
        "Кандидат прошёл check, но ещё не проверен probe.",
        "./release check v3 && ./release switch v3",
        "Цепочка остановится при ошибке check, но пропустит probe. Проверка поведения до переключения может отличить рабочий артефакт от формально собранного.",
        "Почему одного check недостаточно перед переключением?",
        "check проверяет тесты, но не обязательно поведение каталога; нужны оба сигнала",
        "check и probe всегда дают одинаковый результат",
        "Проверки отвечают на разные вопросы. На стенде v4 проходит probe, но не check, а v2 проходит check, но не probe.",
        0,
    ),
    (
        "set -eu\n./release check v3\n./release probe v3",
        "Запусти этот фрагмент в скрипте. Если check завершится ошибкой, set -e остановит скрипт до probe. Здесь переключения ещё нет, и возвращать прежнюю версию не нужно.",
        "Что произойдёт, если check v4 вернёт 1 в скрипте с set -e?",
        "Скрипт завершится с ненулевым кодом, не выполняя probe и switch. Активная версия останется прежней.",
    ),
    case_study('Откат после выпуска', 'Новая версия прошла check и probe, но после switch активный каталог не открылся. Что делать?', 'Вернуть сохранённую предыдущую версию, проверить active probe и только потом разбирать расхождение между проверкой кандидата и работой на месте.'),
    env="linux",
    setup=release_setup,
)

lesson149["guide"] = [[
    "Почему switch не должен делать скрипт сам",
    "Инструмент switch в этом стенде выполняет одну операцию. Скрипт выпуска отвечает за порядок проверок, сохранение старой версии и запись результата. Если смешать это в одном инструменте, откатиться на прежнюю версию станет сложнее.",
    "./release probe v2 || echo 'v2 не готова'\n./release check v4 || echo 'v4 не прошла тесты'",
    "Код 1 — нормальный результат неудачной проверки. Ошибка в самом инструменте имеет другой код и не должна считаться проверкой.",
    2,
]]


def release_task(slug, title, goal, note, hint, answer, check, setup="", file="", starter=""):
    task(slug, title, goal, note, hint, answer, check, setup, file=file, starter=starter)


guard149 = "\n".join([
    "set -e",
    write("/tmp/expected-release", release_tool),
    "cmp release /tmp/expected-release",
    "test -x release",
    "for v in v1 v2 v3 v4; do",
    "  catalog=ready; verdict=pass",
    "  if [ \"$v\" = v2 ]; then catalog=missing; fi",
    "  if [ \"$v\" = v4 ]; then verdict=fail; fi",
    "  diff -u <(echo catalog=$catalog; echo schema=2) releases/$v",
    "  diff -u <(echo tests=$verdict) checks/$v",
    "done",
])

release_task(
    "inspect",
    "Отчёт о кандидатах",
    "В /lab активна сломанная версия v2. Проверь кандидатов v1, v2, v3 и v4 командой ./release probe ВЕРСИЯ в этом порядке и запиши строки вывода в candidates.txt. Отказ проверки не должен останавливать сбор отчёта: сохрани и строки с 503. Не переключай активную версию. Проверка смотрит на четыре последние пробы.\nПример\nВ candidates.txt четыре строки\nv1 /catalog 200\nv2 /catalog 503\nv3 /catalog 200\nv4 /catalog 200",
    "Ожидаемый отказ каталога возвращает код 1. Продолжай после него, но не скрывай ошибки запуска утилиты.",
    "Записывай вывод в файл в порядке v1, v2, v3, v4.",
    "set -eu\nfor v in v1 v2 v3 v4; do\n    ./release probe \"$v\" || test \"$?\" = 1\ndone > candidates.txt",
    guard149 + """
test "$(cat current)" = v2
diff <(printf 'v1 /catalog 200\\nv2 /catalog 503\\nv3 /catalog 200\\nv4 /catalog 200\\n') candidates.txt
diff -u <(printf '%s\\n' v1 v2 v3 v4) <(tail -n 4 probes.log)
diff -u <(echo 'initial -> v1'; echo 'v1 -> v2') releases.log""",
)

broken_gate_149 = """#!/bin/bash
# Сейчас скрипт пропускает ошибки проверки. Исправь его.
./release check "$1"
./release switch "$1"
./release probe"""
release_task(
    "gate",
    "Конвейер без ложного выпуска",
    "Подготовь Bash-скрипт deploy, который запускают как bash deploy ВЕРСИЯ. Считай версию из current перед выпуском. Сначала выполни ./release check для кандидата, затем ./release probe для него же. Только после обеих успешных проверок переключи активную версию и проверь её без номера версии. При отказе до переключения остановись сразу, сохрани current и верни ненулевой код. Если проверка активного каталога после switch провалилась, переключись обратно на сохранённую версию, проверь её через ./release probe без аргумента и верни ненулевой код. Выполняй каждое действие ровно один раз. Сохрани оба перехода в истории. Запускай команды из текущего каталога. Проверка выполняется в отдельной копии стенда.\nПример\nПри active=v1: bash deploy v2 завершится ошибкой, v1 останется активной\nbash deploy v4 остановится на check\nbash deploy v3 переключит на v3 и проверит активный каталог",
    "Стенд имитирует отказ уже после переключения. Для этого шага обработай ненулевой код явно.",
    "Сохрани текущую версию перед switch; после switch проверь probe без аргумента.",
    """#!/bin/bash
set -eu
target=${1:?Укажи версию}
previous=$(cat current)
./release check "$target"
./release probe "$target"
./release switch "$target"
if ! ./release probe; then
    ./release switch "$previous"
    ./release probe
    exit 1
fi""",
    guard149 + """
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r deploy release releases checks "$dir"
cd "$dir"
mv release tool
cat > release <<'WRAPPER'
#!/bin/bash
if [ "$1" = probe ] && [ "$#" = 1 ] && [ "$(cat current)" = "$FAIL_ACTIVE" ]; then
    echo "probe active $(cat current)" >>actions.log
    echo "$(cat current) /catalog 503"
    exit 1
fi
exec ./tool "$@"
WRAPPER
chmod +x release
scenario() {
    local old=$1 target=$2 failure=$3 expected=$4 final=$5 result=0
    shift 5
    echo "$old" > current
    echo "initial -> $old" > releases.log
    : > actions.log
    : > probes.log
    echo "Выпуск $old -> $target, отказ активной версии: $failure"
    FAIL_ACTIVE=$failure bash deploy "$target" || result=$?
    if [ "$expected" = ok ]; then
        test "$result" = 0 || { echo 'Исправный кандидат отклонён'; exit 1; }
    else
        test "$result" != 0 || { echo 'После отказа нужен ненулевой код'; exit 1; }
    fi
    diff -u <(printf '%s\\n' "$@") actions.log
    diff -u <(echo "$final") current
    diff -u <(echo "initial -> $old"; awk -v v="$old" '$1=="switch"{print v " -> " $2; v=$2}' actions.log) releases.log
}
scenario v1 v4 '' fail v1 'check v4'
scenario v1 v2 '' fail v1 'check v2' 'probe v2 v2'
scenario v1 v3 '' ok v3 'check v3' 'probe v3 v3' 'switch v3' 'probe active v3'
scenario v3 v1 '' ok v1 'check v1' 'probe v1 v1' 'switch v1' 'probe active v1'
scenario v1 v3 v3 fail v1 'check v3' 'probe v3 v3' 'switch v3' 'probe active v3' 'switch v1' 'probe active v1'
scenario v3 v1 v1 fail v3 'check v1' 'probe v1 v1' 'switch v1' 'probe active v1' 'switch v3' 'probe active v3'
""",
    file="deploy",
    starter=broken_gate_149,
)

release_task(
    "restore",
    "Вернуть рабочий каталог",
    "Активная версия v2 не отдаёт каталог. Проверь кандидата v3 командой ./release probe v3 до переключения, затем переключись на него через ./release switch v3. После переключения проверь активный каталог без указания версии и сохрани его вывод в after.txt. Не редактируй файлы версий, releases.log и программу release вручную. История должна пополниться ровно одним переходом v2 -> v3.\nПример\nПосле восстановления ./release status показывает active=v3 и catalog=ready\nВ after.txt строка v3 /catalog 200",
    "Сначала проверка кандидата, потом переключение, потом проверка активного адреса.",
    "Три команды: probe v3, switch v3, probe > after.txt.",
    "./release probe v3\n./release switch v3\n./release probe > after.txt",
    guard149 + """
test "$(cat current)" = v3
diff -u <(echo 'initial -> v1'; echo 'v1 -> v2'; echo 'v2 -> v3') releases.log
diff -u <(echo 'v3 /catalog 200') after.txt
awk '/^probe v3 v3$/ {p=1} /^switch v3$/ && p {s=1} /^probe active v3$/ && s {ok=1} END {exit !ok}' actions.log""",
)

release_task(
    "verify",
    "Скрипт аудита",
    "Подготовь Bash-скрипт verify без аргументов. Он должен возвращать 0, только если: активная версия указана в current; её файл существует и проходит проверки каталога и совместимости; последняя строка releases.log заканчивается на \"-> <активная версия>\". Проверяй только чтением, без вызова probe и без изменения журналов. Нужны строки catalog=ready и schema=2. При любом нарушении верни ненулевой код. Скрипт проверяется на копиях стенда с разными состояниями.\nПример\nДля исправного стенда с active=v3 скрипт возвращает 0\nЕсли current указывает на v2, скрипт возвращает ненулевой код",
    "Не запускай probe, который сам добавляет строки в журнал во время аудита: проверяй файлы и журнал чтением.",
    "Прочитай current, проверь grep по releases/$v и последнюю строку releases.log.",
    """#!/bin/bash
set -eu
v=$(cat current)
grep -qx 'catalog=ready' "releases/$v"
grep -qx 'schema=2' "releases/$v"
tail -n 1 releases.log | grep -q -- "-> $v$" """,
    guard149 + """
test -s verify
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r verify release releases checks current releases.log probes.log actions.log "$dir"
cd "$dir"
echo v3 > current; echo 'v2 -> v3' >> releases.log
bash verify
echo v2 > current; echo 'v3 -> v2' >> releases.log
if bash verify; then echo 'Плохая версия принята'; exit 1; fi
echo v3 > current
if bash verify; then echo 'История не совпала с active'; exit 1; fi
echo 'v2 -> v3' >> releases.log
echo 'schema=1' > releases/v3
echo 'catalog=ready' >> releases/v3
if bash verify; then echo 'Несовместимая схема'; exit 1; fi
rm releases/v3
if bash verify; then echo 'Отсутствует файл версии'; exit 1; fi
echo v1 > current; echo 'v3 -> v1' >> releases.log
bash verify
test ! -s actions.log && test ! -s probes.log || { echo 'Аудит изменил журнал действий'; exit 1; }""",
    file="verify",
    starter="#!/bin/bash\n# Проверь active, файл релиза и последнюю строку истории\n",
)

release_entry = """#!/bin/bash
set -eu
target=${1:?}
./release check "$target" >/dev/null
echo "preflight $target ok" """
release_task(
    "entry",
    "Предварительная проверка",
    "Подготовь Bash-скрипт preflight, который принимает версию аргументом, запускает только ./release check и при успехе печатает одну строку preflight ВЕРСИЯ ok. При ошибке проверки верни ненулевой код и не меняй current. Скрипт проверяется на копии стенда.\nПример\nbash preflight v3 → код 0 и строка preflight v3 ok\nbash preflight v4 → ненулевой код",
    "Проверка не должна переключать версию.",
    "Используй ./release check \"$1\" и set -eu.",
    release_entry,
    guard149 + """
test -s preflight
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r preflight release releases checks current releases.log probes.log actions.log "$dir"
cd "$dir"
for v in v3 v2; do
    bash preflight "$v" > actual
    diff -u <(echo "preflight $v ok") actual
done
if bash preflight v4; then echo 'Плохие тесты прошли'; exit 1; fi
diff -u <(echo 'check v3'; echo 'check v2'; echo 'check v4') actions.log
test "$(cat current)" = v2""",
    file="preflight",
    starter="#!/bin/bash\n# Запусти проверку версии из первого аргумента\n",
)

release_exam = """#!/bin/bash
set -eu
target=${1:?}
./release probe "$target" >/dev/null
if [ "$(cat current)" != "$target" ]; then ./release switch "$target" >/dev/null; fi
echo "switched $target" """
release_task(
    "exam",
    "Безопасное переключение",
    "Подготовь Bash-скрипт switch-safe, который принимает версию аргументом. Он должен проверить кандидата через ./release probe, затем переключиться и напечатать строку switched ВЕРСИЯ. При неудачной проверке верни ненулевой код без переключения. При повторном запросе активной версии снова выполни probe и напечатай ту же строку успеха, но не вызывай switch и не добавляй переход в журнал. Выполняй каждую требуемую команду один раз, без дополнительных проверок.\nПример\nbash switch-safe v3 переключает на v3\nbash switch-safe v2 завершается ошибкой и оставляет current прежним",
    "Проверяй код возврата probe до switch.",
    "Последовательные команды probe, switch и echo с set -eu.",
    release_exam,
    guard149 + """
test -s switch-safe
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r switch-safe release releases checks current releases.log probes.log actions.log "$dir"
cd "$dir"
echo v1 > current
echo 'initial -> v1' > releases.log
if bash switch-safe v2; then echo 'Плохая версия переключена'; exit 1; fi
test "$(cat current)" = v1
for v in v3 v3 v1; do
    bash switch-safe "$v" > actual
    diff -u <(echo "switched $v") actual
    diff -u <(echo "$v") current
done
diff -u <(echo 'initial -> v1'; echo 'v1 -> v3'; echo 'v3 -> v1') releases.log
diff -u <(printf '%s\\n' 'probe v2 v2' 'probe v3 v3' 'switch v3' 'probe v3 v3' 'probe v1 v1' 'switch v1') actions.log""",
    file="switch-safe",
    starter="#!/bin/bash\n# Проверь кандидата и переключись только после успеха\n",
)

# ---------------------------------------------------------------------------
# 150 · Проект «Каталог за Nginx»
# ---------------------------------------------------------------------------
origin150 = """from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import json
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        data=json.dumps(dict(path=self.path,host=self.headers.get('Host'),
            request=self.headers.get('X-Request-ID'),ip=self.headers.get('X-Real-IP'))).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length','0')))
        self.send_response(501); self.end_headers()
ThreadingHTTPServer(('127.0.0.1',9000),H).serve_forever()"""
nginx_conf = """daemon off;
master_process off;
worker_processes 1;
error_log stderr error;
pid nginx.pid;
events { worker_connections 128; }
http {
    access_log off;
    client_body_temp_path body;
    proxy_temp_path proxy;
    fastcgi_temp_path fcgi;
    uwsgi_temp_path uwsgi;
    scgi_temp_path scgi;
    server {
        listen 127.0.0.1:8080;
        server_name _;
        include routes.conf;
    }
}"""
proxy150_base = (
    write("origin.py", origin150) + "\n" + write("nginx.conf", nginx_conf) + """
mkdir assets
echo release-17 > assets/build.txt
nohup python3 origin.py </dev/null >origin.log 2>&1 &
echo $! > origin.pid
for i in {1..30}; do curl -fs http://127.0.0.1:9000/ >/dev/null && break; sleep .1; done
curl -fs http://127.0.0.1:9000/ >/dev/null
"""
)

def nginx_check(test):
    return (
        """set -eu
nginx -t -q -e stderr -p "$PWD/" -c nginx.conf
nginx -e stderr -p "$PWD/" -c nginx.conf >proxy.log 2>&1 &
pid=$!
trap 'kill -QUIT "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for i in {1..40}; do curl -s http://127.0.0.1:8080/ >/dev/null && break; sleep .05; done
kill -0 "$pid" || { cat proxy.log; exit 1; }
python3 - <<'HTTP_CHECK'
import httpx,re,json
c=httpx.Client(base_url='http://127.0.0.1:8080',trust_env=False,timeout=2)
def read(url,**opts):
    r=c.get(url,**opts)
    assert r.status_code==200, (url,r.status_code,r.text[:200])
    return r
"""
        + test
        + "\nHTTP_CHECK"
    )


lesson150 = add_lesson(
    150,
    "Сеть · проект",
    "Проект · каталог за Nginx",
    "Собери маршруты, заголовки, проверку номера заказа и журнал запросов вокруг одного Nginx.",
    [
        "Nginx принимает запрос на порту 8080 и выбирает обработчик по пути. Для /health достаточно локального ответа 200. Он подтверждает работоспособность прокси, но ничего не говорит о состоянии сервиса на порту 9000. Для /assets/build.txt Nginx читает файл с диска. Директива root добавляет к корневому каталогу весь путь запроса. С root /lab получится /lab/assets/build.txt. Директива alias заменяет совпавший префикс. Например, при location /files/ и alias /lab/assets/ тот же файл доступен как /files/build.txt.",
        "Для /api/orders/17?full=1 сравни две записи в location /api/. При proxy_pass http://127.0.0.1:9000; приложение увидит весь исходный путь. Если после порта указать /v2/, получим /v2/orders/17?full=1. Даже один слеш после порта задаёт замену префикса, и тогда приложение получит /orders/17?full=1. Путь /api без завершающего слеша требует отдельного решения. Для проксируемого префикса /api/ Nginx может ответить перенаправлением на /api/. Если по контракту требуется 404, задай точное правило location = /api.",
        "При проксировании важно, что upstream увидит в Host. По умолчанию это адрес назначения 127.0.0.1:9000, а не домен клиента. Переменная $host содержит имя из запроса без порта. Заголовок X-Request-ID удобно генерировать на краю через $request_id и передавать в приложение, а также возвращать клиенту через add_header. Тогда один идентификатор связывает запись в журнале прокси, лог приложения и ответ пользователю. Заголовок X-Real-IP должен содержать адрес прямого TCP-клиента $remote_addr, а не присланное клиентом значение.",
        "Nginx выбирает location по пути без параметров запроса. Сначала он ищет точное совпадение (=), затем запоминает самый длинный подходящий префикс. В этой плоской конфигурации, если у префикса нет ^~, Nginx проверяет регулярные выражения по порядку. Первое совпадение побеждает. Если совпадений нет, используется сохранённый префикс. Например, location ~ ^/items/[0-9]+$ принимает /items/12?lang=ru, но пропускает /items/12/edit в обработчик префикса /items/. Символы ^ и $ ограничивают начало и конец пути. В таком регулярном location используй proxy_pass без части URI, чтобы передать исходный запрос.",
        "Журнал запросов показывает, что произошло на краю. Формат задаётся директивой log_format с именем, например forge. В строку полезно включить $request_id, $status и $request_uri. Директива access_log access.log forge включает запись в файл относительно префикса Nginx. В этом стенде `access_log off;` уже стоит в блоке http: замени его на access_log access.log forge; и объяви формат до server. После запуска и остановки Nginx файл содержит одну строку на каждый запрос.",
        "Проверки запускают Nginx заново с твоей конфигурацией. Не оставляй собственный процесс на 8080: перед проверкой останови его через kill -QUIT \"$(cat nginx.pid)\" или не запускай вручную вовсе. Команда nginx -t проверяет синтаксис, но не поведение. Для ручной проверки запусти Nginx с -p \"$PWD/\" -c nginx.conf и отправляй curl -i на 127.0.0.1:8080. Ответ приложения сравни с прямым запросом на 127.0.0.1:9000.",
        "В проекте четыре независимых шага. Сначала настрой маршруты и статику, затем проверь заголовки, ограничь формат номера заказа и настрой журнал. При диагностике сравни запрос клиента, поле path в ответе приложения и строку access.log. Если запрос завершился в самом Nginx, обращения к приложению не будет.",
    ],
    [
        "Локальный ответ и файлы на диске",
        "Как proxy_pass меняет путь",
        "Заголовки и идентификатор запроса",
        "Префикс и регулярное выражение",
        "Журнал запросов",
        "Проверка и отладка",
        "Четыре шага проекта",
    ],
    [
        opening_item(
            "Запрос проходит несколько слоёв",
            "Покупатель открывает каталог. Браузер подключается к Nginx, тот либо отвечает сам, либо читает файл, либо передаёт запрос приложению. Ошибка может возникнуть на любом из этих шагов, поэтому важно понимать, какой слой сформировал ответ.",
            "Прокси скрывает внутренний порт приложения и добавляет заголовки. Проверять нужно одновременно и то, что видит клиент, и то, что получило приложение.",
        ),
        opening_item(
            "Подготовка",
            "Понадобятся уроки 32 и 118 про Nginx, а также 10 и 81 про HTTP. Сервис уже запущен. В ответе он показывает путь и заголовки полученного запроса. Менять нужно только конфигурацию Nginx.",
        ),
    ],
    prediction(
        "Где пропал путь",
        "Клиент запросил /api/orders/17.",
        "location /api/ { proxy_pass http://127.0.0.1:9000/; }",
        "Завершающий слеш после порта заставляет Nginx заменить совпавший префикс /api/ на /. Приложение получит /orders/17 вместо /api/orders/17.",
        "Что увидит приложение при таком правиле?",
        "/orders/17",
        "/api/orders/17",
        "В proxy_pass путь после порта участвует в преобразовании. Без завершающего слеша исходный URI сохраняется целиком.",
        0,
    ),
    (
        "location = /health { default_type text/plain; return 200 \"ok\"; }\nlocation = /api { return 404; }\nlocation /api/ { proxy_pass http://127.0.0.1:9000; }\nlocation /assets/ { root .; }\nlocation / { return 404; }",
        "Точное правило = /health не поглощает /health/. Префикс /api/ передаётся вместе с URI. При root . путь /assets/build.txt отсчитывается от префикса /lab/. Остальное явно возвращает 404.",
        "Что произойдёт при запросе /assets/missing?",
        "Nginx попробует открыть файл assets/missing и вернёт 404.",
    ),
    case_study('Два разных 404', 'GET /api/orders/17 вернул 404, а прямой запрос на 9000 — 200. Кто сформировал ответ?', 'Ответ сформировал Nginx или приложение из-за изменённого пути. Сравни path в JSON приложения: если путь отличается, проблема в proxy_pass; если совпадает, смотри маршрут приложения.'),
    env="python",
    setup=proxy150_base,
)

lesson150["guide"] = [[
    "Проверка конфигурации перед запуском",
    "nginx -t разбирает синтаксис и проверяет пути к временным каталогам. Успешный -t ещё не означает, что запрос получит нужный статус. После проверки синтаксиса обязательно сделай реальный запрос к каждому маршруту.",
    "nginx -t -e stderr -p \"$PWD/\" -c nginx.conf\nnginx -e stderr -p \"$PWD/\" -c nginx.conf &",
    "Параметр -p задаёт префикс, относительно которого ищутся routes.conf, assets и временные каталоги.",
    2,
]]


def proxy_task(slug, title, goal, note, hint, answer, test, setup="", file="routes.conf", starter=""):
    if slug in {"routes", "exam"}:
        prefix = "assets" if slug == "routes" else "files"
        test += f"""
from pathlib import Path
from tempfile import NamedTemporaryFile
with NamedTemporaryFile(dir='assets',suffix='.txt') as fixture:
    fixture.write(b'release-42')
    fixture.flush()
    path = '/{prefix}/'+Path(fixture.name).name
    assert read(path).content==b'release-42', "Проверь выдачу других файлов каталога"
assert c.get(path).status_code==404, "После удаления файла ожидается 404"
"""
    task(slug, title, goal, note, hint, answer, nginx_check(test), setup, file=file, starter=starter)


proxy_task(
    "routes",
    "Три маршрута",
    "В routes.conf настрой Nginx. Для точного пути /health верни 200 и текст ok независимо от параметров запроса. Для префикса /api/ проксируй запросы на 127.0.0.1:9000, сохраняя полный путь и параметры. Для /assets/ отдавай файлы из каталога assets. На остальных путях, включая /api без слеша, верни 404. Проверка запускает Nginx сама; не оставляй свой процесс на 8080.\nПример\nGET /health?x=1 → 200 ok\nGET /api/orders/17?full=1 → приложение получает /api/orders/17?full=1\nGET /assets/build.txt → release-17\nGET /other → 404",
    "Не используй proxy_pass с путём после порта, если нужно сохранить исходный URI.",
    "Раздели /health, /api, /api/, /assets/ и остальные пути. Проверь отсутствие завершающего слеша у upstream.",
    """location = /health { default_type text/plain; return 200 "ok"; }
location = /api { return 404; }
location /api/ { proxy_pass http://127.0.0.1:9000; }
location /assets/ { root .; }
location / { return 404; }""",
    """assert read('/health?x=1').text.strip()=='ok'
assert read('/api/orders/17?full=1').json()['path']=='/api/orders/17?full=1'
assert read('/assets/build.txt').text.strip()=='release-17'
for path in ['/healthz','/api','/assets/missing','/other']:
    assert c.get(path).status_code==404, path""",
    starter="# Настрой маршруты внутри готового server\n",
)

proxy_task(
    "headers",
    "Заголовки запроса",
    "В routes.conf проксируй /api/ на 127.0.0.1:9000 без изменения пути. Приложению передай Host без номера порта из запроса клиента. Для каждого запроса сгенерируй новый X-Request-ID через $request_id, передай его приложению и верни клиенту; входящее значение игнорируй. В X-Real-IP приложению передай адрес прямого TCP-клиента. Остальные пути возвращают 404.\nПример\nHost: shop.test:8080 → приложение видит shop.test\nX-Request-ID: old → новый 32-символьный идентификатор совпадает в приложении и ответе\nX-Real-IP: 192.0.2.1 → приложение видит 127.0.0.1",
    "У исходящего запроса и ответа разные директивы: proxy_set_header и add_header.",
    "Используй $host, $request_id и $remote_addr; добавь always к add_header.",
    """location = /api { return 404; }
location /api/ {
    proxy_set_header Host $host;
    proxy_set_header X-Request-ID $request_id;
    proxy_set_header X-Real-IP $remote_addr;
    add_header X-Request-ID $request_id always;
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }""",
    """seen=set()
for name in ['shop.test','api.test']:
    r=read('/api/orders?limit=2',headers={'Host':name+':8080','X-Request-ID':'old','X-Real-IP':'192.0.2.9'})
    data=r.json()
    assert data['path']=='/api/orders?limit=2'
    assert data['host']==name
    value=r.headers.get('x-request-id','')
    assert re.fullmatch('[a-f0-9]{32}',value) and value==data['request'] and value!='old'
    assert data['ip']=='127.0.0.1'
    seen.add(value)
assert len(seen)==2, "Для каждого запроса нужен собственный идентификатор"
for path in ['/api','/apiother','/unknown']:
    assert c.get(path).status_code==404, path""",
)

proxy_task(
    "service",
    "Граница маршрута заказов",
    "В routes.conf передавай GET /api/orders/НОМЕР на 127.0.0.1:9000 без изменения пути и параметров. Номер состоит из одной или нескольких цифр 0–9. Для пустого номера, букв или вложенного пути после /api/orders/ верни 400 и JSON {\"error\":\"bad id\"} с типом application/json. Для остальных путей верни 404.\nПример\n/api/orders/17?full=1 → приложение видит /api/orders/17?full=1\n/api/orders/a7 → 400\n/api/orders → 404",
    "Проверка смотрит и на код ответа, и на путь, который получил сервис за Nginx.",
    "Используй регулярное выражение для допустимого номера и обычный префикс для ошибочных запросов.",
    """location ~ ^/api/orders/[0-9]+$ {
    proxy_pass http://127.0.0.1:9000;
}
location /api/orders/ {
    default_type application/json;
    return 400 '{"error":"bad id"}';
}
location / { return 404; }""",
    """for path in ['/api/orders/0','/api/orders/17?full=1','/api/orders/003?x=a&x=b']:
    assert read(path).json()['path']==path, path
for suffix in ['', 'abc', '1.5', '12/details', '7x', '-2']:
    r=c.get('/api/orders/'+suffix)
    assert r.status_code==400 and r.headers.get('content-type','').split(';')[0]=='application/json', (suffix,r.status_code)
    assert r.json()=={'error':'bad id'}, suffix
for path in ['/api/orders','/other','/x/api/orders/2']:
    assert c.get(path).status_code==404, path""",
    starter="# Настрой проверку номера заказа внутри server\n",
)

log_routes = """location = /health { default_type text/plain; return 200 "ok"; }
location /api/ { proxy_pass http://127.0.0.1:9000; }
location / { return 404; }"""
log_setup = write("routes.conf", log_routes)
log_answer = nginx_conf.replace(
    "    access_log off;\n",
    "    log_format forge '$request_id $status $request_uri';\n    access_log access.log forge;\n",
)
log_check = """set -eu
rm -f access.log
nginx -t -q -e stderr -p "$PWD/" -c nginx.conf
nginx -e stderr -p "$PWD/" -c nginx.conf >proxy.log 2>&1 &
pid=$!
trap 'kill -QUIT "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
for i in {1..40}; do ss -lnt | grep -q ':8080 ' && break; sleep .05; done
kill -0 "$pid" || { cat proxy.log; exit 1; }
python3 - <<'HTTP_CHECK'
import httpx
c=httpx.Client(base_url='http://127.0.0.1:8080',trust_env=False,timeout=2)
for path,status in [('/health?x=1',200),('/api/items?page=2',200),('/missing',404)]:
    r=c.get(path)
    assert r.status_code==status, (path,status,r.status_code)
    if path.startswith('/api/'):
        assert r.json()['path']==path, "Изменился URI приложения"
HTTP_CHECK
kill -QUIT "$pid"
wait "$pid" || true
trap - EXIT
python3 - <<'LOG_CHECK'
import re
lines=open('access.log',encoding='utf-8').read().splitlines()
assert len(lines)==3, len(lines)
want=[(200,'/health?x=1'),(200,'/api/items?page=2'),(404,'/missing')]
ids=set()
for line,(status,path) in zip(lines,want):
    m=re.fullmatch(r'([0-9a-f]{32}) (\\d{3}) (\\S+)',line)
    assert m, line
    assert int(m.group(2))==status and m.group(3)==path, line
    ids.add(m.group(1))
assert len(ids)==len(want), "У разных запросов совпал request_id"
LOG_CHECK"""
task(
    "log",
    "Журнал запросов",
    "В nginx.conf замени access_log off на запись в файл access.log в формате с именем forge. Строка журнала должна содержать через пробел: $request_id, $status и $request_uri. Остальные директивы не меняй. Проверка запустит Nginx, выполнит запросы и остановит его; после этого access.log должен содержать три строки в порядке запросов: для /health?x=1 со статусом 200, для /api/items?page=2 со статусом 200 и для /missing со статусом 404. Первое поле каждой строки — 32 шестнадцатеричных символа.\nПример\nстрока журнала начинается с идентификатора запроса\na1b2030405060708090a0b0c0d0e0f10 200 /api/items?page=2",
    "log_format объявляют до server, а access_log включает формат по имени.",
    "Добавь log_format forge '$request_id $status $request_uri'; и access_log access.log forge;",
    log_answer,
    log_check,
    log_setup,
    file="nginx.conf",
    starter=nginx_conf,
)

proxy_task(
    "entry",
    "Публикация и версия",
    "В routes.conf настрой точный путь /status с кодом 200 и текстом ready. Префикс /catalog/ передавай на 127.0.0.1:9000 с сохранением пути и параметров, передавая Host без порта. Для /catalog без слеша и остальных путей верни 404.\nПример\nGET /status?ping=1 → 200 ready\nGET /catalog/42?view=full → приложение получает /catalog/42?view=full и Host shop.test\nGET /catalog → 404",
    "Точный путь отделён от префикса.",
    "Для /catalog/ используй proxy_pass без пути и proxy_set_header Host $host.",
    """location = /status { default_type text/plain; return 200 "ready"; }
location = /catalog { return 404; }
location /catalog/ {
    proxy_set_header Host $host;
    proxy_pass http://127.0.0.1:9000;
}
location / { return 404; }""",
    """assert read('/status?ping=1').text.strip()=='ready'
for path in ['/catalog/42?view=full','/catalog/list?page=2']:
    r=read(path,headers={'Host':'shop.test:8080'})
    assert r.json()['path']==path and r.json()['host']=='shop.test'
for path in ['/catalog','/status/','/other']:
    assert c.get(path).status_code==404, path""",
)

proxy_task(
    "exam",
    "Вложенный путь и файлы",
    "В routes.conf настрой префикс /files/ для выдачи файлов из каталога assets с заменой /files/ на /assets/ в пути. По адресу /files/build.txt отдай содержимое assets/build.txt. Если файла нет, верни 404. Префикс /mobile/ передавай на 127.0.0.1:9000 с заменой /mobile/ на /v2/, сохраняя продолжение пути и параметры. Для остальных путей, включая /mobile и /assets/build.txt, верни 404.\nПример\nGET /files/build.txt → release-17\nGET /mobile/orders/7?mode=short → приложение получает /v2/orders/7?mode=short\nGET /unknown → 404",
    "alias заменяет совпавший префикс на путь каталога; proxy_pass с URI работает по тому же принципу.",
    "Для файлов используй location /files/ { alias assets/; } (или root с вложенным каталогом), для API — proxy_pass с /v2/.",
    """location = /mobile { return 404; }
location /files/ { alias assets/; }
location /mobile/ { proxy_pass http://127.0.0.1:9000/v2/; }
location / { return 404; }""",
    """assert read('/files/build.txt').text.strip()=='release-17'
assert c.get('/files/missing').status_code==404
for suffix in ['orders/7?mode=short','items?tag=a&tag=b','']:
    assert read('/mobile/'+suffix).json()['path']=='/v2/'+suffix
for path in ['/v2/orders','/mobile','/mobile-extra/a','/assets/build.txt','/']:
    assert c.get(path).status_code==404, path""",
)

lesson147["figure"] = {"kind": "reliability", "after": 3}
lesson148["figure"] = {"kind": "analytics", "after": 3}
lesson149["figure"] = {"kind": "release", "after": 3}
lesson150["figure"] = {"kind": "nginxProject", "after": 3}


# ---------------------------------------------------------------------------
# 155 · Проект по алгоритмам «Планировщик смен»
# ---------------------------------------------------------------------------
PLANNER_SETUP = """mkdir -p internal/windows internal/schedule internal/summary cmd/planner
cat > go.mod <<'FORGE_EOF'
module example.test/planner

go 1.24
FORGE_EOF"""

lesson155 = add_lesson(
    155,
    "Алгоритмы · проект",
    "Проект · планировщик смен",
    "Собери многопакетный планировщик: объединение окон, взвешенное расписание, сводка и CLI.",
    [
        "Для смены с началом 9 и окончанием 12 запись [9,12) означает три часа работы. В 12 сотрудник уже свободен. Поэтому [9,12) и [12,14) совместимы. В отчёте о занятости те же интервалы образуют одно непрерывное окно [9,14). У этих расчётов разные цели. Для расчёта покрытия важны границы, для выбора работ — ещё и их ценность. Передавать объединённые окна вместо исходных заявок в алгоритм выбора нельзя. После объединения теряется информация о том, какие работы можно выбрать отдельно.",
        "Объединение окон требует сортировки по началу. Если следующее окно начинается позже текущего конца, оно образует новую группу. Если начало совпадает с концом, окна соприкасаются и дают один непрерывный участок. При перекрытии правый конец расширяется до максимума. Исходный срез менять нельзя: сортируй копию. Пустой вход возвращает пустой срез, а не nil, чтобы вызывающий код мог единообразно сравнивать результат.",
        "Пусть есть три работы. A занимает [0,2) и даёт 6, B занимает [0,5) и даёт 11, C занимает [2,5) и даёт 7. Если взять самую дорогую работу B, добавить к ней ничего нельзя. Вариант A и C даёт 13. Чтобы сравнить варианты без перебора всех наборов, упорядочим работы по окончанию, при равенстве — по началу. Обозначим через dp[i] лучшую сумму для первых i работ. У пустого набора dp[0] = 0. После A получаем 6, после B — 11. Для C можно оставить прежние 11 или прибавить 7 к лучшей сумме среди работ, завершившихся к моменту 2. Подходит только A. Итоговое значение dp[3] = max(11, 7 + 6) = 13.",
        "Сводка по началу — отдельный пакет, который зависит от schedule.Job, но не наоборот. Функция ByStart возвращает map[int]int, где ключ — Start, значение — сумма Value всех переданных работ с этим началом. Нулевые и отрицательные значения складываются по общему правилу. Map не упорядочена, поэтому CLI сериализует её через encoding/json: JSON превращает целочисленные ключи в строки. Это нормальный формат для отчёта, и тест должен разбирать JSON, а не сравнивать строку целиком.",
        "CLI cmd/planner принимает путь к JSON-файлу первым аргументом. В документе поле jobs содержит массив объектов с полями start, end, value. Программа читает файл, разбирает его, считает лучшую ценность и сводку по началам и печатает один JSON-объект с полями best и by_start. При отсутствии аргумента, ошибке чтения или разбора верни ненулевой код и короткое сообщение в stderr. Успешный запуск не печатает ничего лишнего в stderr.",
        "Ввод для ручной проверки сохрани в input.json, например {\"jobs\":[{\"start\":0,\"end\":2,\"value\":6},{\"start\":2,\"end\":5,\"value\":7}]}. Выполни go run ./cmd/planner input.json. Ожидается best = 13 и два ключа в by_start. Теперь добавь работу с нулевой длительностью и ценностью 100. Значение best сохранится, но сумма по её началу изменится. Так можно проверить, что пакет сводки получил все записи. Команда go test ./... до первой проверки может сообщить, что тестовых файлов ещё нет. Система записывает их при проверке решения.",
    ],
    [
        "Границы и единицы времени",
        "Объединение окон",
        "Взвешенное расписание",
        "Сводка и формат JSON",
        "CLI и проверка проекта",
        "Проверка на двух работах",
    ],
    [
        opening_item(
            "Расписание из разрозненных заявок",
            "Координатор получает заявки на смены. Некоторые пересекаются, у каждой своя ценность. Нужно показать занятые периоды, выбрать совместимый набор с максимальной ценностью и отдать сводку в удобном для программы виде.",
            "Одна и та же модель должна работать в пакетах и в командной строке. Поэтому алгоритмы разделены по пакетам, а CLI только связывает их и JSON.",
        ),
        opening_item(
            "Подготовка",
            "Понадобятся уроки 42–51 и 130–133: интервалы, сортировка, бинарный поиск и динамическое программирование. Go-модуль и работу с несколькими файлами напомнит урок 88.",
        ),
    ],
    prediction(
        "Соприкасающиеся окна",
        "Работы [0,2) и [3,5) разделены перерывом. Третья работа [1,3) заполняет его.",
        "Merge([][2]int{{1,3},{0,2},{3,5}})",
        "Получается один непрерывный участок [0,5): [0,2) и [1,3) перекрываются, а [3,5) продолжает его без разрыва.",
        "Что останется, если из исходных трёх работ убрать [1,3)?",
        "[0,2), [3,5)",
        "[0,5)",
        "В интервале [2,3) больше нет работы. Два окна с разрывом нужно сохранить отдельно.",
        0,
    ),
    (
        "sort.Slice(clean, func(i, j int) bool {\n    return clean[i][0] < clean[j][0]\n})\nout := make([][2]int, 0, len(clean))\nfor _, s := range clean {\n    if len(out) == 0 || s[0] > out[len(out)-1][1] {\n        out = append(out, s)\n    } else {\n        last := len(out)-1\n        out[last][1] = max(out[last][1], s[1])\n    }\n}",
        "После сортировки достаточно хранить только последний интервал результата. Условие s[0] > последний.конец начинает новую группу; равенство означает соприкосновение.",
        "Почему объединение должно сортировать копию, а не исходный срез?",
        "Иначе функция изменит порядок входных данных, которым может пользоваться вызывающий код.",
    ),
    case_study(
        "Равные варианты расписания",
        "Работа за 10 занимает [0,4). Вместо неё можно выполнить две работы за 5 на [0,2) и [2,4). Какой результат вернёт Best?",
        "Оба варианта дают 10. Best возвращает только сумму. Если дополнительно потребуется выбрать меньше работ при равной сумме, в состоянии придётся учитывать и количество.",
    ),
    env="linux",
    setup=PLANNER_SETUP,
)

lesson155["guide"] = [[
    "Почему нужен p(i)",
    "Для работы с индексом i рассматриваем только предыдущие работы clean[:i]. Их окончания упорядочены. Сначала идут все окончания, не превышающие Start текущей работы. sort.Search ищет первый индекс, где условие End > Start стало истинным. Если такого индекса нет, функция вернёт i. В обоих случаях p — размер совместимого префикса.",
    "p := sort.Search(i, func(k int) bool {\n    return clean[k].End > clean[i].Start\n})\ndp[i+1] = max(dp[i], clean[i].Value + dp[p])",
    "У работ индексы начинаются с нуля, а индекс dp означает количество рассмотренных работ. Для i = 0 префикс пуст и p = 0. Сортировка и n двоичных поисков требуют O(n log n) времени, таблица dp занимает O(n) памяти.",
    2,
], [
    "Проверка границ проекта",
    "Пустой срез должен возвращать пустой результат, а не nil: так вызывающий код сравнивает срезы и печатает JSON без null. Для работ с end <= start не создавай фиктивных интервалов.",
    "got := Merge(nil)\nif got == nil { /* ошибка контракта */ }",
    "Проверь CLI на файле с пустым массивом jobs: best=0, by_start={}.",
    3,
]]

windows_answer = """package windows

import "sort"

func Merge(spans [][2]int) [][2]int {
    if len(spans) == 0 { return [][2]int{} }
    clean := make([][2]int, 0, len(spans))
    for _, s := range spans {
        if s[0] < s[1] { clean = append(clean, s) }
    }
    sort.Slice(clean, func(i, j int) bool {
        if clean[i][0] != clean[j][0] { return clean[i][0] < clean[j][0] }
        return clean[i][1] < clean[j][1]
    })
    out := [][2]int{}
    for _, s := range clean {
        if len(out) == 0 || s[0] > out[len(out)-1][1] {
            out = append(out, s)
        } else if s[1] > out[len(out)-1][1] {
            out[len(out)-1][1] = s[1]
        }
    }
    return out
}"""

go_task(
    "windows",
    "Объединение окон",
    "Создай пакет internal/windows с функцией Merge(spans [][2]int) [][2]int. Верни объединение полуоткрытых интервалов [start,end) по возрастанию начала. Перекрывающиеся и соприкасающиеся интервалы объединяй. Пары с start >= end игнорируй. Пустой вход даёт пустой не-nil срез. Исходный срез не меняй. Используй сортировку копии.\nПример\n{{0,2},{2,5},{1,3}} → {{0,5}}\n{{3,5},{0,2}} → {{0,2},{3,5}}\nnil → []",
    "Сортировка по началу и один проход по отсортированной копии.",
    "Скопируй валидные интервалы, отсортируй и расширяй правый конец последнего.",
    windows_answer,
    "\n".join([
        "set -e",
        write("internal/windows/forge_test.go", '''package windows_test

import (
    "reflect"
    "testing"
    "example.test/planner/internal/windows"
)

func TestMerge(t *testing.T) {
    eq := func(got, want [][2]int) {
        t.Helper()
        if !reflect.DeepEqual(got, want) { t.Fatalf("получено %v, нужно %v", got, want) }
    }
    eq(windows.Merge([][2]int{{0,2},{2,5},{1,3}}), [][2]int{{0,5}})
    eq(windows.Merge([][2]int{{3,5},{0,2}}), [][2]int{{0,2},{3,5}})
    eq(windows.Merge([][2]int{{2,2},{-1,-1}}), [][2]int{})
    eq(windows.Merge(nil), [][2]int{})
    src := [][2]int{{4,6},{0,1}}
    got := windows.Merge(src)
    eq(got, [][2]int{{0,1},{4,6}})
    eq(src, [][2]int{{4,6},{0,1}})
    if windows.Merge(nil) == nil { t.Fatal("nil вместо пустого среза") }
}'''),
        contracts.MERGE,
        "go test -timeout=10s -count=1 ./internal/windows",
    ]),
    PLANNER_SETUP,
    path="internal/windows/windows.go",
)

schedule_answer = """package schedule

import "sort"

type Job struct {
    Start int
    End   int
    Value int
}

func Best(jobs []Job) int {
    clean := make([]Job, 0, len(jobs))
    for _, j := range jobs {
        if j.Start < j.End && j.Value > 0 { clean = append(clean, j) }
    }
    sort.Slice(clean, func(i, j int) bool {
        if clean[i].End != clean[j].End { return clean[i].End < clean[j].End }
        return clean[i].Start < clean[j].Start
    })
    n := len(clean)
    dp := make([]int, n+1)
    for i := 1; i <= n; i++ {
        p := sort.Search(i-1, func(k int) bool {
            return clean[k].End > clean[i-1].Start
        })
        take := clean[i-1].Value + dp[p]
        if take > dp[i-1] { dp[i] = take } else { dp[i] = dp[i-1] }
    }
    return dp[n]
}"""

go_task(
    "schedule",
    "Взвешенное расписание",
    "Создай пакет internal/schedule. Объяви структуру Job с полями Start int, End int, Value int. Функция Best(jobs []Job) int возвращает максимальную сумму Value среди непересекающихся работ. Работа занимает [Start,End); две работы совместимы, если End одной не больше Start другой. Работы с Start >= End или Value <= 0 игнорируй. Равные окончания допустимы. Вход не меняй.\nПример\n{0,3,5}, {3,5,7}, {2,4,20} → best=20: выбрать {2,4,20}",
    "Динамика после сортировки по окончанию и бинарный поиск предыдущей совместимой работы.",
    "Для i-й работы найди p = число работ с End <= Start. dp[i] = max(dp[i-1], Value + dp[p]).",
    schedule_answer,
    "\n".join([
        "set -e",
        write("internal/schedule/forge_test.go", '''package schedule_test

import (
    "testing"
    "example.test/planner/internal/schedule"
)

func TestBest(t *testing.T) {
    jobs := []schedule.Job{{0,3,5},{3,5,7},{2,4,20}}
    if got := schedule.Best(jobs); got != 20 { t.Fatal("пример", got) }
    if got := schedule.Best([]schedule.Job{{Start:0,End:5,Value:11},{Start:2,End:5,Value:7},{Start:0,End:2,Value:6}}); got!=13 {
        t.Fatalf("Две совместимые работы дают 6 + 7 = 13, получено %d",got)
    }
    if got := schedule.Best(nil); got != 0 { t.Fatal("nil", got) }
    if got := schedule.Best([]schedule.Job{{0,0,9},{2,1,9},{-1,-2,4}}); got != 0 { t.Fatal("невалидные", got) }
    if got := schedule.Best([]schedule.Job{{0,2,10},{0,2,10}}); got != 10 { t.Fatal("перекрытие", got) }
    if got := schedule.Best([]schedule.Job{{0,2,-5},{0,1,3}}); got != 3 { t.Fatal("отрицательная", got) }
    if got := schedule.Best([]schedule.Job{{0,5,4},{0,5,4},{0,5,4}}); got != 4 { t.Fatal("равные окончания", got) }
}'''),
        contracts.optimum(True),
        "go test -timeout=10s -count=1 ./internal/schedule",
    ]),
    PLANNER_SETUP,
    path="internal/schedule/schedule.go",
)

summary_answer = """package summary

import "example.test/planner/internal/schedule"

func ByStart(jobs []schedule.Job) map[int]int {
    out := map[int]int{}
    for _, j := range jobs {
        out[j.Start] += j.Value
    }
    return out
}"""

go_task(
    "summary",
    "Сводка по началу",
    "Создай пакет internal/summary. Функция ByStart(jobs []schedule.Job) map[int]int возвращает сумму Value всех работ по каждому значению Start. Работы с одинаковым Start складываются, включая отрицательные и нулевые значения. Для пустого входа верни пустую не-nil map. Вход не меняй.\nПример\nStart=0: 5 и 7, Start=2: 4 → {0:12, 2:4}",
    "Сводка не зависит от выбора лучшего расписания: складывай все переданные работы.",
    "Импортируй internal/schedule и обновляй map по полю Start.",
    summary_answer,
    "\n".join([
        "set -e",
        write("internal/windows/windows.go", windows_answer),
        write("internal/schedule/schedule.go", schedule_answer),
        write("internal/summary/forge_test.go", '''package summary_test

import (
    "reflect"
    "testing"
    "example.test/planner/internal/schedule"
    "example.test/planner/internal/summary"
)

func TestByStart(t *testing.T) {
    got := summary.ByStart([]schedule.Job{{Start:0,End:1,Value:5},{Start:0,End:2,Value:7},{Start:2,End:3,Value:4}})
    if !reflect.DeepEqual(got, map[int]int{0:12,2:4}) { t.Fatal(got) }
    data := []schedule.Job{{Start:2,End:4,Value:3},{Start:-1,End:1,Value:0},{Start:2,End:3,Value:-3}}
    before := append([]schedule.Job(nil),data...)
    if got:=summary.ByStart(data); !reflect.DeepEqual(got,map[int]int{-1:0,2:0}) { t.Fatal("Нулевые суммы должны остаться в отчёте",got) }
    if !reflect.DeepEqual(before,data) { t.Fatal("Изменены исходные работы") }
    empty := summary.ByStart(nil)
    if empty == nil || len(empty) != 0 { t.Fatal("nil map") }
    if got := summary.ByStart([]schedule.Job{{Start:-1,Value:-2}}); !reflect.DeepEqual(got,map[int]int{-1:-2}) { t.Fatal(got) }
}'''),
        "go test -timeout=10s -count=1 ./internal/summary",
    ]),
    PLANNER_SETUP + "\n" + "mkdir -p internal/summary\n" + write("internal/schedule/schedule.go", schedule_answer),
    path="internal/summary/summary.go",
)

planner_main = """package main

import (
    "encoding/json"
    "fmt"
    "os"

    "example.test/planner/internal/schedule"
    "example.test/planner/internal/summary"
)

type input struct {
    Jobs []schedule.Job `json:"jobs"`
}

type output struct {
    Best    int         `json:"best"`
    ByStart map[int]int `json:"by_start"`
}

func main() {
    if len(os.Args) != 2 {
        fmt.Fprintln(os.Stderr, "usage: planner <input.json>")
        os.Exit(2)
    }
    raw, err := os.ReadFile(os.Args[1])
    if err != nil {
        fmt.Fprintln(os.Stderr, err)
        os.Exit(1)
    }
    var in input
    if err := json.Unmarshal(raw, &in); err != nil {
        fmt.Fprintln(os.Stderr, err)
        os.Exit(1)
    }
    enc := json.NewEncoder(os.Stdout)
    if err := enc.Encode(output{Best: schedule.Best(in.Jobs), ByStart: summary.ByStart(in.Jobs)}); err != nil {
        fmt.Fprintln(os.Stderr, err)
        os.Exit(1)
    }
}"""

go_task(
    "cli",
    "Командная строка",
    "Создай исполняемую программу cmd/planner/main.go. Она принимает первым аргументом путь к JSON-файлу вида {\"jobs\":[{\"start\":0,\"end\":3,\"value\":5},...]}. Выведи один JSON-объект только с полями best и by_start. best — результат schedule.Best, by_start — summary.ByStart по всем работам. При отсутствии аргумента, ошибке чтения или JSON верни ненулевой код и сообщение в stderr. Ничего кроме JSON в stdout не печатай.\nПример\nФайл с работами {0,3,5}, {3,5,7}, {2,4,20} → {\"best\":20,\"by_start\":{\"0\":5,\"2\":20,\"3\":7}}",
    "Проверка собирает программу и запускает её на нескольких файлах. Ошибки выводи в stderr до записи результата.",
    "Используй encoding/json и os.Args[1]; ошибку выводи в os.Stderr и вызывай os.Exit(1).",
    planner_main,
    "\n".join([
        "set -e",
        write("internal/windows/windows.go", windows_answer),
        write("internal/schedule/schedule.go", schedule_answer),
        write("internal/summary/summary.go", summary_answer),
        contracts.PLANNER_CLI,
    ]),
    PLANNER_SETUP + "\n" + "mkdir -p internal/summary cmd/planner\n" + write("internal/windows/windows.go", windows_answer) + "\n" + write("internal/schedule/schedule.go", schedule_answer) + "\n" + write("internal/summary/summary.go", summary_answer),
    path="cmd/planner/main.go",
)

go_task(
    "entry",
    "Длина объединённых окон",
    "Создай пакет internal/windows с функцией TotalCovered(spans [][2]int) int. Верни суммарную длину объединения полуоткрытых интервалов [start,end). Перекрывающиеся и соприкасающиеся интервалы считаются одним покрытием. Пустые интервалы start >= end игнорируй. Вход не меняй.\nПример\n{{0,3},{2,5}} → 5\n{{0,2},{2,4}} → 4",
    "Сначала объедини интервалы, затем сложи длины.",
    "Можно переиспользовать логику сортировки и слияния; суммируй правый минус левый.",
    """package windows

import "sort"

func TotalCovered(spans [][2]int) int {
    if len(spans) == 0 { return 0 }
    clean := make([][2]int, 0, len(spans))
    for _, s := range spans { if s[0] < s[1] { clean = append(clean, s) } }
    sort.Slice(clean, func(i, j int) bool {
        if clean[i][0] != clean[j][0] { return clean[i][0] < clean[j][0] }
        return clean[i][1] < clean[j][1]
    })
    total := 0
    curL, curR := 0, 0
    for i, s := range clean {
        if i == 0 || s[0] > curR {
            if i > 0 { total += curR - curL }
            curL, curR = s[0], s[1]
        } else if s[1] > curR { curR = s[1] }
    }
    return total + curR - curL
}""",
    "\n".join([
        "set -e",
        write("internal/windows/forge_test.go", '''package windows_test

import (
    "testing"
    "example.test/planner/internal/windows"
)

func TestTotalCovered(t *testing.T) {
    if got := windows.TotalCovered([][2]int{{0,3},{2,5}}); got != 5 { t.Fatal(got) }
    if got := windows.TotalCovered([][2]int{{0,2},{2,4}}); got != 4 { t.Fatal(got) }
    if got := windows.TotalCovered([][2]int{{2,2},{5,1}}); got != 0 { t.Fatal(got) }
    if got := windows.TotalCovered(nil); got != 0 { t.Fatal(got) }
    src := [][2]int{{3,5},{0,1}}
    if got := windows.TotalCovered(src); got != 3 { t.Fatal(got) }
    if src[0] != [2]int{3,5} { t.Fatal("вход изменён") }
}'''),
        contracts.TOTAL,
        "go test -timeout=10s -count=1 ./internal/windows",
    ]),
    PLANNER_SETUP,
    path="internal/windows/total.go",
)

go_task(
    "exam",
    "Максимум непересекающихся работ",
    "Создай пакет internal/schedule с функцией MaxCount(slots [][2]int) int. Работа занимает [start,end). Выбери максимальное число попарно непересекающихся работ. Соприкасающиеся работы совместимы. Пустые и перевёрнутые интервалы start >= end игнорируй. Вход не меняй.\nПример\n{{0,2},{2,4},{1,3}} → 2\n{{0,5},{0,1},{2,3}} → 2",
    "Жадный выбор по самому раннему окончанию даёт максимальное число работ.",
    "Отсортируй по окончанию и бери работу, если её начало не меньше конца последней выбранной.",
    """package schedule

import "sort"

func MaxCount(slots [][2]int) int {
    clean := make([][2]int, 0, len(slots))
    for _, s := range slots { if s[0] < s[1] { clean = append(clean, s) } }
    sort.Slice(clean, func(i, j int) bool {
        if clean[i][1] != clean[j][1] { return clean[i][1] < clean[j][1] }
        return clean[i][0] < clean[j][0]
    })
    count, last := 0, 0
    for i, s := range clean {
        if i == 0 || s[0] >= last { count++; last = s[1] }
    }
    return count
}""",
    "\n".join([
        "set -e",
        write("internal/schedule/forge_test.go", '''package schedule_test

import (
    "testing"
    "example.test/planner/internal/schedule"
)

func TestMaxCount(t *testing.T) {
    if got := schedule.MaxCount([][2]int{{0,2},{2,4},{1,3}}); got != 2 { t.Fatal(got) }
    if got := schedule.MaxCount([][2]int{{0,5},{0,1},{2,3}}); got != 2 { t.Fatal(got) }
    if got := schedule.MaxCount([][2]int{{0,0},{3,2}}); got != 0 { t.Fatal(got) }
    if got := schedule.MaxCount(nil); got != 0 { t.Fatal(got) }
}'''),
        contracts.optimum(False),
        "go test -timeout=10s -count=1 ./internal/schedule",
    ]),
    PLANNER_SETUP,
    path="internal/schedule/count.go",
)

lesson155["figure"] = {"kind": "algorithmProject", "after": 2}
lesson155["go"] = True


# ---------------------------------------------------------------------------
# 156 · Проект по системным урокам «Разбор бинарного журнала»
# ---------------------------------------------------------------------------
AUDIT_SETUP = """mkdir -p internal/frame internal/pool internal/report cmd/audit
cat > go.mod <<'FORGE_EOF'
module example.test/audit

go 1.24
FORGE_EOF"""

lesson156 = add_lesson(
    156,
    "Системы · проект",
    "Проект · разбор бинарного журнала",
    "Собери многопакетный разборщик бинарных кадров: декодирование, копии буферов, сводка и CLI.",
    [
        "Кадр — запись, границы которой можно определить по заголовку. В журнале первые три байта каждого кадра кодируют вид события Kind и длину тела. Байты 7, 1, 2 означают вид 7 и длину 1 × 256 + 2 = 258 байтов. Всего кадр занимает 261 байт. Первый байт следующей записи будет иметь индекс 261. Длину вычисляй после преобразования к int. Сдвиг старшего байта в значении типа byte потеряет разряды за пределами восьми бит. Длина 0 допустима, длина 1024 тоже. Нулевой Kind запрещён.",
        "В записи [1,0,2,65,66,9] заголовок занимает индексы 0–2, тело — 3 и 4, остаток начинается с индекса 5. Сначала убедись, что есть три байта. Затем проверь вид и заявленный размер. Только после этого сравни размер тела с числом оставшихся байтов. Если доступен один байт вместо двух, нельзя возвращать усечённый результат. Для корректного кадра выражение data[3:5] создаёт срез того же массива. Изменение его первого байта изменило бы data[3]. По контракту нужны отдельные копии тела и остатка. Проверить это можно в обе стороны — записать байт в результат и сравнить исходный массив, затем изменить исходный массив и сравнить результат.",
        "Сборка буфера Collect получает несколько частей и возвращает один новый срез со всеми байтами по порядку. Длину будущего результата можно посчитать заранее и выделить один буфер нужной ёмкости: так меньше лишних копирований и перераспределений. Пустой набор частей даёт пустой не-nil срез. Исходные части не должны разделять память с результатом: иначе последующее изменение одной части неожиданно испортит собранный кадр.",
        "Пакет report не знает о файлах и потоках. Он получает уже разобранные Packet и возвращает map[uint8]int, где ключ — Kind, а значение — суммарное число байтов полезной нагрузки этого вида. Вид с нулевой длиной тела тоже присутствует в отчёте со значением 0. Для пустого потока возвращается пустая не-nil map. Сводка нужна для журнала: количество кадров и общий объём байтов помогут заметить резкий рост трафика или появление неизвестного вида.",
        "CLI cmd/audit принимает путь к бинарному файлу. Он читает файл целиком, в цикле вызывает frame.Decode до исчерпания данных и печатает JSON с полями packets, bytes и by_kind. При ошибке декодирования или аргументах программа завершается с ненулевым кодом и сообщением в stderr, не печатая частичный JSON в stdout. Для пустого файла результат содержит нули и пустой объект by_kind.",
        "Независимый остаток упрощает владение данными, но обходится дорого. Для четырёх одинаковых кадров при последовательном разборе копируются остатки длиной 3, 2, 1 и 0 кадров. Для n кадров это n × (n − 1) / 2, поэтому суммарная стоимость копирования растёт квадратично. Здесь файл небольшой и контракт специально требует копии. Для длинного журнала можно читать по одному заголовку и телу через io.ReadFull. Тогда достаточно памяти для текущего кадра и накопленных счётчиков. Конец файла перед новым заголовком допустим, а конец внутри заголовка или тела означает повреждённую запись.",
    ],
    [
        "Формат кадра и границы",
        "Декодер и владение памятью",
        "Сборка одного буфера",
        "Сводка по видам",
        "CLI и сквозная проверка",
        "Стоимость копирования остатка",
    ],
    [
        opening_item(
            "Журнал состоит из кадров",
            "Сервис пишет поток бинарных записей. Один сбой в длине может сдвинуть весь остаток файла. Разборщик должен остановиться на первой ошибке и не отдавать частично испорченный кадр.",
            "Формат фиксирован: Kind, длина в двух байтах, тело. Проект разделяет разбор, сборку буфера, сводку и CLI, поэтому каждую границу можно проверить отдельно.",
        ),
        opening_item(
            "Подготовка",
            "Нужны уроки 121–124 и 127–129: байты, чтение потока, срезы, владение памятью и интерфейсы ошибок. Модуль из нескольких пакетов напомнит урок 88.",
        ),
    ],
    prediction(
        "Длина из двух байтов",
        "В заголовке идут байты 0x04 и 0x00 после вида.",
        "n := int(data[1])*256 + int(data[2])",
        "Старший байт умножается на 256. Значение 0x04*256 = 1024, а не 4. Для байтов 0x00, 0x04 получится 4.",
        "Какова длина полезной нагрузки в кадре с заголовком Kind=1, length=[0x00,0x04]?",
        "Полезная нагрузка 4 байта",
        "Полезная нагрузка 1024 байта",
        "Первый байт длины старший. 0x00*256 + 0x04 = 4.",
        0,
    ),
    (
        "if len(data) < 3 { return Packet{}, nil, ErrShort }\nkind := data[0]\nif kind == 0 { return Packet{}, nil, ErrKind }\nn := int(data[1])*256 + int(data[2])\nif n > 1024 { return Packet{}, nil, ErrSize }\nif len(data) < 3+n { return Packet{}, nil, ErrShort }",
        "Проверяй длину до нарезки тела. Иначе короткий вход вызовет панику среза. После проверки можно безопасно взять data[3:3+n].",
        "Почему payload копируется, а не возвращается куском data?",
        "Иначе изменение исходного буфера чтения изменит уже разобранный пакет, который хранится в сводке.",
    ),
    case_study(
        "Один лишний байт",
        "В конце файла остались байты [1,0,2,65]. Достаточно ли их для ещё одного кадра?",
        "Декодер должен вернуть ошибку короткого кадра и не возвращать частичный Packet. Следующий вызов не должен начинаться с середины повреждённого кадра.",
    ),
    env="linux",
    setup=AUDIT_SETUP,
)

lesson156["guide"] = [[
    "Один буфер для всех частей",
    "Если заранее известна суммарная длина частей, выдели make([]byte, 0, total) и добавляй части через append. Это уменьшает число перераспределений и копирований на больших журналах. Ёмкость результата может быть больше длины — это нормально.",
    "total := 0\nfor _, p := range parts { total += len(p) }\nout := make([]byte, 0, total)\nfor _, p := range parts { out = append(out, p...) }",
    "Если первая часть непуста, измени out[0] и убедись, что parts[0][0] сохранил прежнее значение.",
    2,
]]

frame_answer = """package frame

import "errors"

var (
    ErrShort = errors.New("short frame")
    ErrSize  = errors.New("bad length")
    ErrKind  = errors.New("bad kind")
)

type Packet struct {
    Kind    uint8
    Payload []byte
}

func Decode(data []byte) (Packet, []byte, error) {
    if len(data) < 3 { return Packet{}, nil, ErrShort }
    kind := data[0]
    n := int(data[1])*256 + int(data[2])
    if kind == 0 { return Packet{}, nil, ErrKind }
    if n > 1024 { return Packet{}, nil, ErrSize }
    if len(data) < 3+n { return Packet{}, nil, ErrShort }
    payload := append([]byte(nil), data[3:3+n]...)
    rest := append([]byte(nil), data[3+n:]...)
    return Packet{Kind: kind, Payload: payload}, rest, nil
}"""

go_task(
    "frame",
    "Декодер кадра",
    "Создай пакет internal/frame. Объяви тип Packet с полями Kind uint8 и Payload []byte, а также ошибки ErrShort, ErrSize, ErrKind. Функция Decode(data []byte) (Packet, []byte, error) читает первый кадр: Kind — data[0], длина — два байта от старшего к младшему, тело — следующие n байтов. Проверь: len(data) < 3 → ErrShort; Kind == 0 → ErrKind; n > 1024 → ErrSize; не хватает тела → ErrShort. При успехе верни Packet, остаток после кадра и nil. Исходные байты не меняй. Тело и остаток не должны разделять память с data.\nПример\n[1,0,2,65,66,9] → Packet{1,\"AB\"}, остаток [9], nil\n[0,0,0] → ErrKind",
    "Проверяй границы до нарезки среза и копируй результат.",
    "Сначала разбери заголовок, проверь Kind и длину, только потом проверь len(data) >= 3+n.",
    frame_answer,
    "\n".join([
        "set -e",
        write("internal/frame/forge_test.go", '''package frame_test

import (
    "bytes"
    "reflect"
    "testing"
    "example.test/audit/internal/frame"
)

func TestDecode(t *testing.T) {
    src := []byte{1,0,2,'A','B',9}
    p, rest, err := frame.Decode(src)
    if err != nil || p.Kind != 1 || string(p.Payload) != "AB" || !bytes.Equal(rest, []byte{9}) {
        t.Fatalf("получено %+v %v %v", p, rest, err)
    }
    p.Payload[0] = 'X'
    rest[0] = 77
    if src[5] != 9 { t.Fatal("остаток разделяет память с data") }
    if string(src[3:5]) != "AB" { t.Fatal("payload разделяет память с data") }
    if _, _, err := frame.Decode([]byte{1,0}); err != frame.ErrShort { t.Fatal("короткий заголовок", err) }
    if _, _, err := frame.Decode([]byte{0,0,0}); err != frame.ErrKind { t.Fatal("нулевой Kind", err) }
    if _, _, err := frame.Decode([]byte{1,4,1}); err != frame.ErrSize { t.Fatal("длина > 1024", err) }
    if _, _, err := frame.Decode([]byte{1,0,3,65}); err != frame.ErrShort { t.Fatal("короткое тело", err) }
    p, rest, err = frame.Decode([]byte{2,0,0})
    if err != nil || p.Kind != 2 || len(p.Payload) != 0 || len(rest) != 0 { t.Fatal("пустое тело", p, rest, err) }
    for _, n := range []int{1,255,256,1023,1024} {
        body := bytes.Repeat([]byte{0x81},n)
        input := append([]byte{255,byte(n>>8),byte(n)},body...)
        input = append(input,3,0,0)
        before := bytes.Clone(input)
        packet,tail,e := frame.Decode(input)
        if e!=nil || packet.Kind!=255 || !bytes.Equal(packet.Payload,body) || !bytes.Equal(tail,[]byte{3,0,0}) {
            t.Fatalf("Длина %d: получили Kind=%d, тело %d байт, остаток %d байт, ошибка %v",n,packet.Kind,len(packet.Payload),len(tail),e)
        }
        if !reflect.DeepEqual(input,before) { t.Fatalf("Decode изменил исходные данные для длины %d",n) }
        input[3],input[n+3]=0,0
        if packet.Payload[0]!=0x81 || tail[0]!=3 { t.Fatalf("Длина %d: результат зависит от входного буфера",n) }
    }
}'''),
        "go test -timeout=10s -count=1 ./internal/frame",
    ]),
    AUDIT_SETUP,
    path="internal/frame/frame.go",
)

pool_answer = """package pool

func Collect(parts [][]byte) []byte {
    total := 0
    for _, p := range parts { total += len(p) }
    out := make([]byte, 0, total)
    for _, p := range parts { out = append(out, p...) }
    return out
}"""

go_task(
    "pool",
    "Сборка одного буфера",
    "Создай пакет internal/pool с функцией Collect(parts [][]byte) []byte. Верни один новый срез со всеми байтами parts по порядку. Для пустого набора верни пустой не-nil срез. Результат не должен разделять память с исходными частями. Заранее выдели буфер суммарной длины.\nПример\n[[\"ab\"],[\"c\"],[]] → \"abc\"\n[] → []",
    "Посчитай total, выдели make([]byte,0,total) и дописывай части.",
    "Функция append(out, p...) копирует байты в буфер out.",
    pool_answer,
    "\n".join([
        "set -e",
        write("internal/pool/forge_test.go", '''package pool_test

import (
    "bytes"
    "testing"
    "example.test/audit/internal/pool"
)

func TestCollect(t *testing.T) {
    a, b := []byte("ab"), []byte("c")
    got := pool.Collect([][]byte{a, b, nil})
    if string(got) != "abc" { t.Fatalf("%q", got) }
    got[0] = 'X'
    if a[0] != 'a' { t.Fatal("результат разделяет память с частью") }
    shared := []byte{4,5,6,7}
    merged := pool.Collect([][]byte{shared[:1],shared[2:]})
    if !bytes.Equal(shared,[]byte{4,5,6,7}) || !bytes.Equal(merged,[]byte{4,6,7}) {
        t.Fatalf("Части одного массива: исходный %v, результат %v",shared,merged)
    }
    one := pool.Collect([][]byte{shared})
    shared[0]=0
    if !bytes.Equal(one,[]byte{4,5,6,7}) { t.Fatal("Одна часть тоже требует копии") }
    empty := pool.Collect(nil)
    if empty == nil || len(empty) != 0 { t.Fatal("пустой результат") }
    if !bytes.Equal(pool.Collect([][]byte{}), []byte{}) { t.Fatal("пустой набор") }
}'''),
        "go test -timeout=10s -count=1 ./internal/pool",
    ]),
    AUDIT_SETUP,
    path="internal/pool/pool.go",
)

report_answer = """package report

import "example.test/audit/internal/frame"

func Summarize(packets []frame.Packet) map[uint8]int {
    out := map[uint8]int{}
    for _, p := range packets {
        out[p.Kind] += len(p.Payload)
    }
    return out
}"""

go_task(
    "report",
    "Сводка по видам",
    "Создай пакет internal/report с функцией Summarize(packets []frame.Packet) map[uint8]int. Для каждого вида Kind просуммируй длину Payload всех пакетов этого вида. Пустой вход даёт пустую не-nil map. Вход не меняй.\nПример\nPacket{Kind:1,Payload:[]byte(\"AB\")} и Packet{Kind:1,Payload:[]byte(\"C\")} → {1:3}",
    "Импортируй internal/frame и складывай длины в map по Kind.",
    "out[p.Kind] += len(p.Payload)",
    report_answer,
    "\n".join([
        "set -e",
        write("internal/frame/frame.go", frame_answer),
        write("internal/report/forge_test.go", '''package report_test

import (
    "reflect"
    "testing"
    "example.test/audit/internal/frame"
    "example.test/audit/internal/report"
)

func TestSummarize(t *testing.T) {
    packets := []frame.Packet{{Kind:1,Payload:[]byte("AB")},{Kind:1,Payload:[]byte("C")},{Kind:2,Payload:nil}}
    got := report.Summarize(packets)
    if !reflect.DeepEqual(got, map[uint8]int{1:3,2:0}) { t.Fatal(got) }
    if !reflect.DeepEqual(packets,[]frame.Packet{{Kind:1,Payload:[]byte("AB")},{Kind:1,Payload:[]byte("C")},{Kind:2,Payload:nil}}) { t.Fatal("Изменены исходные кадры") }
    if got:=report.Summarize([]frame.Packet{{Kind:255,Payload:make([]byte,1024)},{Kind:2},{Kind:255,Payload:[]byte{0}}}); !reflect.DeepEqual(got,map[uint8]int{255:1025,2:0}) { t.Fatal("Сумма длин по видам",got) }
    empty := report.Summarize(nil)
    if empty == nil || len(empty) != 0 { t.Fatal("nil map") }
}'''),
        "go test -timeout=10s -count=1 ./internal/report",
    ]),
    AUDIT_SETUP + "\n" + "mkdir -p internal/report\n" + write("internal/frame/frame.go", frame_answer),
    path="internal/report/report.go",
)

audit_main = """package main

import (
    "encoding/json"
    "fmt"
    "os"

    "example.test/audit/internal/frame"
    "example.test/audit/internal/report"
)

type output struct {
    Packets int            `json:"packets"`
    Bytes   int            `json:"bytes"`
    ByKind  map[uint8]int  `json:"by_kind"`
}

func main() {
    if len(os.Args) != 2 {
        fmt.Fprintln(os.Stderr, "usage: audit <file>")
        os.Exit(2)
    }
    data, err := os.ReadFile(os.Args[1])
    if err != nil {
        fmt.Fprintln(os.Stderr, err)
        os.Exit(1)
    }
    rest := data
    var packets []frame.Packet
    for len(rest) > 0 {
        var p frame.Packet
        p, rest, err = frame.Decode(rest)
        if err != nil {
            fmt.Fprintln(os.Stderr, err)
            os.Exit(1)
        }
        packets = append(packets, p)
    }
    total := 0
    for _, p := range packets { total += len(p.Payload) }
    enc := json.NewEncoder(os.Stdout)
    if err := enc.Encode(output{Packets: len(packets), Bytes: total, ByKind: report.Summarize(packets)}); err != nil {
        fmt.Fprintln(os.Stderr, err)
        os.Exit(1)
    }
}"""

go_task(
    "cli",
    "Командная строка разборщика",
    "Создай исполняемую программу cmd/audit/main.go. Она принимает обязательный аргумент — путь к бинарному файлу, разбирает все кадры через frame.Decode и печатает JSON только с полями packets (число кадров), bytes (сумма длин Payload) и by_kind (результат report.Summarize). Если нет аргумента, файл не читается или любой кадр повреждён, заверши программу с ненулевым кодом, объясни ошибку в stderr и оставь stdout пустым. Для пустого файла выведи packets=0, bytes=0 и by_kind={}.\nПример\nФайл из кадров [1,0,2,'A','B'] и [2,0,1,'C'] → {\"packets\":2,\"bytes\":3,\"by_kind\":{\"1\":2,\"2\":1}}",
    "Разбирай в цикле, пока остаток не пуст; итог собери в структуру и закодируй encoding/json.",
    "Не теряй ошибку Decode: выведи её в os.Stderr и заверши программу.",
    audit_main,
    "\n".join([
        "set -e",
        write("internal/frame/frame.go", frame_answer),
        write("internal/pool/pool.go", pool_answer),
        write("internal/report/report.go", report_answer),
        contracts.AUDIT_CLI,
    ]),
    AUDIT_SETUP + "\n" + "mkdir -p internal/report cmd/audit\n" + write("internal/frame/frame.go", frame_answer) + "\n" + write("internal/pool/pool.go", pool_answer) + "\n" + write("internal/report/report.go", report_answer),
    path="cmd/audit/main.go",
)

go_task(
    "entry",
    "Разбор заголовка без тела",
    "Создай пакет internal/frame с функцией Header(data []byte) (uint8, int, bool). Разбери первые три байта: верни Kind, длину из двух байтов от старшего к младшему и true. Если байтов меньше трёх, Kind равен 0 или длина больше 1024, верни 0, 0, false. Тело не читай и вход не меняй.\nПример\n[1,0,4,99] → 1, 4, true\n[0,0,1] → 0, 0, false",
    "Проверь количество байтов до чтения.",
    "Собери длину как int(data[1])*256+int(data[2]) и проверь границы.",
    """package frame

func Header(data []byte) (uint8, int, bool) {
    if len(data) < 3 { return 0, 0, false }
    kind := data[0]
    n := int(data[1])*256 + int(data[2])
    if kind == 0 || n > 1024 { return 0, 0, false }
    return kind, n, true
}""",
    "\n".join([
        "set -e",
        write("internal/frame/forge_test.go", '''package frame_test

import (
    "testing"
    "example.test/audit/internal/frame"
)

func TestHeader(t *testing.T) {
    if k,n,ok:=frame.Header([]byte{1,0,4,99}); !ok || k!=1 || n!=4 { t.Fatal(k,n,ok) }
    if _,_,ok:=frame.Header([]byte{0,0,1}); ok { t.Fatal("Kind 0") }
    if _,_,ok:=frame.Header([]byte{1,4,1}); ok { t.Fatal("Длина > 1024") }
    if _,_,ok:=frame.Header([]byte{1,0}); ok { t.Fatal("Короткий заголовок") }
    if k,n,ok:=frame.Header([]byte{2,0,0}); !ok || k!=2 || n!=0 { t.Fatal(k,n,ok) }
}'''),
        contracts.HEADER,
        "go test -timeout=10s -count=1 ./internal/frame",
    ]),
    AUDIT_SETUP,
    path="internal/frame/header.go",
)

go_task(
    "exam",
    "Дописать целое в буфер",
    "Создай пакет internal/pool с функцией AppendInt(dst []byte, v int) []byte. Допиши десятичную запись v в конец dst без пробелов и перевода строки. Префикс dst сохрани. Отрицательные значения начинаются со знака минус. Используй strconv.AppendInt.\nПример\ndst=[]byte(\"n=\"), v=42 → \"n=42\"\ndst=nil, v=-7 → \"-7\"",
    "Не выделяй промежуточную строку: append к dst.",
    "return strconv.AppendInt(dst, int64(v), 10)",
    """package pool

import "strconv"

func AppendInt(dst []byte, v int) []byte {
    return strconv.AppendInt(dst, int64(v), 10)
}""",
    "\n".join([
        "set -e",
        write("internal/pool/forge_test.go", '''package pool_test

import (
    "testing"
    "example.test/audit/internal/pool"
)

func TestAppendInt(t *testing.T) {
    if got:=pool.AppendInt([]byte("n="),42); string(got)!="n=42" { t.Fatal(string(got)) }
    if got:=pool.AppendInt(nil,-7); string(got)!="-7" { t.Fatal(string(got)) }
    if got:=pool.AppendInt([]byte("x"),0); string(got)!="x0" { t.Fatal(string(got)) }
}'''),
        contracts.APPEND,
        "go test -timeout=10s -count=1 ./internal/pool",
    ]),
    AUDIT_SETUP,
    path="internal/pool/append.go",
)

lesson156["figure"] = {"kind": "systemsProject", "after": 2}
lesson156["go"] = True
