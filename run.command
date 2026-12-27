#!/bin/bash
# owo-ifier launcher (macOS) — double-click me.
# First run: builds a private venv + installs the dependencies. Then just works.
cd "$(dirname "$0")"

PY=""
for c in /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  v=$("$c" -c 'import sys;print(1 if sys.version_info>=(3,10) else 0)' 2>/dev/null)
  [ "$v" = "1" ] && PY="$c" && break
done
if [ -z "$PY" ]; then
  echo "Need Python 3.10 or newer:   brew install python"
  echo "(then run this again)"
  read -n 1 -s -r
  exit 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "first run: creating venv..."
  "$PY" -m venv .venv || { echo "venv failed"; read -n 1 -s -r; exit 1; }
fi
./.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt

./.venv/bin/python owo_tray.py
echo
echo "(window can be closed)"
read -n 1 -s -r
