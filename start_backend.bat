@echo off
cd /d "%~dp0backend"

where python >nul 2>nul
if errorlevel 1 goto :nopython

if exist .venv\Scripts\activate.bat goto :venvok
echo [1/5] Creating virtual environment...
python -m venv .venv
if errorlevel 1 goto :fail
:venvok
call .venv\Scripts\activate.bat

if exist .venv\installed.ok goto :installed
echo [2/5] Installing packages - first time takes 10-20 minutes, do not close this window...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto :fail
echo ok> .venv\installed.ok
:installed

if not exist .env copy .env.example .env >nul
if exist vris.db goto :seeded
echo [3/5] Creating database and sample data...
python scripts\seed.py
if errorlevel 1 goto :fail
:seeded

if exist models\best.pt goto :model
echo [4/5] Downloading YOLOv8 model - if this fails the system runs in DEMO mode...
python scripts\download_model.py
:model

echo [5/5] Starting backend at http://localhost:8000
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
echo.
echo Backend stopped.
pause
exit /b 0

:nopython
echo.
echo *** Python not found. Install Python 3.11 or 3.12 from python.org
echo *** and tick "Add python.exe to PATH" during install, then run this file again.
pause
exit /b 1

:fail
echo.
echo *** ERROR - copy the messages above and send them to Claude ***
pause
exit /b 1
