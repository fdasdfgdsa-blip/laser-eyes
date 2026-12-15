@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
fc /b requirements.txt .venv\laser-eyes-installed.txt >nul 2>&1
if not errorlevel 1 goto launch
:setup
call Setup.cmd
if errorlevel 1 exit /b 1
:launch
".venv\Scripts\python.exe" -X utf8 app.py %*
if errorlevel 1 (
  echo Cannot start Laser Eyes. Try Setup.cmd and check docs/guide.md.
  pause
  exit /b 1
)
