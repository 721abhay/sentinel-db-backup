@echo off
REM Quick Start Script for Database Backup Utility (Windows)

echo ============================================================
echo Database Backup Utility - Quick Start
echo ============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/
    pause
    exit /b 1
)

echo [1/4] Python found
python --version

REM Create virtual environment (optional but recommended)
echo.
echo [2/4] Setting up virtual environment...
if not exist venv (
    python -m venv venv
    echo Virtual environment created
) else (
    echo Virtual environment already exists
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install dependencies
echo.
echo [3/4] Installing dependencies...
pip install -r requirements.txt

REM Create necessary directories
echo.
echo [4/4] Creating directories...
if not exist logs mkdir logs
if not exist backups mkdir backups
if not exist test_data mkdir test_data
if not exist test_backups mkdir test_backups

echo.
echo ============================================================
echo Setup Complete!
echo ============================================================
echo.
echo Next steps:
echo   1. Copy .env.example to .env and configure your credentials
echo   2. Run the test suite: python test_backup.py
echo   3. Try your first backup: python dbbackup.py --help
echo.
echo For detailed usage, see USAGE_GUIDE.md
echo.

pause
