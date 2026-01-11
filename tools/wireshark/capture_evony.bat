@echo off
REM Evony Traffic Capture - Quick Start
REM Run as Administrator!

echo.
echo ========================================
echo   EVONY TRAFFIC CAPTURE (tshark)
echo ========================================
echo.

REM Check for tshark
set TSHARK="C:\Program Files\Wireshark\tshark.exe"
if not exist %TSHARK% set TSHARK="C:\Program Files (x86)\Wireshark\tshark.exe"
if not exist %TSHARK% (
    echo ERROR: Wireshark not found!
    echo Download from: https://www.wireshark.org
    pause
    exit /b 1
)

REM Create captures directory
if not exist captures mkdir captures

echo Found tshark: %TSHARK%
echo.
echo [1] List network interfaces
echo [2] Capture Evony traffic (5 minutes)
echo [3] Live capture (show packets in real-time)
echo [4] Analyze existing capture
echo.
set /p choice="Select option: "

if "%choice%"=="1" (
    echo.
    echo Available interfaces:
    %TSHARK% -D
    echo.
    echo Note the number of your network adapter
    pause
    goto :eof
)

if "%choice%"=="2" (
    set /p iface="Enter interface number: "
    echo.
    echo Starting 5-minute capture...
    echo Launch Evony and login NOW!
    echo.
    set timestamp=%date:~-4%%date:~4,2%%date:~7,2%_%time:~0,2%%time:~3,2%%time:~6,2%
    set timestamp=%timestamp: =0%
    %TSHARK% -i %iface% -f "host 216.66.17.168 and port 443" -a duration:300 -w captures\evony_%timestamp%.pcapng
    echo.
    echo Capture complete! Analyzing...
    python analyze_pcap.py captures\evony_%timestamp%.pcapng
    pause
    goto :eof
)

if "%choice%"=="3" (
    set /p iface="Enter interface number: "
    echo.
    echo Live capture - Press Ctrl+C to stop
    echo.
    %TSHARK% -i %iface% -f "host 216.66.17.168 and port 443" -T fields -e frame.time_relative -e ip.src -e ip.dst -e tcp.len -e data.data
    pause
    goto :eof
)

if "%choice%"=="4" (
    set /p pcapfile="Enter pcap file path: "
    python analyze_pcap.py %pcapfile%
    pause
    goto :eof
)

echo Invalid option
pause
