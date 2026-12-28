from .spec import module, task

module(
    72,
    "Kubernetes",
    "Кластер kind • выпуск и отказ",
    "Настоящий одноразовый кластер, Deployment, Service и проверки готовности. Для запуска установи kind.",
    """Здесь kubectl обращается к API настоящего локального Kubernetes. Каждый запуск задачи создаёт собственный кластер kind из одного узла в Docker. Это заметно тяжелее обычной задачи. Контекст ученика ограничен пространством имён lab. Доступны команды kubectl get deploy,rs,pods,svc и kubectl get events --sort-by=.metadata.creationTimestamp. Заготовлен образ busybox:1.36.

Запиши, чем отличаются желаемое состояние spec и наблюдаемое status. При масштабировании Deployment обновляет ReplicaSet, контроллер создаёт pod, затем kubelet запускает контейнер. Ответ на kubectl scale подтверждает принятие конфигурации. Убедись, что доступно нужное число реплик. После изменения используй kubectl rollout status deployment/api --timeout=90s.

У Service важны selector и targetPort. Выведи kubectl get pods --show-labels. Сравни метки с kubectl get svc api -o yaml и проверь kubectl get endpointslices. Отсутствие подходящих адресов и соединение с неверным портом — разные ситуации. В курсе Service остаётся внутренним. Проверка маршрута здесь смотрит настройки и готовые адреса.

Проба готовности выполняется внутри жизненного цикла pod. Команда sleep работает, но не делает pod готовым, если для пробы нужен отсутствующий файл. Для обновления меняй шаблон Deployment, иначе контроллер при пересоздании вернёт старую конфигурацию. При неудачном выпуске проверь историю, восстанови предыдущую ревизию и дождись готовности.

Практикуйся только на отдельной учебной VM. kind запускает привилегированный узел Docker. При переходе между задачами кластер удаляется. Токен действует ограниченное время. При истечении сбрось задачу. Долговременных данных в кластере быть не должно.""",
    (
        "kubectl get deploy api -o yaml\nkubectl describe deployment api\nkubectl rollout history deployment/api",
        "Сверь generation и observedGeneration. Успей посмотреть историю до удаления лаборатории.",
    ),
    "Почему правка отдельного pod не устраняет причину?",
    "При следующем создании контроллер снова возьмёт прежний шаблон. Меняй объект, владеющий желаемым состоянием.",
    "kube",
)
base = "kubectl create deployment api --image=busybox:1.36 -- sleep 3600"
wait = "kubectl rollout status deployment/api --timeout=85s"
seed = base + "\n" + wait


def k(slug, title, goal, note, hint, answer, check, setup=":"):
    task(slug, title, goal, note, hint, answer, "set -eo pipefail\n" + check, setup)


k(
    "deploy",
    "Создать Deployment",
    "Запусти Deployment api с одной репликой busybox:1.36, команда sleep 3600. Дождись доступности.",
    "Имя образа совпадает с загруженным в кластер.",
    "Аргументы процесса идут после --.",
    seed,
    wait
    + """ && kubectl get deploy api -o json | jq -e '.status.availableReplicas==1 and .spec.template.spec.containers[0].image=="busybox:1.36" and .spec.template.spec.containers[0].command==["sleep","3600"]'""",
)
k(
    "scale",
    "Три экземпляра",
    "Увеличь Deployment api до трёх реплик и дождись готовности.",
    "Значение replicas отражает цель.",
    "Используй kubectl scale.",
    "kubectl scale deployment/api --replicas=3\n" + wait,
    """kubectl get deploy api -o json | jq -e '.spec.replicas==3' && """
    + wait
    + """ && kubectl get deploy api -o json | jq -e '.status.readyReplicas==3'""",
    seed,
)
web = (
    """kubectl create deployment api --image=busybox:1.36 -- httpd -f -p 8080
"""
    + wait
)
testsvc = """kubectl get svc api -o json|jq -e '.spec.type=="ClusterIP" and .spec.selector.app=="api" and .spec.ports[0].port==80 and .spec.ports[0].targetPort==8080'
for i in {1..20};do
 if kubectl get endpointslices -l kubernetes.io/service-name=api -o json | jq -e 'any(.items[].endpoints[]?; .conditions.ready==true)';then exit 0;fi
 sleep 1
done
exit 1"""
expose = "kubectl expose deployment api --port=80 --target-port=8080"
k(
    "service",
    "Внутренняя публикация",
    "Создай ClusterIP Service api. Порт 80 должен вести к приложению на 8080 в Deployment api.",
    "Не нужен NodePort.",
    "kubectl expose deployment подхватывает метки.",
    expose,
    testsvc,
    web,
)
k(
    "selector",
    "Нет готовых адресов",
    "У Service api нет адресов. Исправь selector, сохрани существующий Service и Deployment. Приложение слушает 8080.",
    "Сравни метки pod и selector.",
    "Используй kubectl patch service с --type=merge.",
    """kubectl patch svc api --type=merge -p '{"spec":{"selector":{"app":"api"}}}' """,
    """test "$(kubectl get svc api -o jsonpath='{.metadata.uid}')" = "$(cat uid)"\n"""
    + testsvc,
    web
    + "\n"
    + expose
    + """\nkubectl get svc api -o jsonpath='{.metadata.uid}' >uid
kubectl patch svc api --type=merge -p '{"spec":{"selector":{"app":"wrong"}}}'""",
)
k(
    "probe",
    "Проверка сокета",
    "Добавь первому контейнеру Deployment api readinessProbe с tcpSocket.port 8080, periodSeconds 2. Дождись готовности.",
    "Открытый сокет подтверждает возможность установить соединение, но не содержимое ответа.",
    "JSON Patch добавляет поле в контейнер с индексом 0.",
    """kubectl patch deploy api --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/readinessProbe","value":{"tcpSocket":{"port":8080},"periodSeconds":2}}]'
"""
    + wait,
    """kubectl get deploy api -o json|jq -e '.spec.template.spec.containers[0].readinessProbe|.tcpSocket.port==8080 and .periodSeconds==2' && """
    + wait,
    web,
)
k(
    "undo",
    "Неудачный релиз",
    "Новая версия api завершается с ошибкой. Верни рабочую ревизию, в которой команда sleep 3600. Дождись завершения обновления.",
    "Рабочие реплики могут оставаться доступными при застрявшем обновлении.",
    "Посмотри rollout history, затем rollout undo.",
    "kubectl rollout undo deployment/api\n" + wait,
    """kubectl get deploy api -o json | jq -e '.spec.template.spec.containers[0].command==["sleep","3600"]' && """
    + wait,
    seed
    + """
kubectl patch deploy api --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/command","value":["sh","-c","exit 1"]}]'
for i in {1..30}; do test "$(kubectl get rs -l app=api -o name|wc -l)" -ge 2 && break;sleep 1;done""",
)
