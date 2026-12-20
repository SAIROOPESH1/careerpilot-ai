@echo off
setlocal
cd /d "%~dp0"
if not exist .env set APP_ENV=demo
.venv\Scripts\python.exe -m alembic upgrade head || exit /b 1
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-access-log
