@echo off
cd /d "%~dp0local_mba_university"
if not exist ".venv\Scripts\uvicorn.exe" (
    echo First-time setup: creating Python virtual environment and installing dependencies...
    python -m venv .venv
    ".venv\Scripts\pip.exe" install -r requirements.txt
)
echo Starting Empire MBA University at http://127.0.0.1:8000 ...
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"
".venv\Scripts\uvicorn.exe" app:app --host 127.0.0.1 --port 8000 --reload
pause
