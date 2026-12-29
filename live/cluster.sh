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
# Docker's containerd store may export a multi-platform index with missing
# blobs. kind imports all entries, so select the node's platform before export.
image=busybox:1.36
arch=$(docker exec "$node" uname -m)
case "$arch" in
  x86_64) arch=amd64 ;;
  aarch64) arch=arm64 ;;
  armv7l) arch=arm/v7 ;;
esac
platform="linux/$arch"
archive="$dir/busybox.tar"
echo "BusyBox для узла kind ($platform)"
if ! docker image inspect "$image" >/dev/null 2>&1; then
  docker pull --platform "$platform" "$image"
fi
load_busybox() {
  if docker image save --platform "$platform" -o "$archive" "$image"; then
    kind load image-archive "$archive" --name "$id"
  else
    # Older Docker clients and daemons lack save --platform (API 1.48).
    kind load docker-image "$image" --name "$id"
  fi
}
ref="docker.io/library/$image"
if ! load_busybox || ! docker exec "$node" crictl inspecti "$ref" >/dev/null; then
  echo "Не удалось импортировать $ref для $platform. Загружаю образ через CRI узла." >&2
  docker exec "$node" crictl pull "$ref"
  docker exec "$node" crictl inspecti "$ref" >/dev/null
fi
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
