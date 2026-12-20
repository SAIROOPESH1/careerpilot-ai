@echo off
setlocal
cd /d "%~dp0"
if not exist .env copy .env.example .env >nul
if not exist .venv\Scripts\python.exe (
 uv venv --python 3.12 .venv || exit /b 1
)
uv pip install --python .venv\Scripts\python.exe --torch-backend cpu -r requirements.txt || exit /b 1
.venv\Scripts\python.exe -m alembic upgrade head || exit /b 1
.venv\Scripts\python.exe scripts\download_model.py || echo Model unavailable. Lexical fallback enabled.
echo Setup complete. Run start_all.bat
