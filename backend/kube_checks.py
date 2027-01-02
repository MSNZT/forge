"""Shared kind contracts. Only standard namespace permissions are required."""


def rollout(name, replicas=1):
    return """kubectl rollout status deployment/APP --timeout=85s
kubectl get deploy APP -o json | jq -e '
  .spec.replicas==COUNT and .status.observedGeneration>=.metadata.generation and
  .status.updatedReplicas==COUNT and .status.readyReplicas==COUNT and
  .status.availableReplicas==COUNT' >/dev/null || {
    echo 'Deployment APP ещё не достиг цели. Число обновлённых, готовых и доступных реплик должно равняться COUNT.'
    kubectl get deploy APP
    exit 1
}""".replace("APP", name).replace("COUNT", str(replicas))


def endpoint_check(service):
    # A ready IP alone may belong to another workload with the same label.
    return r"""svc=$(kubectl get svc APP -o json)
jq -e '.spec.type=="ClusterIP" and .spec.clusterIP!="None" and
  .spec.selector.app=="APP" and
  any(.spec.ports[]; .port==80 and .targetPort==8080 and .protocol=="TCP")' \
  <<<"$svc" >/dev/null || {
    echo 'Проверь ClusterIP, selector app=APP и маршрут TCP 80 → 8080.'
    exit 1
}
ip=$(jq -er '.spec.clusterIP' <<<"$svc")
if [[ "$ip" == *:* ]]; then ip="[$ip]"; fi
deploy=$(kubectl get deploy APP -o jsonpath='{.metadata.uid}')
for i in {1..20}; do
  sets=$(kubectl get rs -o json | jq -c --arg uid "$deploy" '
    [.items[] | select(any(.metadata.ownerReferences[]?;
      .controller and .kind=="Deployment" and .uid==$uid)) | .metadata.uid]')
  pods=$(kubectl get pods -l app=APP -o json | jq -c --argjson sets "$sets" '
    [.items[] | select(.metadata.deletionTimestamp==null and .status.phase=="Running") |
      select(any(.metadata.ownerReferences[]?; .controller and .kind=="ReplicaSet" and
        (.uid as $id | $sets | index($id)!=null))) |
      select(any(.status.conditions[]?; .type=="Ready" and .status=="True")) |
      {uid:.metadata.uid,ips:[.status.podIPs[]?.ip]}]')
  if kubectl get endpointslices -l kubernetes.io/service-name=APP -o json |
      jq -e --argjson pods "$pods" 'any(.items[];
        any(.ports[]?; .port==8080 and .protocol=="TCP") and
        any(.endpoints[]?; .conditions.ready==true and .targetRef.kind=="Pod" and
          (. as $ep | any($pods[]; .uid==$ep.targetRef.uid and
            (.ips as $ips | any($ep.addresses[]; . as $ip | $ips | index($ip)!=null))))))' >/dev/null
  then break; fi
  if [[ $i == 20 ]]; then
    echo 'Нет готового адреса Pod из Deployment APP на TCP 8080. Проверь selector, targetPort и готовность Pod.'
    kubectl get pods,svc,endpointslices
    exit 1
  fi
  sleep 1
done

# BusyBox httpd has no fixture for this path. Its 404 proves that the
# connection reached the HTTP server. No DNS, exec or external image pull.
client="forge-client-$RANDOM-$RANDOM"
kubectl run "$client" --image=busybox:1.36 --image-pull-policy=Never --restart=Never \
  --overrides='{"spec":{"automountServiceAccountToken":false,"activeDeadlineSeconds":30}}' \
  --command -- sh -c '
    for attempt in 1 2 3 4 5; do
      reply=$(wget -S -T 2 -O /dev/null "$1" 2>&1)
      echo "$reply"
      echo "$reply" | grep -Eq "HTTP/[0-9.]+ 404([[:space:]]|$)" && exit 0
      sleep 1
    done
    exit 1
  ' probe "http://$ip:80/forge-route-check-missing"
trap 'kubectl delete pod "$client" --ignore-not-found --wait=false --request-timeout=5s >/dev/null || true' EXIT
for i in {1..35}; do
  phase=$(kubectl get pod "$client" -o jsonpath='{.status.phase}')
  case "$phase" in
    Succeeded) echo 'Service APP передал запрос. HTTP-сервер вернул ожидаемый 404 для отсутствующего пути.'; exit 0 ;;
    Failed) break ;;
  esac
  sleep 1
done
echo 'Не получили ожидаемый HTTP 404 через Service APP. Проверь запуск клиента и порт httpd.'
kubectl get pod "$client" -o wide
kubectl logs "$client" || true
exit 1""".replace("APP", service)


def rollback_setup(name, seconds):
    return f"""kubectl create deployment {name} --image=busybox:1.36 -- sleep {seconds}
kubectl rollout status deployment/{name} --timeout=85s
kubectl get deploy {name} -o json | jq -S '[.metadata.uid,.spec.template,.spec.replicas]' > original.json
kubectl patch deploy {name} --type=json -p '[{{"op":"replace","path":"/spec/template/spec/containers/0/command","value":["sh","-c","exit 1"]}}]'
for i in {{1..30}}; do
  if kubectl get rs -l app={name} -o json | jq -e 'any(.items[]; .spec.template.spec.containers[0].command==["sh","-c","exit 1"])' >/dev/null
  then break; fi
  sleep 1
done
kubectl get rs -l app={name} -o json | jq -e '
  (.items | length)>=2 and any(.items[]; .spec.template.spec.containers[0].command==["sh","-c","exit 1"])'"""


def rollback_check(name):
    return f"""kubectl get deploy {name} -o json | jq -S '[.metadata.uid,.spec.template,.spec.replicas]' | diff -u original.json -
""" + rollout(name)
