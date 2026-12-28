# Shared by the classroom and maintenance commands.
PY=${PYTHON:-python3}
"$PY" -c 'import sys; assert sys.version_info >= (3,11)' || { echo "Нужен Python 3.11+. Можно указать PYTHON=python3.12"; exit 1; }
ready() { "$1" -c 'import sys,aiohttp;assert sys.version_info >= (3,11) and aiohttp.__version__=="3.14.5"' 2>/dev/null; }
if ready .venv/bin/python; then
  PY=.venv/bin/python
elif ! ready "$PY"; then
  if [ ! -x .venv/bin/python ]; then "$PY" -m venv .venv; fi
  PY=.venv/bin/python
  "$PY" -m pip --disable-pip-version-check install -r requirements.txt || {
    echo 'Не удалось установить зависимости сайта. Для чтения без установки открой Course.html.' >&2
    exit 1
  }
  ready "$PY" || { echo 'Проверь версию Python в .venv. Требуется 3.11 или новее.' >&2; exit 1; }
fi
