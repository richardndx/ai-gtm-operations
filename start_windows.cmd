@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv
  if errorlevel 1 goto fail
)
.venv\Scripts\python.exe -c "import fastapi, bs4, httpx, pydantic, uvicorn" >nul 2>&1
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto fail
)
start "" /b powershell -NoProfile -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:8765'"
.venv\Scripts\python.exe -m src.api
if errorlevel 1 goto fail
exit /b 0
:fail
echo Check that Python 3.12 and the Windows Python launcher are installed.
pause
