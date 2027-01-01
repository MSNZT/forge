"""Large applied projects for the upgraded programs."""
from .authoring import add_lesson, prediction, opening_item, case_study, flag
from .spec import modules, task, write, sql

GO_SETUP = """mkdir -p internal/policy internal/upstream internal/gate internal/httpapi cmd/relay
cat > go.mod <<'FORGE_EOF'
module example.test/relay

go 1.24
FORGE_EOF"""


def go_task(slug, title, goal, note, hint, answer, check, setup="", path=""):
    if path:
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
        "В этом проекте мы собираем части одного сервиса в одном модуле Go. У сервиса три ответственности. Пакет policy выбирает паузу перед следующей попыткой. Пакет upstream выполняет запрос и решает, повторять ли его. Пакет gate ограничивает число одновременно выполняемых работ. Пакет httpapi соединяет ограничитель, дедлайн и бизнес-операцию в HTTP-ответ. Каждый следующий шаг опирается на предыдущий, но проверять пакеты можно отдельно.",
        "Пауза между попытками растёт, чтобы не занимать все обработчики одновременными повторами. Если первая пауза равна 100 мс, следующая — 200 мс, затем 400 и 800 мс. Верхняя граница защищает от ожидания в десятки минут. Формула base × 2^attempt легко переполняет разрядную сетку при большом attempt, поэтому удваивай с проверкой предела. Отрицательный attempt и неположительная база не задают осмысленную паузу: верни нулевую длительность.",
        "HTTP-клиент считает ответом даже код 503. Повторять имеет смысл только временные отказы: 502, 503 и 504. Ответ 400 или 404 означает, что запрос уже отклонён по существу и повтор не исправит запрос. Тело каждого ответа нужно закрыть, иначе соединение не вернётся в пул. Перед ожиданием проверь контекст: если срок запроса истёк, новая попытка не нужна. Параметр attempts задаёт общее число вызовов, а не число повторов. Значение 0 считай равным одной попытке.",
        "Ограничитель нагрузки хранит число свободных мест. В Go для этого подходит буферизованный канал: отправка значения занимает место, получение освобождает. Неблокирующая попытка занимает место только при наличии свободного. Ожидающая операция должна одновременно ждать место и отмену контекста. Нельзя сначала проверять ctx.Err, а потом блокироваться на канале: между проверкой и ожиданием контекст может отмениться. Выбор между двумя каналами в select решает эту задачу. Лишний вызов Release не должен ломать учёт мест.",
        "HTTP-обработчик соединяет все решения. На /health он отвечает 200 и текстом ok, не занимая место в ограничителе. На /work он пытается занять место без ожидания: если сервис уже перегружен, клиент сразу получает 503 и текст busy. После получения места обработчик создаёт контекст с тайм-аутом и передаёт его операции. Если операция не уложилась в срок, верни 504 и текст timeout. Обычная ошибка операции даёт 500 и текст error. Успешный результат возвращается с кодом 200. Неверный метод запроса даёт 405.",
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
    "Проект состоит из нескольких пакетов, поэтому редактор одного файла здесь не открывается. Создавай и правь файлы в терминале, например nano internal/policy/policy.go. После выхода из nano запускай go test ./... из /lab. Каждое задание начинается с отдельной копии проекта, переносить файлы вручную не нужно.",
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
        "go test -count=1 ./internal/policy",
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
    "Создай пакет внутреннего пакета internal/upstream с функцией Fetch(ctx context.Context, c *http.Client, url string, attempts int, pause time.Duration) (int, error). Выполни GET через переданный клиент. Повторяй запрос только при кодах 502, 503 и 504, не больше attempts вызовов всего. Значение attempts меньше 1 считай одной попыткой. Тело каждого ответа закрывай до следующего вызова или возврата. Верни последний полученный HTTP-код и nil, если ответ получен. При ошибке соединения верни 0 и ошибку без повтора. Перед каждой попыткой и во время паузы учитывай ctx.\nПример\nОтветы 503, 502, 200 при attempts=3 → код 200, три обращения\nТри ответа 503 при attempts=2 → код 503, два обращения",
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
    _ = fmt.Sprint
}'''),
        "go test -count=1 ./internal/upstream",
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
    if err := (&*l).Acquire(ctx2); err == nil { t.Fatal("отменённый контекст") }
    got := 0
    l2 := gate.New(4)
    for i := 0; i < 40; i++ {
        if l2.TryAcquire() { got++ }
    }
    if got != 4 { t.Fatalf("занято %d мест при ёмкости 4", got) }
}'''),
        "go test -count=1 ./internal/gate",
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
        sem := make(chan struct{}, max(1, limit))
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

# The limiter inside New must be shared between requests, not created per request.
api_answer = api_answer.replace(
    "return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {\n",
    "sem := make(chan struct{}, max(1, limit))\n    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {\n",
).replace(
    "        sem := make(chan struct{}, max(1, limit))\n        select {",
    "        select {",
)

