#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./bootstrap.sh
export FORGE_ENGINE=0 FORGE_KIND=0 FORGE_SMOKE=0
mode=${1:-audit}
if (( $# ));then shift;fi
if [[ $mode == check ]]; then
  if [[ ${1:-} == -* ]]; then
    echo 'Использование: bash dev.sh check [ui [номера уроков] | changed | направление ... | номер урока | ID задания]' >&2
    exit 2
  fi
  unset FORGE_MODULES
  if [[ ${1:-} == ui ]]; then
    shift
    exec "$PY" check_ui.py "$@"
  fi
  exec "$PY" check_scope.py "$@"
fi
for arg in "$@"; do
 case "$arg" in
  --engine) export FORGE_ENGINE=1 ;;
  --kind) export FORGE_KIND=1 ;;
  *) echo "Неизвестный параметр проверки $arg"; exit 2 ;;
 esac
done
case "$mode" in
 audit) "$PY" build_images.py --check; exec "$PY" -m unittest audit test_sessions test_launch test_scope ;;
 smoke|test)
  if [[ $mode == smoke ]]; then export FORGE_SMOKE=1; fi
  if [[ $FORGE_KIND == 1 ]];then command -v kind >/dev/null || { echo 'Нужен kind'; exit 1; };fi
  if [[ $FORGE_ENGINE == 1 || $FORGE_KIND == 1 ]];then echo "Привилегированные тесты. Используй отдельную учебную VM.";fi
  docker info --format '{{.OSType}}' >/dev/null
  exec "$PY" verify.py ;;
 prefetch)
  docker info --format '{{.OSType}}' >/dev/null
  for image in linux backend go; do "$PY" build_images.py "$image"; done
  "$PY" live/__init__.py | while IFS= read -r image; do
    docker image inspect "$image" >/dev/null 2>&1 || docker pull "$image"
  done ;;
 *) echo 'Проверки: bash dev.sh check | audit | smoke | test | prefetch'; exit 2 ;;
esac
