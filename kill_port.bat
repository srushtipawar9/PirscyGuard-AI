@echo off
title PiracyGuard AI - Port Killer and Backend Starter
echo ============================================
echo   PiracyGuard AI - Fixing Port 8000
echo ============================================
echo.

echo [1] Finding process on port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    echo     Found PID: %%a on port 8000
    echo     Killing PID %%a...
    taskkill /PID %%a /F >nul 2>&1
    echo     Killed successfully
)

echo.
echo [2] Also killing any remaining Python processes...
taskkill /F /IM python.exe >nul 2>&1
echo     Done

echo.
echo [3] Waiting 3 seconds for port to free up...
timeout /t 3 /nobreak >nul

echo.
echo [4] Verifying port 8000 is free...
netstat -ano | findstr :8000 >nul 2>&1
if errorlevel 1 (
    echo     Port 8000 is now FREE
) else (
    echo     WARNING: Port 8000 may still be in use
)

echo.
echo [5] Starting PiracyGuard AI Backend...
echo     Visit http://localhost:8000 after startup
echo     Visit http://localhost:8000/docs for API docs
echo     Press Ctrl+C to stop
echo.
cd /d %~dp0
python backend/app.py

pause
