#!/bin/bash
# owo-ifier launcher (Linux/X11) — run me.
cd "$(dirname "$0")"

PY=$(command -v python3) || { echo "install python3 first"; exit 1; }

if [ ! -x .venv/bin/python ]; then
  echo "first run: creating venv..."
  "$PY" -m venv .venv || {
    echo "venv failed — on Debian/Ubuntu: sudo apt install python3-venv"
    exit 1
  }
fi
./.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt

if ! ./.venv/bin/python -c "import tkinter" 2>/dev/null; then
  echo "note: settings window needs tkinter (Debian/Ubuntu: sudo apt install python3-tk)"
  echo "      the tray menu still adjusts everything"
fi
exec ./.venv/bin/python owo_tray.py
