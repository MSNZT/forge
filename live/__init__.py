"""Names are fixed by the course, never by requests from the browser."""

from pathlib import Path
from dataclasses import dataclass


@dataclass(frozen=True)
class Service:
    title: str
    image: str
    probe: str
    memory: int
    env: tuple = ()
    config: str = ""
    command: tuple = ()


services = {
    "keycloak": Service(
        "Keycloak · OAuth 2.0",
        "quay.io/keycloak/keycloak:26.3.2",
        "http://127.0.0.1:8080/realms/forge/.well-known/openid-configuration",
        1536,
        ("JAVA_OPTS_APPEND=-XX:ActiveProcessorCount=2 -Xmx576m -Xms128m",),
        command=(
            "start-dev",
            "--http-host=127.0.0.1",
            "--http-port=8080",
            "--import-realm",
            "--hostname=http://127.0.0.1:8080",
        ),
    ),
    "kafka": Service(
        "Kafka · KRaft",
        "apache/kafka:3.9.1",
        "kafka",
        1280,
        (
            "KAFKA_HEAP_OPTS=-Xms160m -Xmx448m -XX:ActiveProcessorCount=2",
            "KAFKA_NODE_ID=1",
            "KAFKA_PROCESS_ROLES=broker,controller",
            "KAFKA_LISTENERS=PLAINTEXT://127.0.0.1:9092,CONTROLLER://127.0.0.1:9093",
            "KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://127.0.0.1:9092",
            "KAFKA_CONTROLLER_LISTENER_NAMES=CONTROLLER",
            "KAFKA_INTER_BROKER_LISTENER_NAME=PLAINTEXT",
            "KAFKA_LISTENER_SECURITY_PROTOCOL_MAP=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT",
            "KAFKA_CONTROLLER_QUORUM_VOTERS=1@127.0.0.1:9093",
            "KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1",
            "KAFKA_OFFSETS_TOPIC_NUM_PARTITIONS=1",
            "KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR=1",
            "KAFKA_TRANSACTION_STATE_LOG_MIN_ISR=1",
            "KAFKA_NUM_PARTITIONS=1",
            "KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS=0",
            "KAFKA_AUTO_CREATE_TOPICS_ENABLE=true",
            "CLUSTER_ID=MkU3OEVBNTcwNTJENDM2Qk",
        ),
    ),
    "rabbit": Service(
        "RabbitMQ · AMQP",
        "rabbitmq:4.1.4-management",
        "rabbit",
        768,
        (
            "RABBITMQ_NODENAME=rabbit@localhost",
            "RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS=+S 2:2",
        ),
    ),
    "prom": Service(
        "Prometheus",
        "prom/prometheus:v3.5.0",
        "http://127.0.0.1:9090/-/ready",
        448,
        config="prometheus.yml",
        command=(
            "--config.file=/tmp/prometheus.yml",
            "--storage.tsdb.path=/prometheus",
            "--storage.tsdb.retention.time=1h",
        ),
    ),
    "signals": Service(
        "Prometheus · правила", "prom/prometheus:v3.5.0", "http://127.0.0.1:9090/-/ready",
        448, config="workshop-prom.yml",command=(
            "--config.file=/tmp/workshop-prom.yml","--storage.tsdb.path=/prometheus",
            "--storage.tsdb.retention.time=1h",
        ),
    ),
    "alerts": Service(
        "Alertmanager", "prom/alertmanager:v0.28.1", "http://127.0.0.1:9193/-/ready",
        192, config="alertmanager.yml",command=(
            "--config.file=/tmp/alertmanager.yml","--storage.path=/alertmanager",
            "--cluster.listen-address=","--web.listen-address=127.0.0.1:9193",
        ),
    ),
    "loki": Service(
        "Loki", "grafana/loki:3.5.3", "http://127.0.0.1:3100/ready",
        600, config="loki.yml",command=("-config.file=/tmp/loki.yml",),
    ),
    "grafana": Service(
        "Grafana",
        "grafana/grafana:11.6.1",
        "http://127.0.0.1:3000/api/health",
        512,
        (
            "GF_ANALYTICS_REPORTING_ENABLED=false",
            "GF_ANALYTICS_CHECK_FOR_UPDATES=false",
            "GF_SECURITY_ADMIN_PASSWORD=localforge",
            "GF_AUTH_ANONYMOUS_ENABLED=true",
            "GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer",
            "GF_AUTH_DISABLE_LOGIN_FORM=true",
            "GF_LIVE_MAX_CONNECTIONS=0",
            "GF_PLUGINS_PREINSTALL_DISABLED=true",
        ),
    ),
    "jaeger": Service(
        "Jaeger · OTLP",
        "jaegertracing/all-in-one:1.68.0",
        "http://127.0.0.1:16686/api/services",
        448,
        ("COLLECTOR_OTLP_ENABLED=true", "MEMORY_MAX_TRACES=500"),
    ),
    "k6": Service("k6", "grafana/k6:1.2.3", "binary", 256),
}
project_services = ["kafka", "loki", "jaeger", "alerts", "signals", "grafana", "k6"]
profiles = {
    **{str(i):project_services for i in range(141,146)},
    "64": ["kafka"],
    "65": ["rabbit"],
    "66": ["kafka"],
    "67": ["prom", "grafana"],
    "68": ["k6"],
    "71": ["jaeger"],
    "74": ["kafka"],
    "75": ["keycloak"],
}
root = Path(__file__).parent


