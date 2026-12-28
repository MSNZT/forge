#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if (( $# )); then
  echo 'Для учёбы запусти bash start.sh без параметров. Технические проверки перенесены в dev.sh.' >&2
  exit 2
fi
source ./bootstrap.sh
unset FORGE_READ FORGE_ENGINE FORGE_KIND FORGE_SMOKE
echo 'Открой http://127.0.0.1:7840 · Для остановки нажми Ctrl+C'
exec "$PY" server.py
