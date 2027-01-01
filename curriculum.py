from school import tracks
from track.guide import notes, answers
from backend.spec import SCHEMA
from track import TRAFFIC

urls = [
    "https://go.dev/blog/pipelines",
    "https://go.dev/doc/articles/race_detector",
    "https://www.postgresql.org/docs/15/using-explain.html",
    "https://www.rabbitmq.com/docs/confirms",
    "https://kafka.apache.org/documentation/",
    "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/",
    "https://prometheus.io/docs/practices/histograms/",
    "https://opentelemetry.io/docs/languages/go/instrumentation/",
    "https://www.rfc-editor.org/rfc/rfc9700.html",
    "https://www.rfc-editor.org/rfc/rfc8725.html",
    "https://grafana.com/docs/grafana/latest/dashboards/",
    "https://sre.google/sre-book/monitoring-distributed-systems/",
    "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/",
    "https://grpc.io/docs/guides/deadlines/",
    "https://grafana.com/docs/k6/latest/using-k6/thresholds/",
    "https://www.tbank.ru/career/it/interview/go/",
    "https://yandex.ru/jobs/interview/backend",
    "https://career.habr.com/vacancies/1000167228",
    "https://www.amazon.jobs/content/en-gb/how-we-hire/interview-prep/software-development-topics",
    "https://www.postgresql.org/docs/15/explicit-locking.html",
    "https://www.postgresql.org/docs/15/indexes-multicolumn.html",
    "https://kafka.apache.org/41/design/design/",
    "https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/view-dashboard-json-model/",
    "https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/",
    "https://go.dev/doc/database/execute-transactions",
    "https://go.dev/doc/security/best-practices",
    "https://www.rabbitmq.com/tutorials/tutorial-two-go",
    "https://www.postgresql.org/docs/15/transaction-iso.html",
    "https://sre.google/sre-book/being-on-call/",
    "https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html",
    "https://go.dev/ref/spec",
    "https://www.postgresql.org/docs/15/using-explain.html",
]
requirements = [
    "",
    "1",
    "2",
    "2",
    "4",
    "2",
    "1",
    "4",
    "2",
    "1",
    "103",
    "1",
    "12",
    "12 10",
    "13 14 82",
    "7 10",
    "7 4",
    "13 14",
    "",  # retired 19
    "",  # retired 20
    "11",
    "21",
    "",  # retired 23
    "",  # retired 24
    "",  # retired 25
    "",  # retired 26
    "",  # retired 27
    "",  # retired 28
    "",  # retired 29
    "",  # retired 30
    "08 09",
    "10",
    "",  # retired 33
    "",
    "34",
    "35",
    "36",
    "35 10",
    "35 21",
    "35 98",
    "36 38",
    "34",
    "42",
    "42 43",
    "42 45",
    "43 45",
    "42",
    "45",
    "48",
    "49 47",
    "42 47",
    "22 39",
    "38 39",
    "36 39",
    "36",
    "38",
    "38",
    "37 38 57",
    "13 38",
    "39 38 37 52",
    "7 10 4",
    "8 3",
    "18",
    "54",
    "55",
    "39 64 65",
    "57",
    "58",
    "37",
    "41",
    "57",
    "59",
    "35 38",
    "64 65",
    "38 56",
    "",
    "76",
    "77",
    "78",
    "9",
    "10",
    "12",
    "79",
    "34 83",
    "38 36",
    "37 38",
    "85 86",
    "01 79",
    "11",
    "89",
    "11",
    "91 21",
    "10 35",
    "21 22",
    "83 35 36 38",
    "95 53",
    "94 96 39 66",
    "01",
    "06 103",
    "05 98 99 101",
    "10 98 102",
    "",
    "102",
    "", "89",
    "103", "105", "107", "108", "109", "90 109",
    "09", "80", "09",
    "07", "08", "10 81 116", "32 117", "14", "14 06",
    "79", "35", "79 121", "34 123", "36", "36 125", "124", "127 37", "83 35",
    "47 50", "42", "49", "47 50 51",
    "22", "134", "94", "94 136", "21 94", "138", "99 139",
    "32 64 98 97", "141 57 67", "142", "143 71", "144 68",
    "80",
    "85 86 87 73 38 36 37",
    "91 92 103",
    "31 62 80 116 8",
    "10 32 81 118 117",
    "10 32 81 117 118",
    "21 22 39 94 134 135 136 137 138",
    "09 31 62 80 112 113 114 146",
    "59 72 15 18",
    "42 47 51 133 88",
    "121 122 123 124 127 128 129 88",
]
routes = [(name, ids, goal) for _, name, _, goal, ids in tracks]

