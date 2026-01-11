@echo off
REM ===============================================================================
REM  SVONY INJECTION PROXY
REM  Real-time packet injection through SOCKS4 proxy
REM ===============================================================================

title Svony Injection Proxy

REM Check if Python is available
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo ERROR: Python not found in PATH
    pause
    exit /b 1
)

REM Change to script directory
cd /d "%~dp0"

echo.
echo === SVONY INJECTION PROXY ===
echo.
echo 1. Configure AutoEvony to use proxy: ss4://127.0.0.1:9100
echo 2. Start AutoEvony and let it connect
echo 3. Type commands to inject packets
echo.
echo Type "help" for available commands
echo.

python src\borg\socks4_inject_proxy.py %*

pause
