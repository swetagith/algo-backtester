@echo off
REM ============================================
REM AlgoTrader Pro - Startup Script
REM Launches both backend server and frontend in separate terminals
REM ============================================

setlocal enabledelayedexpansion

echo.
echo ╔═══════════════════════════════════════════════════════╗
echo ║          AlgoTrader Pro - Client-Server Edition       ║
echo ║                    Startup Script                     ║
echo ╚═══════════════════════════════════════════════════════╝
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ from https://python.org
    pause
    exit /b 1
)

echo ✓ Python found
echo.

REM Check if required packages are installed
echo Checking dependencies...
python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: Required packages not installed
    echo Run: pip install -r requirements.txt
    pause
    exit /b 1
)

echo ✓ All dependencies installed
echo.

REM Kill any existing processes on port 8000 and 8501
echo Cleaning up old processes...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
    taskkill /PID %%a /F >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8501') do (
    taskkill /PID %%a /F >nul 2>&1
)

REM Get the directory where this script is located
cd /d "%~dp0"

echo.
echo ════════════════════════════════════════════════════════
echo Starting Backend Server (FastAPI)...
echo ════════════════════════════════════════════════════════
echo.

REM Start backend server in a new terminal
start cmd /k "color 0A & echo FastAPI Backend Server & echo. & uvicorn server:app --reload --port 8000 & pause"

timeout /t 3 /nobreak >nul

echo.
echo ════════════════════════════════════════════════════════
echo Starting Frontend Client (Streamlit)...
echo ════════════════════════════════════════════════════════
echo.

REM Start frontend client in a new terminal
start cmd /k "color 0B & echo Streamlit Frontend Client & echo. & streamlit run app_client.py & pause"

echo.
echo ✓ Both services are starting...
echo.
echo 📊 Backend Server: http://localhost:8000
echo    API Docs:       http://localhost:8000/docs
echo.
echo 💻 Frontend Client: http://localhost:8501
echo.
echo Press any key to continue...
pause

echo.
echo ✓ Services are now running!
echo.
echo To stop all services:
echo   - Close the server terminal (Ctrl+C)
echo   - Close the client terminal (Ctrl+C)
echo.
echo For help, see ARCHITECTURE.md
echo.