go_task(
    "api",
    "HTTP-обработчик с дедлайном",
    "Создай пакет internal/httpapi с функцией New(limit int, timeout time.Duration, work func(context.Context) (string, error)) http.Handler. Ограничитель мест общий для всех запросов одного обработчика; limit меньше 1 считай равным 1. GET /health отвечает 200 и текстом ok без занятия места. GET /work пытается занять место без ожидания: при занятости верни 503 и текст busy. Иначе вызови work с контекстом запроса, ограниченным timeout, если timeout > 0. При ошибке work из-за истёкшего срока верни 504 и текст timeout, при другой ошибке — 500 и текст error. При успехе верни 200 и строку результата. Для не-GET верни 405; неизвестный путь — 404.\nПример\nЗанятая единственная операция: второй запрос получает 503 busy\nwork ждёт дольше timeout → 504 timeout\nwork вернул \"40\" → 200 40",
    "Ограничитель должен быть создан один раз до возврата HandlerFunc.",
    "Создай канал мест до возврата http.HandlerFunc; проверяй ctx.Err после work.",
    api_answer,
    "\n".join([
        "set -e",
        write("internal/policy/policy.go", backoff_answer),
        write("internal/httpapi/forge_test.go", '''package httpapi_test

import (
    "context"
    "errors"
    "io"
    "net/http"
    "net/http/httptest"
    "testing"
    "time"
    "example.test/relay/internal/httpapi"
)

func TestAPI(t *testing.T) {
    started := make(chan struct{})
    release := make(chan struct{})
    h := httpapi.New(1, 70*time.Millisecond, func(ctx context.Context) (string, error) {
        select { case <-started: default: close(started) }
        select {
        case <-release:
            return "ok", nil
        case <-ctx.Done():
            return "", ctx.Err()
        }
    })
    srv := httptest.NewServer(h)
    defer srv.Close()
    resp, err := http.Get(srv.URL + "/health")
    if err != nil || resp.StatusCode != 200 { t.Fatalf("health %v %v", resp, err) }
    body, _ := io.ReadAll(resp.Body); resp.Body.Close()
    if string(body) != "ok" { t.Fatalf("health body %q", body) }
    done := make(chan int, 1)
    go func() {
        r, err := http.Get(srv.URL + "/work")
        if err != nil { done <- 0; return }
        io.Copy(io.Discard, r.Body); r.Body.Close(); done <- r.StatusCode
    }()
    <-started
    r2, err := http.Get(srv.URL + "/work")
    if err != nil { t.Fatal(err) }
    b2, _ := io.ReadAll(r2.Body); r2.Body.Close()
    if r2.StatusCode != 503 || string(b2) != "busy" { t.Fatalf("busy %d %q", r2.StatusCode, b2) }
    close(release)
    if code := <-done; code != 200 { t.Fatalf("first %d", code) }
    r3, err := http.Get(srv.URL + "/work")
    if err != nil { t.Fatal(err) }
    io.Copy(io.Discard, r3.Body); r3.Body.Close()
    // This second call has no release, so it must time out.
    if r3.StatusCode != 504 { t.Fatalf("timeout %d", r3.StatusCode) }
    _ = errors.Is
    h2 := httpapi.New(1, time.Second, func(context.Context) (string, error) { return "", errors.New("bad") })
    rr := httptest.NewRecorder()
    h2.ServeHTTP(rr, httptest.NewRequest("GET", "/work", nil))
    if rr.Code != 500 { t.Fatalf("error %d", rr.Code) }
    rr = httptest.NewRecorder()
    h2.ServeHTTP(rr, httptest.NewRequest("POST", "/work", nil))
    if rr.Code != 405 { t.Fatalf("method %d", rr.Code) }
}'''),
        "go test -count=1 ./internal/httpapi",
    ]),
    GO_SETUP + "\n" + write("internal/policy/policy.go", backoff_answer),
    path="internal/httpapi/api.go",
)

# The timeout test above needs a server that blocks on the second successful call.
api_answer_fixed = api_answer.replace(
    "        result, err := work(ctx)",
    "        result, err := work(ctx)",
)

# Replace the generated test with a deterministic one for two sequential calls.
# (The first path is kept simple: a work function that blocks only when asked.)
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
    "testing"
    "time"
    "example.test/relay/internal/httpapi"
)

