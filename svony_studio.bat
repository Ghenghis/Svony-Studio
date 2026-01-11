@echo off
REM ===============================================================================
REM  SVONY STUDIO LAUNCHER
REM  "Resistance is Futile" - Borg
REM ===============================================================================

title Svony Studio

REM Check if Python is available
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ERROR: Python not found in PATH
    echo Please install Python 3.10+ and add it to PATH
    pause
    exit /b 1
)

REM Change to script directory
cd /d "%~dp0"

REM Display colorful ASCII logo
echo.
call npx -y oh-my-logo "Svony" --block-font 3d --filled --palette-colors "#00ff88,#00ccff,#0088ff" -d diagonal 2>nul
call npx -y oh-my-logo "Studio" --block-font simple3d --filled --palette-colors "#ff8800,#ffaa00,#ffcc00" -d horizontal 2>nul
echo.
call npx -y oh-my-logo "Powered By Borg" -f small --palette-colors "#666666,#999999" 2>nul
echo.
echo Starting Svony Studio...
echo.

python main.py %*

if %errorlevel% neq 0 (
    echo.
    echo Svony Studio exited with error code: %errorlevel%
    pause
)
