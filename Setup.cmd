@echo off
setlocal
cd /d "%~dp0"
echo Laser Eyes  /  Setup
if exist ".venv\Scripts\python.exe" goto install
py -3.11 -c "import struct;assert struct.calcsize('P')==8" >nul 2>&1
if errorlevel 1 goto fallback
py -3.11 -m venv .venv
if errorlevel 1 goto failed
goto install
:fallback
python -c "import sys,struct;assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto failed
:install
echo Installing Python packages. Keep this window open.
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -X utf8 -m unittest discover -s tests
if errorlevel 1 goto failed
copy /y requirements.txt .venv\laser-eyes-installed.txt >nul
if errorlevel 1 goto failed
echo Ready. Launch LaserEyes.cmd
exit /b 0
:missing
echo Python 3.11 x64 is missing. Install it with Python Launcher, then retry.
echo https://www.python.org/downloads/release/python-3119/
goto stop
:failed
echo Setup failed. Check your internet connection and see docs/guide.md.
:stop
if not defined LASER_EYES_BATCH pause
exit /b 1
