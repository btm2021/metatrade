@echo off
chcp 65001 >nul
title MT5 Bridge Server Launcher

echo.
echo ═══════════════════════════════════════════════════════════════════
echo   🚀 MT5 BRIDGE SERVER LAUNCHER
echo ═══════════════════════════════════════════════════════════════════
echo.

REM Check if MetaTrader 5 is already running
tasklist /FI "IMAGENAME eq terminal64.exe" 2>NUL | find /I /N "terminal64.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo ✓ MetaTrader 5 is already running
) else (
    echo ⚙️  Starting MetaTrader 5...
    start "" "C:\Program Files\MetaTrader 5 IC Markets Global\terminal64.exe"
    echo ✓ MetaTrader 5 started
    echo ⏳ Waiting 5 seconds for MT5 to initialize...
    timeout /t 5 /nobreak >nul
)

echo.
echo ⚙️  Activating Python virtual environment...
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo ✓ Virtual environment activated
) else (
    echo ⚠️  Virtual environment not found, using system Python
)

echo.
echo ⚙️  Starting Flask server...
echo.
python server.py

REM If server stops, pause to see any error messages
if errorlevel 1 (
    echo.
    echo ═══════════════════════════════════════════════════════════════════
    echo   ❌ SERVER STOPPED WITH ERROR
    echo ═══════════════════════════════════════════════════════════════════
    echo.
    pause
)
