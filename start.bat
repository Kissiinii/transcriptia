@echo off
cd /d "%~dp0"
start "" /B uvicorn api:app --port 8000
timeout /t 2 /nobreak >nul
start "" "http://localhost:3000"
python -m http.server 3000