func TestAPI(t *testing.T) {
    release := make(chan struct{})
    started := make(chan struct{})
    calls := 0
    h := httpapi.New(1, 70*time.Millisecond, func(ctx context.Context) (string, error) {
        calls++
        n := calls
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
    resp, err := http.Get(srv.URL + "/health")
    if err != nil || resp.StatusCode != 200 { t.Fatalf("health %v %v", resp, err) }
    b, _ := io.ReadAll(resp.Body); resp.Body.Close()
    if string(b) != "ok" { t.Fatalf("health body %q", b) }
    done := make(chan int, 1)
    go func() {
        r, err := http.Get(srv.URL + "/work")
        if err != nil { done <- 0; return }
        io.Copy(io.Discard, r.Body); r.Body.Close(); done <- r.StatusCode
    }()
    <-started
    r2, err := http.Get(srv.URL + "/work")
    if err != nil { t.Fatal(err) }
    b2, _ := io.ReadAll(r2.Body); r2.Body.Close()
    if r2.StatusCode != 503 || string(b2) != "busy" { t.Fatalf("busy %d %q", r2.StatusCode, b2) }
    close(release)
    if code := <-done; code != 200 { t.Fatalf("first %d", code) }
    r3, err := http.Get(srv.URL + "/work")
    if err != nil { t.Fatal(err) }
    b3, _ := io.ReadAll(r3.Body); r3.Body.Close()
    if r3.StatusCode != 504 || string(b3) != "timeout" { t.Fatalf("timeout %d %q", r3.StatusCode, b3) }
    r4, err := http.Get(srv.URL + "/work")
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
    "go test -count=1 ./internal/httpapi",
])
# Point the API task at the deterministic check.
for lesson in modules:
    if lesson["id"] == "147":
        for item in lesson["items"]:
            if item["id"] == "147-api":
                item["check"] = api_check
from .spec import tasks as _tasks
_tasks["147-api"]["check"] = api_check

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
    v:=policy.Plan(80,ms,250*ms);if len(v)!=80||v[79]!=250*ms{t.Fatal(v[79])}
}'''),
        "go test -count=1 ./internal/policy",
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
    "Создай пакет internal/gate с функцией RunAll(ctx context.Context, limit int, jobs []func(context.Context) error) []error. Запусти все задачи одновременно, но не более limit штук в работе; limit меньше 1 считай равным 1. Верни срез ошибок той же длины и в том же порядке, что и jobs; nil-задача не выполняется и даёт nil. Если контекст отменён до получения места, верни ctx.Err() для этой позиции. После отмены контекста новые задачи не должны начинать работу.\nПример\nДве задачи с limit=1 выполняются по очереди\nОшибка второй задачи стоит в результате на позиции 1",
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
            if n>peak.Load(){peak.Store(n)}
            time.Sleep(10*time.Millisecond)
            if i==3{return boom}
            return nil
        }
    }
    errs:=gate.RunAll(context.Background(),2,jobs)
    if len(errs)!=5 || errs[3]!=boom || peak.Load()>2 { t.Fatalf("errs=%v peak=%d",errs,peak.Load()) }
    ctx,cancel:=context.WithCancel(context.Background());cancel()
    errs=gate.RunAll(ctx,1,jobs[:1])
    if errs[0]==nil { t.Fatal("отмена") }
}'''),
        "go test -count=1 ./internal/gate",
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
        "Отчёт для магазина начинается с вопроса и единицы наблюдения. Недельная выручка отвечает на вопрос о деньгах за календарную неделю, а число покупателей — о людях. Один человек с двумя заказами увеличит выручку дважды, но в число покупателей войдёт один раз. Поэтому агрегаты считают по разным выражениям и не смешивают заказы с клиентами. Неделю удобно получить функцией date_trunc('week', day), приведя результат к типу date. В PostgreSQL неделя начинается в понедельник.",
        "Для сравнения поведения клиентов используют когорты. Когорта здесь — покупатели с одинаковой датой первой оплаты. Дату первой оплаты находят через MIN(day) после фильтра status = 'paid'. Повторной покупкой в течение трёх дней считаем хотя бы один оплаченный заказ в дни от first_day + 1 до first_day + 3 включительно. День первой покупки в окно возврата не входит. Два заказа в один день дают одну повторную покупку, поэтому проверку удобно записать через EXISTS или предварительно сгруппировать заказы по клиенту и дню.",
        "Неполные наблюдения нельзя включать в знаменатель удержания. Если выгрузка полна по 6 января 2026 года, у клиента с первой оплатой 4 января окно из трёх дней заканчивается 7 января. Такой клиент ещё не мог вернуться во всём окне, и его отсутствие в данных не означает отказ. В проектном запросе учитывай только клиентов с first_day <= DATE '2026-01-03'. При другом размере окна граница меняется: last_day = cutoff - window. Оплаты за 6 января при этом остаются доступны для поиска возвратов.",
        "Сегментация переводит числовую сумму в понятную группу. В проекте порог 1000 рублей и 300 рублей задаёт три сегмента. Сумма считается только по оплаченным заказам клиента. Сегмент вычисляется после группировки по client_id: сначала получаем total, затем CASE относит клиента к группе. Нельзя применять CASE к каждой строке заказа, иначе один клиент с двумя заказами по 200 рублей попадёт в разные сегменты. Внешний запрос группирует уже готовые строки клиентов по названию сегмента.",
        "Накопительная сумма по дням показывает темп продаж. Выражение sum(revenue) OVER (ORDER BY day) считает сумму всех строк с датой не позже текущей. Для этого нужен подзапрос, который уже вернул по одной строке на день. Если оконная функция окажется внутри того же SELECT, где идёт GROUP BY, порядок вычислений может вас запутать. Сначала агрегируй заказы по дням, затем навесь окно на готовый результат. Дни без оплат сохраняй со значением 0, чтобы график не пропускал даты.",
        "Проверки запускаются на нескольких наборах данных, включая пустые таблицы. В пустой таблице недельный отчёт возвращает ноль строк, а итоговые показатели должны быть корректными: NULL там, где знаменатель равен нулю, и 0 там, где сумма по пустому множеству определена. Проверяй не только основной пример, но и дни без оплат, повторные заказы одного клиента и клиентов без покупок.",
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
        "На одном дне сумма может быть NULL, если оплат не было. coalesce заменяет NULL нулём только после агрегации. FILTER относится к конкретной агрегатной функции, а не ко всему запросу.",
        "Что произойдёт с днём, где есть только отменённые заказы?",
        "GROUP BY сохранит день, COUNT(*) посчитает отмены, а SUM с FILTER вернёт NULL, который coalesce превратит в 0.",
    ),
    case_study('Пропущенная неделя', 'В отчёте за неделю нет строки для дня без оплат. Что проверить?', 'Если день есть в orders, GROUP BY day сохранит его. Пропуск строки означает, что отчёт строился не по orders или фильтр status=paid стоял в WHERE до группировки.'),
    env="pg",
)

