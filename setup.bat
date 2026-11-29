@echo off
setlocal
cd /d "%~dp0"
python -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Setup complete. Run start.bat. Local inference requires Ollama and qwen3:8b.
exit /b 0
:failed
echo Setup failed. Install Python 3.10 or newer with Python on PATH.
pause
exit /b 1
