@echo off
title TruthLens - Full App Launcher
echo ==========================================
echo  Starting TruthLens...
echo ==========================================
echo.

echo [1/2] Starting Backend on port 8000...
start "TruthLens Backend" cmd /k "cd /d C:\Users\raghu\OneDrive\Desktop\RaghuSH\mainone\truthlens\backend && python run_server.py"

echo Waiting for backend to initialize...
ping 127.0.0.1 -n 4 >nul

echo [2/2] Starting Frontend on port 5173...
start "TruthLens Frontend" cmd /k "cd /d C:\Users\raghu\OneDrive\Desktop\RaghuSH\mainone\truthlens\frontend && npm run dev"

echo Waiting for frontend to initialize...
ping 127.0.0.1 -n 4 >nul

echo.
echo ==========================================
echo  TruthLens is running!
echo  Opening browser to: http://localhost:5173
echo ==========================================
echo.
start http://localhost:5173

pause
