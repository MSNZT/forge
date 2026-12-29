#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./bootstrap.sh
export FORGE_ENGINE=0 FORGE_KIND=0 FORGE_SMOKE=0
mode=${1:-audit}
if (( $# ));then shift;fi
for arg in "$@"; do
 case "$arg" in
  --engine) export FORGE_ENGINE=1 ;;
  --kind) export FORGE_KIND=1 ;;
  *) echo "Неизвестный параметр проверки $arg"; exit 2 ;;
 esac
done
case "$mode" in
 check)
  echo "[1/3] Каталог и сервер"
  bash dev.sh audit
  echo "[2/3] Интерфейс в Chrome"
  "$PY" check_ui.py
  echo "[3/3] Задания в Docker. Первая сборка Go может занять несколько минут."
  FORGE_MODULES=01,02,03,04,05,06,07,08,09,10,11,17,19,20,23,24,25,26,27,28,29,30,32,33,34,35,36,37,38,39,42,43,44,45,46,47,48,49,50,51,73,76,77,78,79,80,81,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,98,99,100,101,102,103,104,105,106,107,108,109,110,111,112,113,114,115,116,117,118,121,122,123,124,125,126,127,128,129,130,131,132,133,134,135,136,137,138,139,140,141,142,143,144,145,146 exec bash dev.sh test ;;
 audit) "$PY" build_images.py --check; exec "$PY" -m unittest audit test_sessions test_launch ;;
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
