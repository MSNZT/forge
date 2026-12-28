#!/usr/bin/env bash
# Called only by runtime.py with a fresh random Docker name.
set -euo pipefail
op=${1:?}
id=${2:?}
[[ "$id" =~ ^forge-[0-9a-f]{16}$ ]] || exit 2
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
export KUBECONFIG="$dir/config" KIND_EXPERIMENTAL_PROVIDER=docker
node="$id-control-plane"
net="$id-api"
if [[ $op == stop ]]; then
  kind delete cluster --name "$id"
  if docker network inspect "$net" >/dev/null 2>&1;then docker network rm "$net";fi
  exit
fi
[[ "$op" == start ]] || exit 2
kind create cluster --name "$id" --kubeconfig "$KUBECONFIG" --wait 150s
docker image inspect busybox:1.36 >/dev/null 2>&1 || docker pull busybox:1.36
kind load docker-image busybox:1.36 --name "$id"
docker network connect --alias lab-api "$net" "$node"
admin() {
 docker exec -i "$node" kubectl --kubeconfig=/etc/kubernetes/admin.conf "$@"
}
admin create namespace lab
admin label namespace lab pod-security.kubernetes.io/enforce=baseline
admin -n lab create serviceaccount student
admin apply -f - <<'ROLE'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata: {name: exercises, namespace: lab}
rules:
- apiGroups: ["apps"]
  resources: [deployments, deployments/scale, replicasets]
  verbs: [get,list,watch,create,update,patch,delete]
- apiGroups: [""]
  resources: [pods,services,configmaps]
  verbs: [get,list,watch,create,update,patch,delete]
- apiGroups: ["","discovery.k8s.io"]
  resources: [pods/log,events,endpoints,endpointslices]
  verbs: [get,list,watch]
ROLE
admin -n lab create rolebinding study --role=exercises --serviceaccount=lab:student
admin -n lab create token student --duration=3h >"$dir/token"
ca=$(docker exec "$node" cat /etc/kubernetes/pki/ca.crt | base64 | tr -d '\n')
cat >"$dir/lab.yaml" <<END
apiVersion: v1
kind: Config
current-context: lab
clusters:
- name: training
  cluster:
    server: https://lab-api:6443
    tls-server-name: kubernetes
    certificate-authority-data: $ca
contexts:
- name: lab
  context: {cluster: training, namespace: lab, user: student}
users:
- name: student
  user:
    tokenFile: /tmp/forge-token
END
docker cp -L "$node:$(docker exec "$node" sh -c 'command -v kubectl')" "$dir/kubectl"
chmod 755 "$dir/kubectl"
docker cp "$dir/kubectl" "$id:/tmp/kubectl"
docker exec -i "$id" sh -c 'umask 077; cat > /tmp/forge-token' <"$dir/token"
docker exec -i "$id" sh -c 'umask 077; cat > /tmp/forge-lab.yaml' <"$dir/lab.yaml"
docker exec "$id" kubectl get deployments