lesson148["guide"] = [[
    "Порядок вычисления оконной функции",
    "Сначала выполняются FROM, WHERE и GROUP BY, затем оконные функции, затем ORDER BY и LIMIT. Поэтому окно, которое ссылается на выражение агрегата, должно стоять снаружи или использовать тот же уровень группировки. Надёжнее вынести дневную сумму в CTE и посчитать накопление снаружи.",
    "WITH daily AS (\n  SELECT day, sum(amount) AS revenue\n  FROM orders WHERE status='paid' GROUP BY day\n)\nSELECT day, sum(revenue) OVER (ORDER BY day) FROM daily;",
    "Оконная функция не сворачивает строки: каждая дата остаётся отдельной строкой с накопленным значением.",
    3,
]]

sql(
    "weekly",
    "Выручка по неделям",
    "В answer.sql верни по одной строке на каждую неделю, в которой есть хотя бы один заказ любого статуса. Выведи дату понедельника недели, число оплаченных заказов, сумму оплат в копейках и число различных клиентов с оплатой. Дни без оплат дают ноль в сумме и числе покупателей. Сортируй по дате по возрастанию.\nПример\nЗаказы 1 и 3 января попадают в одну неделю с понедельником 2025-12-29. В этой неделе 4 оплаты, выручка 700 и 2 покупателя.",
    "Сумму и количество покупателей ограничивай FILTER, но группируй все строки.",
    "date_trunc('week', day)::date даёт понедельник; coalesce(sum(...) FILTER (...),0).",
    "SELECT date_trunc('week',day)::date AS week, count(*) FILTER (WHERE status='paid') AS paid_orders, coalesce(sum(amount) FILTER (WHERE status='paid'),0) AS revenue, count(DISTINCT client_id) FILTER (WHERE status='paid') AS buyers FROM orders GROUP BY 1 ORDER BY 1;",
)

sql(
    "cohorts",
    "Трёхдневное возвращение",
    "Для каждого покупателя найди дату первой оплаты. Включи только покупателей с первой оплатой не позже 3 января 2026 года. Клиент вернулся, если у него есть оплаченный заказ в один из дней с first_day+1 по first_day+3 включительно. По дате первой оплаты верни дату, размер когорты, число вернувшихся и процент вернувшихся, округлённый до двух знаков. Сортируй по дате.\nПример\nДля исходных данных покупатель 1 начал 1 января и больше не платил после 3 января: у него есть оплата 3 января, это день +2, поэтому он вернулся. Итог по когорте 1 января: размер 1, вернувшихся 1, 100.00.",
    "День +2 входит в окно +1…+3, а день +0 не входит.",
    "Сначала CTE first_buy, затем EXISTS по условиям day > d AND day <= d + 3.",
    "WITH first_buy AS (SELECT client_id,min(day) AS d FROM orders WHERE status='paid' GROUP BY client_id), observed AS (SELECT f.d, EXISTS(SELECT 1 FROM orders o WHERE o.client_id=f.client_id AND o.status='paid' AND o.day > f.d AND o.day <= f.d + 3) AS back FROM first_buy f WHERE f.d <= DATE '2026-01-03') SELECT d, count(*), count(*) FILTER (WHERE back), round(100.0*count(*) FILTER (WHERE back)/count(*),2) FROM observed GROUP BY d ORDER BY d;",
)

sql(
    "segments",
    "Сегменты покупателей",
    "По оплаченным заказам посчитай для каждого клиента сумму amount. Клиент с суммой от 1000 входит в vip, от 300 до 999 — в regular, меньше 300 — в small. Клиенты без оплат в отчёт не входят. Верни сегмент, число клиентов и общую сумму оплат в сегменте. Сортируй по названию сегмента по возрастанию.\nПример\nКлиент с оплатами 200 и 200 попадёт в regular с суммой 400. Два клиента по 150 дадут small: 2 клиента, сумма 300.",
    "Суммируй по клиенту до применения CASE.",
    "Сделай CTE totals, затем CTE с CASE и сгруппируй снаружи.",
    "WITH totals AS (SELECT client_id,sum(amount) AS total FROM orders WHERE status='paid' GROUP BY client_id), seg AS (SELECT CASE WHEN total>=1000 THEN 'vip' WHEN total>=300 THEN 'regular' ELSE 'small' END AS segment, total FROM totals) SELECT segment,count(*),sum(total) FROM seg GROUP BY segment ORDER BY segment;",
)

sql(
    "running",
    "Накопительная выручка",
    "Для каждой даты, встречающейся в orders, верни день, выручку по оплаченным заказам этой даты и накопительную выручку всех оплаченных заказов с начала истории до этого дня включительно. Дни без оплат сохраняй с нулевой дневной выручкой. Сортируй по дню.\nПример\n1 января оплачено 100, 2 января 0, 3 января 500. Строки: (1 января,100,100), (2 января,0,100), (3 января,500,600).",
    "Сначала получи одну строку на день, затем примени оконную сумму.",
    "WITH daily AS (...) SELECT day, revenue, sum(revenue) OVER (ORDER BY day).",
    "WITH daily AS (SELECT day, coalesce(sum(amount) FILTER (WHERE status='paid'),0) AS revenue FROM orders GROUP BY day) SELECT day,revenue,sum(revenue) OVER (ORDER BY day) FROM daily ORDER BY day;",
)

