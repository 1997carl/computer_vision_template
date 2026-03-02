@echo off
REM Run script for Camera Image Processing System (Windows)

echo ========================================
echo Camera Image Processing System
echo ========================================

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH.
    echo Please install Python 3.8 or higher from https://python.org
    pause
    exit /b 1
)

REM Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set "PYVER=%%i"
echo Python version: %PYVER%

REM Run the Python run script
echo.
echo Starting application...
echo Press 'q' or ESC to quit, 's' to save frame.
echo ----------------------------------------

python scripts/run.py %*

if errorlevel 1 (
    echo.
    echo Application exited with error.
) else (
    echo.
    echo Application exited successfully.
)

echo ----------------------------------------
pause