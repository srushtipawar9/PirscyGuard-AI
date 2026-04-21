@echo off
title PiracyGuard AI - Stop All Services
echo ============================================
echo   PiracyGuard AI - Stopping All Services
echo ============================================
echo.
echo [1] Killing Python processes...
taskkill /F /IM python.exe >nul 2>&1
echo     Done
echo.
echo [2] Killing Streamlit processes...
taskkill /F /IM streamlit.exe >nul 2>&1
echo     Done
echo.
echo [3] Verifying port 8000 is free...
netstat -ano | findstr :8000 >nul 2>&1
if errorlevel 1 (
    echo     Port 8000 is FREE
) else (
    echo     Forcing kill on port 8000...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
        taskkill /PID %%a /F >nul 2>&1
    )
)
echo.
echo [4] Verifying port 8501 is free...
netstat -ano | findstr :8501 >nul 2>&1
if errorlevel 1 (
    echo     Port 8501 is FREE
) else (
    echo     Forcing kill on port 8501...
    for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8501') do (
        taskkill /PID %%a /F >nul 2>&1
    )
)
echo.
echo ============================================
echo   All PiracyGuard AI services stopped
echo ============================================
pause
