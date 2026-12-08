@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 (
    py -3 start_app.py
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3 is not installed or is not on PATH.
        echo Install Python 3.10 or newer from https://www.python.org/downloads/
        echo Make sure to select "Add Python to PATH" during installation.
        pause
        exit /b 1
    )
    python start_app.py
)

if errorlevel 1 (
    echo.
    echo The application could not be started. Read the error above.
    pause
)
