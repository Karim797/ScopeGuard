@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.11 -m venv .venv || py -3.12 -m venv .venv || python -m venv .venv || goto fail
)
set "REQ=requirements.txt"
.venv\Scripts\python.exe -c "import sys;sys.exit(sys.version_info[:2] != (3,11))" && set "REQ=requirements-win311.txt"
if not exist ".venv\ready.txt" (
    .venv\Scripts\python.exe -m pip install --upgrade pip || goto fail
    .venv\Scripts\python.exe -m pip install -r %REQ% || goto fail
    echo installed > .venv\ready.txt
)
if not exist .env copy .env.example .env
echo Open http://127.0.0.1:5000 when the server starts.
.venv\Scripts\python.exe app.py
pause
exit /b
:fail
echo Setup failed. Use Python 3.11 or 3.12 64-bit and check your connection. See README.md.
pause
exit /b 1