sql(
    "entry",
    "Новые покупатели по неделям",
    "В answer.sql выведи по одной строке на неделю, в которой есть первая оплата хотя бы у одного клиента. Первая оплата клиента — минимальная дата его заказа со статусом paid. Верни дату понедельника недели и число клиентов, чья первая оплата попала в эту неделю. Сортируй по дате.\nПример\nЕсли двое клиентов впервые заплатили 1 января, а один 3 января, все трое попадут в неделю с понедельником 2025-12-29; результат — одна строка с числом 3.",
    "Сначала найди одну дату на клиента, затем группируй по неделе.",
    "CTE с GROUP BY client_id и min(day), снаружи date_trunc и count(*).",
    "WITH f AS (SELECT client_id,min(day) AS d FROM orders WHERE status='paid' GROUP BY client_id) SELECT date_trunc('week',d)::date,count(*) FROM f GROUP BY 1 ORDER BY 1;",
)

sql(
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
        "Выпуск начинается не с копирования файлов, а с вопроса, что именно считается готовым артефактом. В проекте версия описана небольшим файлом releases/vN с двумя свойствами: catalog и schema. Свойство catalog=ready означает, что каталог читается, schema=2 — что данные совместимы с новой версией приложения. Проверка probe подтверждает поведение кандидата до публикации и активной версии после неё. Код возврата 0 означает успех, ненулевой код — отказ.",
        "Перед переключением кандидат проходит два независимых шага. check запускает проверки версии и отвечает за тесты, probe проверяет наблюдаемое поведение. В примере v4 проходит probe, но проваливает check, а v2 проходит check, но проваливает probe. Ни один из этих случаев не должен менять активную версию. До переключения полезно сохранить номер текущей версии, чтобы при ошибке после переключения было куда вернуться.",
        "Переключение active-версии должно быть атомарным для читателей. Сначала запиши новый номер во временный файл рядом, затем переименуй его через mv в current. В пределах одной файловой системы переименование заменяет имя одной операцией. Открытый ранее процесс продолжает видеть старый объект, а новый читатель получает новый. Если записать current напрямую через >, читатель между усечением и записью может увидеть пустой файл.",
        "Автоматический выпуск должен останавливаться на первой ошибке. В Bash для этого удобно включить set -eu. Оператор && выполняет следующий шаг только при коде 0, но длинная цепочка плохо читается и не даёт сохранить старое состояние. Пиши шаги последовательно и проверяй результат. Запуск check и probe до switch защищает пользователей от заведомо плохого кандидата. После switch обязательно проверь активную версию: конфигурация могла измениться между проверкой и переключением.",
        "Аудит выпуска отвечает на вопросы «что сейчас работает», «когда это переключили» и «кто проверял». В проекте журнал releases.log хранит переходы вида v1 -> v2, а actions.log — вызовы check, probe и switch. Не переписывай историю вручную и не удаляй неудачные проверки: они нужны для разбора инцидента. Скрипт verify должен возвращать 0 только тогда, когда active-версия существует, проходит probe и совпадает с последней записью истории. При любом несоответствии верни ненулевой код.",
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
        "Проверки отвечают на разные вопросы. В фикстуре v4 проходит probe, но не check, а v2 проходит check, но не probe.",
        0,
    ),
    (
        "./release check v3\n./release probe v3\n./release switch v3\n./release probe",
        "Сначала проверяется тестовая часть, затем поведение кандидата. После переключения probe без аргумента проверяет уже активную версию. Если любой шаг вернул ошибку, set -e остановит скрипт до следующего действия.",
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
])

release_task(
    "inspect",
    "Отчёт о кандидатах",
    "В /lab активна сломанная версия v2. Проверь кандидатов v1, v2, v3 и v4 командой ./release probe ВЕРСИЯ в этом порядке и запиши строки вывода в candidates.txt. Отказ проверки не должен останавливать сбор отчёта: сохрани и строки с 503. Активную версию оставь v2.\nПример\nВ candidates.txt четыре строки\nv1 /catalog 200\nv2 /catalog 503\nv3 /catalog 200\nv4 /catalog 200",
    "Оператор || true позволяет продолжить после ожидаемой неуспешной проверки.",
    "Записывай вывод в файл в порядке v1, v2, v3, v4.",
    "./release probe v1 > candidates.txt\nfor v in v2 v3 v4; do ./release probe $v >> candidates.txt || true; done",
    guard149 + """
test "$(cat current)" = v2
diff <(printf 'v1 /catalog 200\\nv2 /catalog 503\\nv3 /catalog 200\\nv4 /catalog 200\\n') candidates.txt
grep -qx v1 probes.log && grep -qx v4 probes.log""",
)

broken_gate_149 = """#!/bin/bash
# Сейчас скрипт пропускает ошибки проверки. Исправь его.
./release check "$1"
./release switch "$1"
./release probe"""
release_task(
    "gate",
    "Конвейер без ложного выпуска",
    "Создай исполняемый скрипт deploy, который запускают как bash deploy ВЕРСИЯ. Сначала выполни ./release check для кандидата, затем ./release probe для него же. Только после обеих успешных проверок переключи активную версию и проверь её без номера версии. Если любая проверка не прошла, верни ненулевой код, не меняя current. Скрипт будет запускаться в отдельной копии стенда; не используй абсолютные пути к /lab.\nПример\nПри active=v1: bash deploy v2 завершится ошибкой, v1 останется активной\nbash deploy v4 остановится на check\nbash deploy v3 переключит на v3 и проверит активный каталог",
    "set -eu и последовательные строки проще отладить, чем длинная цепочка &&.",
    "Сохрани текущую версию перед switch; после switch проверь probe без аргумента.",
    """#!/bin/bash
set -eu
target=${1:?Укажи версию}
./release check "$target"
./release probe "$target"
./release switch "$target"
./release probe""",
    guard149 + """
test -s deploy
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r deploy release releases checks "$dir"
cd "$dir"
echo v1 > current
: > probes.log
: > actions.log
if bash deploy v2; then echo 'Пропущена ошибка probe'; exit 1; fi
test "$(cat current)" = v1
grep -qx 'check v2' actions.log
grep -qx 'probe v2 v2' actions.log
if grep -q 'switch' actions.log; then echo 'Переключение после ошибки probe'; exit 1; fi
: > probes.log
: > actions.log
if bash deploy v4; then echo 'Пропущена ошибка check'; exit 1; fi
test "$(cat current)" = v1
! grep -q 'probe v4' actions.log
: > probes.log
: > actions.log
bash deploy v3
test "$(cat current)" = v3
awk '/^check v3$/ {c=1} /^probe v3 v3$/ && c {p=1} /^switch v3$/ && p {s=1} /^probe active v3$/ && s {ok=1} END {exit !ok}' actions.log
grep -qx 'v1 -> v3' releases.log""",
    file="deploy",
    starter=broken_gate_149,
)

