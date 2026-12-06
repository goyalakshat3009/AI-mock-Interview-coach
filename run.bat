@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv || goto :error
.venv\Scripts\python.exe -m pip install -q -r requirements.txt || goto :error
if not exist .env (
  copy .env.example .env >nul
  echo Paste your Groq key, save, and close Notepad.
  notepad .env
)
.venv\Scripts\python.exe -m streamlit run app.py
if errorlevel 1 goto :error
goto :eof
:error
echo Something went wrong. Read the message above.
pause
