@echo off
chcp 65001 >nul
title Stop MT5 Bridge Server

echo.
echo ═══════════════════════════════════════════════════════════════════
echo   🛑 STOPPING MT5 BRIDGE SERVER
echo ═══════════════════════════════════════════════════════════════════
echo.

REM Kill Python server processes
echo ⏳ Stopping Python server...
taskkill /F /IM python.exe /T 2>nul
if "%ERRORLEVEL%"=="0" (
    echo ✓ Python server stopped
) else (
    echo ⚠️  No Python server running
)

echo.
echo ⏳ Stopping MetaTrader 5...
taskkill /F /IM terminal64.exe /T 2>nul
if "%ERRORLEVEL%"=="0" (
    echo ✓ MetaTrader 5 stopped
) else (
    echo ⚠️  MetaTrader 5 not running
)

echo.
echo ═══════════════════════════════════════════════════════════════════
echo   ✓ CLEANUP COMPLETE
echo ═══════════════════════════════════════════════════════════════════
echo.
timeout /t 3 /nobreak >nul
