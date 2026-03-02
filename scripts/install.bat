@echo off
REM Installation script for Camera Image Processing System (Windows)

echo ========================================
echo Camera Image Processing System - Installation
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

REM Check if pip is installed
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo Error: pip is not installed.
    echo Please install pip or upgrade Python.
    pause
    exit /b 1
)

echo.
echo Installing dependencies...
echo ----------------------------------------

REM Install dependencies
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Error: Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo Setting up project environment...
echo ----------------------------------------

REM Create necessary directories
if not exist "data\input" mkdir data\input
if not exist "data\output" mkdir data\output
if not exist "data\logs" mkdir data\logs
if not exist "config" mkdir config

REM Create .gitkeep files
type nul > "data\input\.gitkeep"
type nul > "data\output\.gitkeep"
type nul > "data\logs\.gitkeep"

echo Directories created successfully.

REM Check if config exists, create default if not
if not exist "config\config.yaml" (
    echo Creating default configuration...
    python -c "from src.utils.config_loader import ConfigManager; ConfigManager('config/config.yaml').save()"
    if errorlevel 1 (
        echo Warning: Could not create default config.
    ) else (
        echo Default config created at config\config.yaml
    )
)

echo.
echo Checking OpenCV installation...
echo ----------------------------------------

REM Check OpenCV
python -c "import cv2; print('OpenCV version:', cv2.__version__)"
if errorlevel 1 (
    echo Warning: OpenCV not installed properly.
    echo Trying to reinstall...
    python -m pip install opencv-python --force-reinstall
)

echo.
echo Checking Pygame installation...
echo ----------------------------------------

REM Check Pygame
python -c "import pygame; print('Pygame version:', pygame.version.ver)"
if errorlevel 1 (
    echo Warning: Pygame not installed properly.
    echo Trying to reinstall...
    python -m pip install pygame --force-reinstall
)

echo.
echo Running basic tests...
echo ----------------------------------------

REM Run basic tests
python -m pytest tests/ -v -k "not slow" > test_output.txt 2>&1
if errorlevel 1 (
    echo Some tests failed. See test_output.txt for details.
) else (
    echo All basic tests passed.
)

echo.
echo ========================================
echo Installation completed!
echo ========================================
echo.
echo You can now run the application in several ways:
echo.
echo 1. Using the run script:
echo    scripts\run.bat
echo.
echo 2. Directly with Python:
echo    python src\main.py
echo.
echo 3. With custom config:
echo    python src\main.py config\custom_config.yaml
echo.
echo Keyboard shortcuts in the application:
echo    S: Save current frame
echo    P: Toggle image processing
echo    +: Increase binarization threshold
echo    -: Decrease binarization threshold
echo    M: Change binarization method
echo    T: Toggle timestamp milliseconds
echo    Q or ESC: Quit
echo.
echo For more information, see README.md
echo ========================================
echo.
pause