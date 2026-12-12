@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo   AirDrop AI Agent - CONTROL MODE
echo ==========================================
where py >nul 2>nul
if errorlevel 1 (echo Install Python 3.11+ first.& pause& exit /b 1)
if not exist ".venv\Scripts\python.exe" py -3 -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
echo Installing YOLO and desktop-control dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements-yolo.txt -r requirements-control.txt
if errorlevel 1 goto failed
echo.
echo CONTROL IS DISARMED by default.
echo F8 = arm/disarm, F9 = emergency release, F10 = quit.
echo Start only in a session you are authorized to automate.
".venv\Scripts\python.exe" run_agent.py --yolo --control
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Setup or launch failed.
pause
exit /b 1