def attach(modules, tasks):
    for m in modules:
        if m["id"] == "73":
            m["go"] = True
            for t in m["items"] + m.get("assessments", []):
                for d in (t, tasks[t["id"]]):
                    d.update(sdk=True, stack="Go · тесты с подменами")
        if m["id"] in ("72", "154"):
            m["kind"] = True
            for t in m["items"] + m.get("assessments", []):
                for d in (t, tasks[t["id"]]):
                    d.update(kind=True, backend=False, stack="Kubernetes · kind")
        if m["id"] == "147":
            m["go"] = True
        names = profiles.get(m["id"], [])
        if not names:
            continue
        for t in m["items"] + m.get("assessments", []):
            # These assessments use no external service. Lesson 66 still starts its local PostgreSQL.
            if t.get("assessmentOnly") and m["id"] in {"64","65","66","71","75"}:
                continue
            use = names
            if m["id"] == "74" and t["id"].endswith(("-mail", "-poison", "-exam")):
                use = ["rabbit"]
            if m["id"] == "67" and not t["id"].endswith(("-source", "-board")):
                use = ["prom"]
            if m["id"] == "66" and t["id"].endswith(("-inbox", "-retry")):
                use = ["rabbit"]
            t["services"] = use
            t["stack"] = " + ".join(
                [services[n].title for n in use]
                + (["PostgreSQL"] if m["id"] == "66" else [])
            )
            if m.get("capstone"):
                t["stack"]="Go · Nginx · PostgreSQL · Redis · Kafka · Prometheus · Alertmanager · Grafana · Loki · Jaeger · k6"
            data = tasks[t["id"]]
            data.update(services=use, stack=t["stack"], sdk=True)
            if data.get("go"):
                data["check"] = data["check"].replace("-timeout=12s", "-timeout=45s")


if __name__ == "__main__":
    print("\n".join(x.image for x in services.values()))


def realm_archive():
    """Give Keycloak ownership of its ephemeral data directory, even on macOS."""
    import io, tarfile

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as archive:
        for path in ["data", "data/import", "data/import/forge-realm.json"]:
            info = tarfile.TarInfo(path)
            info.uid = 1000
            info.gid = 0
            if path.endswith(".json"):
                body = (root / "import" / "forge-realm.json").read_bytes()
                info.size = len(body)
                info.mode = 0o640
                archive.addfile(info, io.BytesIO(body))
            else:
                info.type = tarfile.DIRTYPE
                info.mode = 0o750
                archive.addfile(info)
    return buf.getvalue()
