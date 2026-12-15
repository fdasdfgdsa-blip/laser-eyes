@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
py -3.11 -m venv .venv
if errorlevel 1 goto failed
:install
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m unittest discover -s tests
if errorlevel 1 goto failed
echo Ready. Launch LaserEyes.cmd
exit /b 0
:failed
echo Setup failed. Check Python 3.11 x64, internet access and README.md.
pause
exit /b 1
