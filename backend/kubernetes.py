from .spec import module, task

module(
    72,
    "Kubernetes",
    "Кластер kind • выпуск и отказ",
    "Настоящий одноразовый кластер, Deployment, Service и проверки готовности. Для запуска установи kind.",
    """Здесь kubectl отправляет команды настоящему Kubernetes. Для каждой задачи kind создаёт отдельный кластер с одним узлом в Docker. Работай в отдельной учебной виртуальной машине, поскольку узел запускается с повышенными правами. Твой контекст ограничен пространством имён lab. Образ busybox:1.36 уже загружен. Сначала посмотри kubectl get deploy,rs,pods,svc. В задании на создание список может быть пустым.

После команды scale API принял новую цель. Чтобы добраться до неё, контроллер Deployment меняет число реплик в ReplicaSet. Тот создаёт недостающие Pod. Планировщик выбирает узел, а kubelet на нём запускает контейнеры. Сравни желаемое число .spec.replicas с фактическим .status.readyReplicas. Если они долго различаются, посмотри kubectl get events --sort-by=.metadata.creationTimestamp. Успех команды и готовность всех реплик могут быть разделены минутой.

В задачах на публикацию работает httpd на 8080. Команда kubectl expose deployment создаёт Service с метками из Deployment. Ключ --port задаёт порт для клиента, --target-port указывает, куда направить запрос на Pod. По умолчанию тип ClusterIP даёт внутренний адрес. Проверь selector, метки Pod, затем готовые адреса в EndpointSlice. Даже готовый адрес не доказывает, что выбран правильный порт. Проверка упражнения читает настройки и адреса, реальный HTTP-запрос через Service здесь не выполняется.

В задаче с неверным selector сохрани существующий Service. При удалении и повторном создании имя может совпасть, но уникальный идентификатор metadata.uid изменится. В задаче с пробой меняй шаблон Pod в Deployment. Индекс 0 указывает на первый контейнер. Проверка tcpSocket подтверждает, что можно открыть соединение. Она ничего не знает о ценах или содержимом HTTP-ответа.

При застрявшем выпуске старый экземпляр ещё может быть доступен. Найди новую ревизию, сравни команды контейнеров и посмотри, какой Pod перезапускается. В задаче рабочий процесс занят sleep 3600. Откат восстанавливает прежний шаблон Pod. Для подтверждения дождись rollout status и прочти команду в восстановленном шаблоне. Содержимое базы данных этот откат не меняет.

Пространство lab и сам кластер удаляются при смене задания. Если после долгого перерыва kubectl сообщает об истечении срока токена, сохрани свои команды и сбрось задачу. Для следующего упражнения проверь исходные объекты заново.""",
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
