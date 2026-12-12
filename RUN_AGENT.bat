@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo       AirDrop AI Agent - Launcher
echo ==========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher was not found. Install Python 3.11 or newer and enable PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
echo Installing or checking dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt mss
if errorlevel 1 goto failed
echo.
echo Starting live visual preview...
".venv\Scripts\python.exe" run_agent.py
if errorlevel 1 goto failed
echo.
echo Agent stopped.
pause
exit /b 0
:failed
echo.
echo Setup or launch failed. Read the error above.
pause
exit /b 1
