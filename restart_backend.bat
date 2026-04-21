@echo off
title PiracyGuard AI - Restart Backend
echo Restarting PiracyGuard AI Backend...
echo.
echo [1] Killing port 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    taskkill /PID %%a /F >nul 2>&1
)
taskkill /F /IM python.exe >nul 2>&1
echo     Done
echo.
echo [2] Waiting...
timeout /t 2 /nobreak >nul
echo.
echo [3] Starting backend...
cd /d %~dp0
python backend/app.py