def apply(modules, tasks):
    by = {int(m["id"]): m for m in modules}
    assert sorted(i for _, ids, _ in routes for i in ids) == sorted(by)
    extra = {
        146: ["https://git-scm.com/docs/git-fetch", "https://git-scm.com/docs/git-push", "https://git-scm.com/docs/git-rebase"],
        141: ["https://kafka.apache.org/39/documentation/","https://redis.io/docs/latest/commands/set/"],
        142: ["https://prometheus.io/docs/concepts/metric_types/","https://prometheus.io/docs/prometheus/latest/querying/functions/"],
        143: ["https://prometheus.io/docs/practices/histograms/","https://grafana.com/docs/grafana/latest/dashboards/"],
        144: ["https://grafana.com/docs/loki/latest/query/","https://opentelemetry.io/docs/concepts/signals/traces/"],
        145: ["https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/","https://prometheus.io/docs/alerting/latest/configuration/","https://grafana.com/docs/k6/latest/using-k6/thresholds/"],
        134: ["https://www.postgresql.org/docs/15/indexes-multicolumn.html", "https://www.postgresql.org/docs/15/indexes-index-only-scans.html", "https://www.postgresql.org/docs/15/indexes-partial.html"],
        135: ["https://www.postgresql.org/docs/15/using-explain.html", "https://www.postgresql.org/docs/15/sql-analyze.html"],
        136: ["https://www.postgresql.org/docs/15/transaction-iso.html", "https://www.postgresql.org/docs/15/routine-vacuuming.html", "https://www.postgresql.org/docs/15/ddl-system-columns.html"],
        137: ["https://www.postgresql.org/docs/15/explicit-locking.html", "https://www.postgresql.org/docs/15/functions-info.html"],
        138: ["https://www.postgresql.org/docs/15/sql-savepoint.html", "https://www.postgresql.org/docs/15/sql-rollback-to.html", "https://www.postgresql.org/docs/15/sql-release-savepoint.html"],
        139: ["https://www.postgresql.org/docs/15/wal-intro.html", "https://www.postgresql.org/docs/15/functions-admin.html"],
        140: ["https://www.postgresql.org/docs/15/continuous-archiving.html", "https://www.postgresql.org/docs/15/app-pgbasebackup.html", "https://www.postgresql.org/docs/15/app-pgverifybackup.html", "https://www.postgresql.org/docs/15/runtime-config-wal.html"],
        130: ["https://pkg.go.dev/sort#Slice","https://pkg.go.dev/slices#Sort"],
        131: ["https://cp-algorithms.com/data_structures/fenwick.html"],
        132: ["https://cp-algorithms.com/graph/breadth-first-search.html"],
        133: ["https://pkg.go.dev/sort#Search","https://cp-algorithms.com/dynamic_programming/intro-to-dp.html"],
        121: ["https://go.dev/ref/spec#Size_and_alignment_guarantees","https://pkg.go.dev/encoding/binary"],
        122: ["https://pkg.go.dev/io#Reader","https://man7.org/linux/man-pages/man2/read.2.html"],
        123: ["https://go.dev/doc/faq#stack_or_heap","https://go.dev/doc/gc-guide"],
        124: ["https://go.dev/blog/slices-intro","https://go.dev/blog/swisstable"],
        125: ["https://go.dev/src/runtime/proc.go","https://pkg.go.dev/runtime#GOMAXPROCS"],
        126: ["https://go.dev/ref/mem","https://go.dev/doc/articles/race_detector"],
        127: ["https://go.dev/doc/gc-guide"],
        128: ["https://go.dev/doc/diagnostics","https://pkg.go.dev/testing#hdr-Benchmarks"],
        129: ["https://go.dev/doc/faq#nil_error","https://pkg.go.dev/errors#As"],
        115: ["https://man7.org/linux/man-pages/man2/open.2.html","https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html"],
        116: ["https://www.gnu.org/software/bash/manual/html_node/Pipelines.html"],
        117: ["https://curl.se/docs/manpage.html","https://curl.se/libcurl/c/libcurl-errors.html"],
        118: ["https://nginx.org/en/docs/http/ngx_http_proxy_module.html","https://nginx.org/en/docs/http/ngx_http_upstream_module.html"],
        119: ["https://docs.docker.com/engine/network/drivers/bridge/"],
        120: ["https://docs.docker.com/engine/storage/volumes/"],
        112: ["https://git-scm.com/docs/git-reflog", "https://git-scm.com/docs/git-restore"],
        113: ["https://git-scm.com/docs/git-cherry-pick", "https://git-scm.com/docs/git-rebase"],
        114: ["https://git-scm.com/docs/git-bisect"],
        106: ["https://www.postgresql.org/docs/15/sql-createview.html"],
        107: ["https://www.postgresql.org/docs/15/functions-array.html"],
        108: ["https://www.postgresql.org/docs/15/ddl-constraints.html"],
        109: ["https://www.postgresql.org/docs/15/queries-union.html"],
        110: ["https://www.cs.rpi.edu/~sibel/csci4380/fall2026/lecture_notes/lecture7.html"],
        111: ["https://www.postgresql.org/docs/15/functions-comparison.html"],
        105: ["https://www.postgresql.org/docs/15/indexes-partial.html"],
        104: ["https://sre.google/workbook/canarying-releases/"],
        98: ["https://redis.io/docs/latest/commands/ttl/", "https://redis.io/docs/latest/commands/set/"],
        99: ["https://www.postgresql.org/docs/15/app-pgdump.html", "https://www.postgresql.org/docs/15/app-pgrestore.html"],
        100: ["https://redis.io/docs/latest/commands/type/", "https://www.postgresql.org/docs/15/sql-copy.html"],
        101: ["https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.2", "https://www.rfc-editor.org/rfc/rfc9111.html"],
        102: ["https://www.postgresql.org/docs/15/tutorial-select.html"],
        103: ["https://www.postgresql.org/docs/15/tutorial-join.html", "https://www.postgresql.org/docs/15/tutorial-agg.html"],
        93: ["https://pkg.go.dev/io#ReadFull","https://pkg.go.dev/net#Conn"],
        94: ["https://www.postgresql.org/docs/15/transaction-iso.html","https://www.postgresql.org/docs/15/explicit-locking.html"],
        95: ["https://go.dev/doc/effective_go#interfaces_and_types"],
        96: ["https://microservices.io/patterns/data/saga.html"],
        97: ["https://go.dev/doc/database/execute-transactions","https://microservices.io/patterns/data/transactional-outbox.html"],
        83: ["https://go.dev/tour/methods/1"],
        84: ["https://go.dev/doc/tutorial/generics"],
        85: ["https://pkg.go.dev/context", "https://pkg.go.dev/net/http#Client.Do"],
        86: ["https://go.dev/doc/effective_go#channels"],
        87: ["https://pkg.go.dev/net/http#Server.Shutdown"],
        89: ["https://www.postgresql.org/docs/15/ddl-constraints.html"],
        90: ["https://www.postgresql.org/docs/15/sql-insert.html"],
        91: ["https://www.postgresql.org/docs/15/functions-aggregate.html"],
        92: ["https://www.postgresql.org/docs/15/queries-with.html"],
        88: ["https://go.dev/doc/modules/layout", "https://pkg.go.dev/testing"],
        56: ["https://www.rfc-editor.org/rfc/rfc7636.html"],
        64: [
            "https://kafka.apache.org/39/quickstart/",
            "https://pkg.go.dev/github.com/twmb/franz-go/pkg/kgo",
        ],
        65: [
            "https://pkg.go.dev/github.com/rabbitmq/amqp091-go",
            "https://www.rabbitmq.com/docs/dlx",
        ],
        67: [
            "https://prometheus.io/docs/prometheus/latest/querying/api/",
            "https://grafana.com/docs/grafana/latest/developers/http_api/dashboard/",
        ],
        68: ["https://grafana.com/docs/k6/latest/using-k6/checks/"],
        69: [
            "https://go.dev/doc/gc-guide",
            "https://go.dev/doc/diagnostics",
            "https://pkg.go.dev/runtime/metrics",
        ],
        70: ["https://grpc.io/docs/guides/health-checking/"],
        71: ["https://www.jaegertracing.io/docs/1.68/apis/"],
        72: ["https://kind.sigs.k8s.io/docs/user/quick-start/"],
        73: ["https://pkg.go.dev/testing"],
        75: [
            "https://www.keycloak.org/securing-apps/oidc-layers",
            "https://www.rfc-editor.org/rfc/rfc7662.html",
            "https://www.keycloak.org/server/containers",
            "https://pkg.go.dev/golang.org/x/oauth2/clientcredentials",
        ],
        147: [
            "https://pkg.go.dev/context",
            "https://pkg.go.dev/net/http/httptest",
            "https://go.dev/doc/effective_go#concurrency",
        ],
        148: [
            "https://www.postgresql.org/docs/15/functions-datetime.html",
            "https://www.postgresql.org/docs/15/functions-window.html",
            "https://www.postgresql.org/docs/15/queries-with.html",
        ],
        149: [
            "https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html",
            "https://www.gnu.org/software/coreutils/manual/html_node/mv-invocation.html",
            "https://git-scm.com/docs/git-reflog",
        ],
        150: [
            "https://nginx.org/en/docs/http/ngx_http_proxy_module.html",
            "https://nginx.org/en/docs/http/ngx_http_log_module.html",
            "https://docs.python.org/3/library/http.server.html",
        ],
        151: [
            "https://nginx.org/en/docs/http/ngx_http_proxy_module.html",
            "https://nginx.org/en/docs/http/ngx_http_log_module.html",
        ],
        152: [
            "https://www.postgresql.org/docs/15/monitoring-stats.html",
            "https://www.postgresql.org/docs/15/functions-info.html",
            "https://www.postgresql.org/docs/15/sql-createindex.html",
        ],
        153: [
            "https://git-scm.com/docs/git-reflog",
            "https://www.gnu.org/software/coreutils/manual/html_node/sha2-utilities.html",
            "https://www.gnu.org/software/coreutils/manual/html_node/ln-invocation.html",
        ],
        154: [
            "https://kubernetes.io/docs/concepts/services-networking/service/",
            "https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/",
            "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/",
        ],
        155: [
            "https://pkg.go.dev/sort",
            "https://pkg.go.dev/encoding/json",
            "https://go.dev/doc/modules/layout",
        ],
        156: [
            "https://pkg.go.dev/bytes",
            "https://pkg.go.dev/encoding/binary",
            "https://go.dev/blog/slices-intro",
        ],
    }
    for title, ids, goal in routes:
        for i in ids:
            m = by[i]
            if i in notes:
                name, why, q = notes[i]
                m["application"] = (name, why)
                m["reasonCheck"] = dict(question=q, answer=answers[i])
            m.update(route=title, routeGoal=goal)
            m.setdefault("requires", [k.zfill(2) for k in requirements[i - 1].split()])
            m["links"] = [
                urls[n]
                for n in m.get(
                    "refs",
                    {
                        61: [28, 11],
                        67: [6, 10, 22],
                        68: [14],
                        72: [5, 23],
                        73: [30, 1],
                        74: [28, 3, 21],
                        22: [2, 20],
                    }.get(i, []),
                )
            ]
            # Interview and vacancy pages are curriculum sources, not lesson documentation.
            m["links"] = [url for url in m["links"] if url not in urls[15:19]]
            if i == 76:
                m["links"].append("https://go.dev/tour/basics/4")
            m["links"] += extra.get(i, [])
            if i == 11:
                m["schema"] = (
                    tasks[m["items"][0]["id"]]["setup"]
                    .split('"')[1]
                    .replace("; ", ";\n")
                )
            if m.get("env") in ("pg", "both"):
                if "extra_schema" in m:
                    m["schema"] = m["extra_schema"]
                    continue
                m["schema"] = SCHEMA + (
                    {
                        52: "\n" + TRAFFIC,
                    }.get(i, "")
                )
    modules[:] = [by[i] for _, ids, _ in routes for i in ids]
