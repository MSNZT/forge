from .kube_checks import endpoint_check, rollback_setup, rollback_check, rollout
from .spec import module, task

module(
    72,
    "Kubernetes",
    "Кластер kind • выпуск и отказ",
    "Настоящий одноразовый кластер, Deployment, Service и проверки готовности. Для запуска установи kind.",
    """В каждом задании kind создаёт отдельный одноузловой кластер в Docker. Узел выполняется с повышенными правами, поэтому используй отдельную учебную виртуальную машину. Внутри лаборатории kubectl настроен на пространство имён lab. Образ busybox:1.36 загружен заранее. Начни с kubectl get deploy,rs,pods,svc. В задании на создание пустой список допустим. Одноузловой стенд показывает работу контроллеров, но не перенос нагрузки при потере узла.

При изменении числа реплик команда scale записывает новую цель в API. Контроллер Deployment меняет параметры ReplicaSet, тот создаёт или удаляет Pod. Планировщик назначает узел, а kubelet обеспечивает запуск контейнеров. Сравни .spec.replicas и .status.readyReplicas. Если готовых копий меньше, посмотри состояние Pod и события через kubectl get events --sort-by=.metadata.creationTimestamp. Не повторяй scale, пока не выяснишь, на каком этапе остановился запуск.

В заданиях на публикацию httpd слушает порт 8080. Команда kubectl expose deployment создаёт Service. Параметр --port задаёт порт для клиента, --target-port — порт на стороне Pod. Тип ClusterIP даёт внутренний адрес. Проверь selector сервиса, метки через kubectl get pods --show-labels и адреса через kubectl get endpointslices. Если адрес есть, но соединение не проходит, проверь порт. Например, при targetPort 8081 адрес готового Pod может остаться в EndpointSlice. Контроллер видит метки и состояние Pod, но не открывает соединение с каждым портом. Если процесс слушает только 8080, клиент по-прежнему не получит ответ.

В заданиях на Service проверка запускает временный клиентский Pod и запрашивает по ClusterIP заведомо отсутствующий путь /forge-route-check-missing. Ожидаемый HTTP 404 означает, что запрос прошёл через Service и сервер ответил. Отказ в соединении возникает раньше, до обмена HTTP. В реальном приложении для проверки работоспособности выбери известный маршрут и проверь также ожидаемое содержимое. Запрос по IP отдельно от имени помогает исключить из диагностики DNS.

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
    "Создай Deployment api с одной репликой busybox:1.36. В command контейнера передай два элемента sleep и 3600. Дождись доступности реплики.\nПример\nВ kubectl get deployment api столбец READY показывает 1/1, AVAILABLE равен 1.",
    "Имя образа совпадает с загруженным в кластер.",
    "Аргументы процесса идут после --.",
    seed,
    wait
    + """ && kubectl get deploy api -o json | jq -e '.spec.replicas==1 and .status.availableReplicas==1 and .spec.template.spec.containers[0].image=="busybox:1.36" and .spec.template.spec.containers[0].command==["sleep","3600"]'""",
)
k(
    "scale",
    "Три экземпляра",
    "В существующем Deployment api измени только желаемое число реплик с одной до трёх. Дождись готовности всех трёх Pod.\nПример\nСразу после изменения возможно READY 1/3. Итоговое состояние — 3/3.",
    "Значение replicas отражает цель.",
    "Используй kubectl scale.",
    "kubectl scale deployment/api --replicas=3\n" + wait,
    """kubectl get deploy api -o json | jq -S '[.metadata.uid,.spec]' | diff -u scaled.json -
""" + rollout("api", 3),
    seed + """
kubectl get deploy api -o json | jq -S '.spec.replicas=3 | [.metadata.uid,.spec]' > scaled.json""",
)
web = (
    """kubectl create deployment api --image=busybox:1.36 -- httpd -f -p 8080
"""
    + wait
)


def remember_web(name):
    return f"\nkubectl get deploy {name} -o json | jq -S '[.metadata.uid,.spec]' > original-web.json"


def unchanged_web(name):
    return f"kubectl get deploy {name} -o json | jq -S '[.metadata.uid,.spec]' | diff -u original-web.json -\n"


web += remember_web("api")
testsvc = unchanged_web("api") + endpoint_check("api")
expose = "kubectl expose deployment api --port=80 --target-port=8080"
k(
    "service",
    "Внутренняя публикация",
    "Сохрани исходный Deployment api и создай для него Service api типа ClusterIP. Метка для отбора Pod — app=api. Настрой TCP-порт сервиса 80 и числовой targetPort 8080. Дождись появления готового адреса в EndpointSlice.\nПример\nКлиент внутри кластера обращается к api:80. Выбранный Pod получает соединение на порту 8080.",
    "Не нужен NodePort.",
    "kubectl expose deployment подхватывает метки.",
    expose,
    testsvc,
    web,
)
k(
    "selector",
    "Нет готовых адресов",
    "У Service api ошибочный selector. Сопоставь его с метками Pod и исправь только selector на месте, не меняя другие поля spec. Сохрани исходные Service и Deployment, тип ClusterIP и маршрут TCP 80 → 8080. Дождись появления готового адреса в EndpointSlice.\nПример\nДо исправления app=wrong не выбирает ни одного Pod. После исправления Service выбирает Pod с меткой app=api. UID обоих объектов не меняются.",
    "Сравни метки pod и selector.",
    "Используй kubectl patch service с --type=merge.",
    """kubectl patch svc api --type=merge -p '{"spec":{"selector":{"app":"api"}}}' """,
    """kubectl get svc api -o json | jq -S '[.metadata.uid,.spec]' | diff -u original-svc.json -
"""
    + testsvc,
    web
    + "\n"
    + expose
    + """\nkubectl get svc api -o json | jq -S '[.metadata.uid,.spec]' > original-svc.json
kubectl patch svc api --type=merge -p '{"spec":{"selector":{"app":"wrong"}}}'""",
)
k(
    "probe",
    "Проверка сокета",
    "Добавь в шаблон Pod существующего Deployment api проверку readinessProbe для первого контейнера. Проверяй TCP-соединение на числовом порту 8080 каждые 2 секунды. Сохрани одну реплику, исходный Deployment и остальные поля шаблона. Дождись завершения обновления.\nПример\nУ первого контейнера readinessProbe.tcpSocket.port равен 8080 и periodSeconds равен 2. После замены Pod реплика снова готова.",
    "Открытый сокет подтверждает возможность установить соединение, но не содержимое ответа.",
    "JSON Patch добавляет поле в контейнер с индексом 0.",
    """kubectl patch deploy api --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/readinessProbe","value":{"tcpSocket":{"port":8080},"periodSeconds":2}}]'
"""
    + wait,
    """kubectl get deploy api -o json | jq -e '.spec.template.spec.containers[0].readinessProbe|.tcpSocket.port==8080 and .periodSeconds==2'
kubectl get deploy api -o json | jq -S 'del(.spec.template.spec.containers[0].readinessProbe) | [.metadata.uid,.spec]' | diff -u original-web.json -
""" + rollout("api"),
    web,
)
k(
    "undo",
    "Неудачный релиз",
    "Новая ревизия Deployment api запускает команду, которая завершается с ошибкой. Восстанови шаблон предыдущей рабочей ревизии в том же Deployment. Дождись завершения обновления с одной готовой репликой.\nПример\nВ восстановленном шаблоне command состоит из sleep и 3600. В kubectl rollout status обновление завершается успешно.",
    "Рабочие реплики могут оставаться доступными при застрявшем обновлении.",
    "Посмотри rollout history, затем rollout undo.",
    "kubectl rollout undo deployment/api\n" + wait,
    rollback_check("api"),
    rollback_setup("api", 3600),
)

from .authoring import flag as _flag

def _kassessment(slug, title, goal, note, hint, answer, check, setup=":"):
    k(slug, title, goal, note, hint, answer, check, setup)
    _flag("72-" + slug, kind=True, backend=False, stack="Kubernetes · kind")

_kassessment(
    "entry",
    "Deployment кеша",
    "Создай Deployment cache с одной репликой busybox:1.36. В command передай sleep 3600. Дождись готовности реплики.\nПример\nkubectl get deployment cache показывает READY 1/1, command равен [sleep 3600].",
    "Аргументы контейнера идут после имени образа.",
    "kubectl create deployment cache --image=busybox:1.36 -- sleep 3600",
    "kubectl create deployment cache --image=busybox:1.36 -- sleep 3600\nkubectl rollout status deployment/cache --timeout=85s",
    """kubectl rollout status deployment/cache --timeout=85s
kubectl get deploy cache -o json | jq -e '.spec.replicas==1 and .status.readyReplicas==1 and .spec.template.spec.containers[0].image=="busybox:1.36" and .spec.template.spec.containers[0].command==["sleep","3600"]'""",
)

_web = "kubectl create deployment web --image=busybox:1.36 -- httpd -f -p 8080\nkubectl rollout status deployment/web --timeout=85s" + remember_web("web")
_kassessment(
    "exam",
    "Service для web",
    "Для работающего Deployment web создай Service web типа ClusterIP. Селектор app=web, порт TCP 80, числовой targetPort 8080. Сохрани исходный Deployment. Дождись готового адреса в EndpointSlice.\nПример\nService web выбирает Pod web и содержит готовый адрес.",
    "ClusterIP не требует NodePort.",
    "kubectl expose deployment web --port=80 --target-port=8080",
    "kubectl expose deployment web --port=80 --target-port=8080",
    unchanged_web("web") + endpoint_check("web"),
    _web,
)
