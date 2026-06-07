@echo off
REM ============================================================
REM  Momentum Screener - one-click start for Windows
REM ============================================================
cd /d "%~dp0"

echo.
echo === Momentum Screener ===
echo.

REM First run: create a virtual environment and install packages.
if not exist ".venv\" (
    echo First-time setup: creating virtual environment...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    echo Installing packages ^(this takes a minute the first time^)...
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)

echo.
echo Starting screener...
echo   On this PC:    http://localhost:8000
echo   On your phone: http://YOUR-PC-IP:8000   (run ipconfig to find YOUR-PC-IP)
echo.
python server.py

pause