release_task(
    "restore",
    "Вернуть рабочий каталог",
    "Активная версия v2 не отдаёт каталог. Проверь кандидата v3 до переключения, затем переключись на него. После переключения проверь активный каталог без указания версии и сохрани его вывод в after.txt. Сохрани файлы версий, журнал history и программу release.\nПример\nПосле восстановления ./release status показывает active=v3 и catalog=ready\nВ after.txt строка v3 /catalog 200",
    "Сначала проверка кандидата, потом переключение, потом проверка активного адреса.",
    "Три команды: probe v3, switch v3, probe > after.txt.",
    "./release probe v3\n./release switch v3\n./release probe > after.txt",
    guard149 + """
test "$(cat current)" = v3
grep -qx 'v2 -> v3' releases.log
grep -qx 'v3 /catalog 200' after.txt
awk '/^probe v3 v3$/ {p=1} /^switch v3$/ && p {s=1} /^probe active v3$/ && s {ok=1} END {exit !ok}' actions.log""",
)

release_task(
    "verify",
    "Скрипт аудита",
    "Создай исполняемый скрипт verify без аргументов. Он должен возвращать 0, только если: активная версия указана в current; её файл существует и проходит проверки каталога и совместимости; последняя строка releases.log заканчивается на \"-> <активная версия>\". Если любое условие нарушено, верни ненулевой код. Скрипт проверяется на копиях стенда с разными состояниями.\nПример\nДля исправного стенда с active=v3 скрипт возвращает 0\nЕсли current указывает на v2, скрипт возвращает ненулевой код",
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
if bash verify; then echo 'История не совпала с active'; exit 1; fi""",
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
    "Создай исполняемый скрипт preflight, который принимает версию аргументом, запускает только ./release check и при успехе печатает одну строку preflight ВЕРСИЯ ok. При ошибке проверки верни ненулевой код и не меняй current. Скрипт проверяется на копии стенда.\nПример\nbash preflight v3 → код 0 и строка preflight v3 ok\nbash preflight v4 → ненулевой код",
    "Проверка не должна переключать версию.",
    "Используй ./release check \"$1\" и set -eu.",
    release_entry,
    guard149 + """
test -s preflight
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp -r preflight release releases checks current releases.log probes.log actions.log "$dir"
cd "$dir"
test "$(bash preflight v3)" = 'preflight v3 ok'
if bash preflight v4; then echo 'Плохие тесты прошли'; exit 1; fi
test "$(cat current)" = v2""",
    file="preflight",
    starter="#!/bin/bash\n# Запусти проверку версии из первого аргумента\n",
)

release_exam = """#!/bin/bash
set -eu
target=${1:?}
./release probe "$target" >/dev/null
./release switch "$target" >/dev/null
echo "switched $target" """
release_task(
    "exam",
    "Безопасное переключение",
    "Создай исполняемый скрипт switch-safe, который принимает версию аргументом. Он должен проверить кандидата через ./release probe, затем переключиться и напечатать строку switched ВЕРСИЯ. При неудачной проверке верни ненулевой код без переключения. Если версия уже активна, повторный вызов тоже допустим и не должен ломать журнал.\nПример\nbash switch-safe v3 переключает на v3\nbash switch-safe v2 завершается ошибкой и оставляет current прежним",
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
if bash switch-safe v2; then echo 'Плохая версия переключена'; exit 1; fi
test "$(cat current)" = v1
test "$(bash switch-safe v3)" = 'switched v3'
test "$(cat current)" = v3
bash switch-safe v3
test "$(cat current)" = v3""",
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

service150 = """import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ORDERS = json.loads(Path('orders.json').read_text())

class Handler(BaseHTTPRequestHandler):
    def send(self, code, body=b''):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/health':
            self.send(200, b'ok')
        elif self.path.startswith('/api/orders/'):
            raw = self.path.split('/api/orders/', 1)[1].split('?', 1)[0]
            # TODO: разобрать номер, вернуть 400 для нечислового,
            # 404 для отсутствующего и 200 с JSON заказа из ORDERS.
            self.send(501)
        else:
            self.send(404)

HTTPServer(('127.0.0.1', 9000), Handler).serve_forever()"""

service150_answer = service150.replace(
    """            raw = self.path.split('/api/orders/', 1)[1].split('?', 1)[0]
            # TODO: разобрать номер, вернуть 400 для нечислового,
            # 404 для отсутствующего и 200 с JSON заказа из ORDERS.
            self.send(501)""",
    """            raw = self.path.split('/api/orders/', 1)[1].split('?', 1)[0]
            if not raw.isdigit():
                self.send(400, b'{"error":"bad id"}')
                return
            order = next((o for o in ORDERS if o['id'] == int(raw)), None)
            if order is None:
                self.send(404, b'{"error":"not found"}')
                return
            self.send(200, json.dumps(order).encode())""",
)
service150_setup = write("service.py", service150) + "\n" + write(
    "orders.json",
    '[{"id": 17, "amount": 420, "currency": "RUB"}, {"id": 23, "amount": 990, "currency": "RUB"}]',
) + "\n" + write(
    "orders_bad.json",
    '{not json',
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
    "Собери маршруты, заголовки, сервис заказов и журнал запросов вокруг одного Nginx.",
    [
        "В проекте один Nginx обслуживает три вида запросов. Локальный /health отвечает сам прокси, не беспокоя приложение. Пути /api/ уходят в Python-сервис на 127.0.0.1:9000, причём приложение должно получить исходный путь целиком. Файлы /assets/ отдаются с диска из каталога assets. Всё остальное возвращает 404. Один набор location покрывает границы: /api без слеша, /apiother и /assets/missing не должны случайно попадать в чужое правило.",
        "При проксировании важно, что upstream увидит в Host. По умолчанию это адрес назначения 127.0.0.1:9000, а не домен клиента. Переменная $host содержит имя из запроса без порта. Заголовок X-Request-ID удобно генерировать на краю через $request_id и передавать в приложение, а также возвращать клиенту через add_header. Тогда один идентификатор связывает запись в журнале прокси, лог приложения и ответ пользователю. Заголовок X-Real-IP должен содержать адрес прямого TCP-клиента $remote_addr, а не присланное клиентом значение.",
        "Сервис заказов отвечает по пути /api/orders/НОМЕР. Если продолжение пути не является целым числом, ответ 400 с JSON {\"error\":\"bad id\"}. Если заказ отсутствует в orders.json, ответ 404 с JSON {\"error\":\"not found\"}. Для существующего заказа верни 200 и JSON с полями id, amount и currency из файла. Порядок полей в ответе не важен, но Content-Type должен быть application/json. Для /health сервис отдаёт 200 и текст ok. Не зашивай номера и суммы в код: данные должны читаться из orders.json.",
        "Журнал запросов показывает, что произошло на краю. Формат задаётся директивой log_format с именем, например forge. В строку полезно включить $request_id, $status и $request_uri. Директива access_log access.log forge включает запись в файл относительно префикса Nginx. В этом стенде `access_log off;` уже стоит в блоке http: замени его на access_log access.log forge; и объяви формат до server. После запуска и остановки Nginx файл содержит одну строку на каждый запрос.",
        "Проверки запускают Nginx заново с твоей конфигурацией. Не оставляй собственный процесс на 8080: перед проверкой останови его через kill -QUIT \"$(cat nginx.pid)\" или не запускай вручную вовсе. Команда nginx -t проверяет синтаксис, но не поведение. Для ручной проверки запусти Nginx с -p \"$PWD/\" -c nginx.conf и отправляй curl -i на 127.0.0.1:8080. Ответ приложения сравни с прямым запросом на 127.0.0.1:9000.",
        "В проекте четыре независимых шага. Сначала маршруты и статика, затем заголовки, затем Python-сервис и в конце журнал. Каждый шаг проверяется отдельно, но в реальной работе они складываются в один запрос: клиент проходит Nginx, получает заголовок, приложение читает orders.json, а завершение запроса попадает в access.log. Такой набор файлов проще отлаживать по частям.",
    ],
    [
        "Три маршрута одного прокси",
        "Заголовки и идентификатор запроса",
        "Сервис заказов",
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
            "Понадобятся уроки 32 и 118 про Nginx, а также 10 и 81 про HTTP. Базовый Python-сервер уже готов в файле service.py; допиши только обработчик заказов.",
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
        "location = /health { default_type text/plain; return 200 \"ok\"; }\nlocation /api/ { proxy_pass http://127.0.0.1:9000; }\nlocation /assets/ { root .; }\nlocation / { return 404; }",
        "Точное правило = /health не поглощает /health/. Префикс /api/ передаётся вместе с URI. root . складывает путь /assets/build.txt с каталогом assets. Остальное явно возвращает 404.",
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
    task(slug, title, goal, note, hint, answer, nginx_check(test), setup, file=file, starter=starter)


proxy_task(
    "routes",
    "Три маршрута",
    "В routes.conf настрой Nginx. Для точного пути /health верни 200 и текст ok независимо от параметров запроса. Для префикса /api/ проксируй запросы на 127.0.0.1:9000, сохраняя полный путь и параметры. Для /assets/ отдавай файлы из каталога assets. На остальных путях верни 404. Проверка запускает Nginx сама; не оставляй свой процесс на 8080.\nПример\nGET /health?x=1 → 200 ok\nGET /api/orders/17?full=1 → приложение получает /api/orders/17?full=1\nGET /assets/build.txt → release-17\nGET /other → 404",
    "Не используй proxy_pass с путём после порта, если нужно сохранить исходный URI.",
    "Четыре location: точный health, /api/, /assets/ и /. Проверь отсутствие завершающего слеша у upstream.",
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
    """location /api/ {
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
assert len(seen)==2""",
)

# Service task replaces the provided service.py; it does not use Nginx.
task(
    "service",
    "Сервис заказов",
    "Допиши service.py. На GET /health верни 200 и текст ok. На GET /api/orders/НОМЕР верни 200 и JSON заказа из orders.json с полями id, amount и currency. Если часть после /api/orders/ не состоит из одних цифр, верни 400 и JSON {\"error\":\"bad id\"}. Если заказ отсутствует, верни 404 и JSON {\"error\":\"not found\"}. Параметры запроса после ? не учитывай. Запусти сервис на 127.0.0.1:9000; проверка сама запустит его в отдельной копии каталога.\nПример\nGET /api/orders/17 → 200 {\"id\":17,\"amount\":420,\"currency\":\"RUB\"}\nGET /api/orders/abc → 400 {\"error\":\"bad id\"}\nGET /api/orders/99 → 404 {\"error\":\"not found\"}",
    "Не зашивай заказы в код: читай orders.json. Проверяй номер до поиска.",
    "raw.isdigit(), затем поиск по ORDERS; ответ через json.dumps(...).encode().",
    service150_answer,
    "\n".join([
        "set -e",
        "test -s service.py",
        write("orders.json", '[{"id":17,"amount":420,"currency":"RUB"},{"id":23,"amount":990,"currency":"RUB"}]'),
        """python3 - <<'CHECK'
import subprocess, time, sys, json
import httpx
p=subprocess.Popen(['python3','service.py'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    c=httpx.Client(base_url='http://127.0.0.1:9000',trust_env=False,timeout=2)
    for _ in range(40):
        try:
            if c.get('/health').status_code==200: break
        except Exception: pass
        time.sleep(0.05)
    r=c.get('/health'); assert r.status_code==200 and r.text.strip()=='ok', (r.status_code,r.text)
    r=c.get('/api/orders/17?x=1'); assert r.status_code==200 and r.json()=={'id':17,'amount':420,'currency':'RUB'}, (r.status_code,r.text)
    r=c.get('/api/orders/23'); assert r.status_code==200 and r.json()['amount']==990
    for bad in ['abc','1.5','']:
        r=c.get('/api/orders/'+bad); assert r.status_code==400 and r.json()=={'error':'bad id'}, (bad,r.status_code,r.text)
    r=c.get('/api/orders/99'); assert r.status_code==404 and r.json()=={'error':'not found'}, (r.status_code,r.text)
    r=c.get('/other'); assert r.status_code==404
finally:
    p.terminate(); p.wait(timeout=5)
CHECK""",
    ]),
    "test -f origin.pid && kill \"$(cat origin.pid)\" || true\n" + service150_setup,
    file="service.py",
    starter=service150,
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
for path in ['/health?x=1','/api/items?page=2','/missing']:
    r=c.get(path)
HTTP_CHECK
kill -QUIT "$pid"
wait "$pid" || true
trap - EXIT
python3 - <<'LOG_CHECK'
import re
lines=open('access.log',encoding='utf-8').read().splitlines()
assert len(lines)==3, len(lines)
want=[(200,'/health?x=1'),(200,'/api/items?page=2'),(404,'/missing')]
for line,(status,path) in zip(lines,want):
    m=re.fullmatch(r'([0-9a-f]{32}) (\\d{3}) (\\S+)',line)
    assert m, line
    assert int(m.group(2))==status and m.group(3)==path, line
LOG_CHECK"""
task(
    "log",
    "Журнал запросов",
    "В nginx.conf замени access_log off на запись в файл access.log в формате с именем forge. Строка журнала должна содержать через пробел: $request_id, $status и $request_uri. Остальные директивы не меняй. Проверка запустит Nginx, выполнит запросы и остановит его; после этого access.log должен содержать три строки в порядке запросов: для /health?x=1 со статусом 200, для /api/items?page=2 со статусом 200 и для /missing со статусом 404. Первое поле каждой строки — 32 шестнадцатеричных символа.\nПример\nстрока журнала начинается с идентификатора запроса\na1b2… 200 /api/items?page=2",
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
    "В routes.conf настрой префикс /files/ для выдачи файлов из каталога assets с заменой /files/ на /assets/ в пути. Для /assets/build.txt через /files/ верни release-17, для отсутствующего файла — 404. Префикс /mobile/ передавай на 127.0.0.1:9000 с заменой /mobile/ на /v2/, сохраняя продолжение пути и параметры. Для остальных путей верни 404.\nПример\nGET /files/build.txt → release-17\nGET /mobile/orders/7?mode=short → приложение получает /v2/orders/7?mode=short\nGET /unknown → 404",
    "alias заменяет совпавший префикс на путь каталога; proxy_pass с URI работает по тому же принципу.",
    "Для файлов используй location /files/ { alias assets/; } (или root с вложенным каталогом), для API — proxy_pass с /v2/.",
    """location /files/ { alias assets/; }
location /mobile/ { proxy_pass http://127.0.0.1:9000/v2/; }
location / { return 404; }""",
    """assert read('/files/build.txt').text.strip()=='release-17'
assert c.get('/files/missing').status_code==404
for suffix in ['orders/7?mode=short','items?tag=a&tag=b','']:
    assert read('/mobile/'+suffix).json()['path']=='/v2/'+suffix
for path in ['/v2/orders','/mobile-extra/a','/']:
    assert c.get(path).status_code==404, path""",
)

lesson147["figure"] = {"kind": "reliability", "after": 3}
lesson148["figure"] = {"kind": "analytics", "after": 3}
lesson149["figure"] = {"kind": "release", "after": 3}
lesson150["figure"] = {"kind": "nginxProject", "after": 3}
