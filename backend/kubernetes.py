from .spec import module, task

module(
    72,
    "Kubernetes",
    "Кластер kind • выпуск и отказ",
    "Настоящий одноразовый кластер, Deployment, Service и проверки готовности. Для запуска установи kind.",
    """В каждом задании kind создаёт отдельный одноузловой кластер в Docker. Узел выполняется с повышенными правами, поэтому используй отдельную учебную виртуальную машину. Внутри лаборатории kubectl настроен на пространство имён lab. Образ busybox:1.36 загружен заранее. Начни с kubectl get deploy,rs,pods,svc. В задании на создание пустой список допустим. Одноузловой стенд показывает работу контроллеров, но не перенос нагрузки при потере узла.

При изменении числа реплик команда scale записывает новую цель в API. Контроллер Deployment меняет параметры ReplicaSet, тот создаёт или удаляет Pod. Планировщик назначает узел, а kubelet обеспечивает запуск контейнеров. Сравни .spec.replicas и .status.readyReplicas. Если готовых копий меньше, посмотри состояние Pod и события через kubectl get events --sort-by=.metadata.creationTimestamp. Не повторяй scale, пока не выяснишь, на каком этапе остановился запуск.

В заданиях на публикацию httpd слушает порт 8080. Команда kubectl expose deployment создаёт Service. Параметр --port задаёт порт для клиента, --target-port — порт на стороне Pod. Тип ClusterIP даёт внутренний адрес. Проверь selector сервиса, метки через kubectl get pods --show-labels и адреса через kubectl get endpointslices. Если адрес есть, но соединение не проходит, проверь порт. Стенд проверяет объекты и адреса, без реального HTTP-запроса через Service.

При неверном selector измени существующий Service. Удаление и повторное создание дадут другой metadata.uid даже при том же имени. Проверка готовности, напротив, относится к описанию контейнера в .spec.template.spec.containers у Deployment. В задании это первый элемент с индексом 0. Проба tcpSocket проверяет открытие соединения. Она не читает HTTP-ответ и не подтверждает корректность данных приложения.

Если новая версия постоянно завершается, часть старых экземпляров ещё может обслуживать запросы. Проверь историю через kubectl rollout history deployment/api и сравни команды контейнеров в старом и новом шаблонах. В задаче исправная команда выполняет sleep 3600. Откат через rollout undo восстанавливает прежний шаблон Pod. Дождись rollout status и проверь и число готовых реплик, и фактическую команду. Откат Deployment не отменяет изменения базы данных.

После смены задания одноразовый кластер удаляется. Сохрани команды и наблюдения, если они понадобятся повторно. При истечении срока токена после длительного перерыва сбрось окружение и проверь исходные объекты нового задания. Имя ресурса может совпадать с именем в предыдущем упражнении, но его состояние будет другим.""",
    (
        "kubectl get deploy api -o yaml\nkubectl describe deployment api\nkubectl rollout history deployment/api",
        "Выполни команды, когда Deployment api уже создан. metadata.generation меняется при правке желаемого состояния. status.observedGeneration показывает, какую версию увидел контроллер. Даже совпадение номеров ещё не означает, что все Pod готовы.",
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
