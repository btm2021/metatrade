@echo off
chcp 65001 >nul
title Restart MT5 Bridge Server

echo.
echo ═══════════════════════════════════════════════════════════════════
echo   🔄 RESTARTING MT5 BRIDGE SERVER
echo ═══════════════════════════════════════════════════════════════════
echo.

REM Stop existing processes
call stop_server.bat

echo.
echo ⏳ Waiting 3 seconds before restart...
timeout /t 3 /nobreak >nul

REM Start server
call start_server.bat
