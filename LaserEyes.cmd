@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
".venv\Scripts\python.exe" -c "import PySide6.QtWidgets,cv2,cv2_enumerate_cameras,numpy,pyvirtualcam" >nul 2>&1
if not errorlevel 1 goto launch
:setup
call Setup.cmd
if errorlevel 1 exit /b 1
:launch
".venv\Scripts\python.exe" -X utf8 app.py %*
if errorlevel 1 pause
