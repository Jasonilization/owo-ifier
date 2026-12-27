@echo off
rem owo-ifier launcher (Windows) - double-click me.
cd /d "%~dp0"

set "PY=py -3"
%PY% -c "import sys; raise SystemExit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul
if errorlevel 1 (
  set "PY=python"
  %PY% -c "import sys; raise SystemExit(0 if sys.version_info>=(3,10) else 1)" >nul 2>nul
)
if errorlevel 1 (
  echo Need Python 3.10+ from python.org   or:  winget install Python.Python.3.12
  pause
  exit /b 1
)

if not exist .venv (
  echo first run: creating venv...
  %PY% -m venv .venv
)
.venv\Scripts\pip install -q --disable-pip-version-check -r requirements.txt

.venv\Scripts\python owo_tray.py
echo.
echo ^(window can be closed^)
pause
