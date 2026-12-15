@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run Setup.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m unittest discover -s tests -v
set "result=%errorlevel%"
if not defined LASER_EYES_BATCH pause
exit /b %result%
