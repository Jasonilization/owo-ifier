#!/bin/sh
# Runs inside a Linux container: full engine + platform test matrix.
# Usage: docker run --rm -v "$PWD":/src -w /src python:3.12-slim sh ci/container-test.sh
set -e
echo "=== python $(python3 --version) on $(uname -m) ==="
python3 -m py_compile owoifier.py owo_tray.py test_owo.py test_platforms.py make_demo_gif.py
echo "compile OK"
python3 test_owo.py 2>&1 | tail -1
python3 test_platforms.py 2>&1 | tail -1
python3 owoifier.py --demo "Hey, I think I really love you. Do you want a headpat?"
pip install -q pynput 2>/dev/null && python3 -c "import pynput; print('pynput imports on linux:', pynput.__version__)" || echo "pynput import needs an X display — expected headless"
echo "=== done ==="
