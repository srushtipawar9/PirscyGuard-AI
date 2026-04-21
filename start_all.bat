@echo off
title PiracyGuard AI - Full System Launcher
echo ============================================
echo   PiracyGuard AI - Starting All Services
echo ============================================
echo.

echo [1] Killing any existing Python processes...
taskkill /F /IM python.exe >nul 2>&1
echo     Done

echo.
echo [2] Waiting for ports to free up...
timeout /t 3 /nobreak >nul
echo     Done

echo.
echo [3] Checking model files...
if not exist "model\piracy_model.pkl" (
    echo     Model not found - training now...
    python emergency_fix.py
    if errorlevel 1 (
        echo     ERROR: Model training failed
        pause
        exit /b 1
    )
) else (
    echo     Model files found - OK
)

echo.
echo [4] Starting Backend Server on port 8000...
start "PiracyGuard-Backend" cmd /k "cd /d %~dp0 && echo Starting backend... && python backend/app.py"
echo     Backend starting...
timeout /t 4 /nobreak >nul

echo.
echo [5] Starting Dashboard on port 8501...
start "PiracyGuard-Dashboard" cmd /k "cd /d %~dp0 && echo Starting dashboard... && streamlit run frontend/dashboard.py"
echo     Dashboard starting...
timeout /t 4 /nobreak >nul

echo.
echo ============================================
echo   ALL SERVICES STARTED SUCCESSFULLY
echo ============================================
echo   Backend API : http://localhost:8000
echo   API Docs    : http://localhost:8000/docs
echo   Dashboard   : http://localhost:8501
echo   Health Check: http://localhost:8000/api/health
echo ============================================
echo.
echo Opening dashboard in browser...
timeout /t 2 /nobreak >nul
start http://localhost:8501
echo.
echo Press any key to exit this launcher...
pause >nul
