@echo off
REM Evony Charles Capture Analyzer
REM Drag and drop a Charles export file onto this script

if "%~1"=="" (
    echo.
    echo Usage: analyze_capture.bat ^<charles_export_file^>
    echo.
    echo Supported formats:
    echo   - .json  (Charles JSON export)
    echo   - .xml   (Charles XML export)  
    echo   - .chls  (Charles session file)
    echo.
    echo Export from Charles:
    echo   1. Select Evony traffic
    echo   2. File ^> Export Session ^> JSON Session File
    echo.
    pause
    exit /b 1
)

echo.
echo ========================================
echo  Evony Capture Analyzer
echo ========================================
echo.
echo Input: %~1
echo.

cd /d "%~dp0"
python evony_capture.py "%~1"

echo.
echo ========================================
echo  Analysis Complete
echo ========================================
echo.
echo Output files created:
echo   - %~dpn1.analyzed.json
echo   - %~dpn1.full.json
echo.
pause
