@echo off
REM SeeStar S50 Web Application Development Setup for Windows
REM Run this script to set up both backend and frontend

setlocal enabledelayedexpansion

echo ================================
echo SeeStar S50 Web Application Setup
echo ================================
echo.

REM Backend setup
echo Setting up backend...
cd backend
if not exist "venv" (
    python -m venv venv
)
call venv\Scripts\activate.bat
pip install -r requirements.txt
echo ✓ Backend setup complete
cd ..
echo.

REM Frontend setup
echo Setting up frontend...
cd frontend
call npm install
echo ✓ Frontend setup complete
cd ..
echo.

echo ================================
echo Setup Complete!
echo ================================
echo.
echo To run the application:
echo.
echo Terminal 1 - Backend:
echo   cd backend
echo   venv\Scripts\activate.bat
echo   python main.py
echo.
echo Terminal 2 - Frontend:
echo   cd frontend
echo   npm start
echo.
echo Backend API: http://localhost:8000
echo Frontend UI: http://localhost:3000
echo.
pause
