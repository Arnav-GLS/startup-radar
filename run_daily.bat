@echo off
echo ========================================
echo StartupRadar - Daily Research Run
echo ========================================
echo.

REM Clear PYTHONPATH to prevent interference
set PYTHONPATH=

REM Activate venv and run
cd /d "C:\Users\ASUS\startupradar"
.venv\Scripts\python.exe main.py

echo.
echo ========================================
echo Run complete
echo ========================================
pause