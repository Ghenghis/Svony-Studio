@echo off
REM Svony Studio - Progress Tracker
REM Usage: track.bat [command] [args]

cd /d D:\svony_studio

if "%1"=="" (
    echo.
    echo ========================================
    echo   SVONY STUDIO - Progress Tracker
    echo ========================================
    echo.
    python scripts/progress_tracker.py
    echo.
    echo Files generated:
    echo   - PROGRESS_TRACKER.md  (visual checklist)
    echo   - RESUME_PROMPT.md     (paste into new chat)
    echo.
    pause
    exit /b
)

if "%1"=="mark" (
    python scripts/progress_tracker.py mark %2
    pause
    exit /b
)

if "%1"=="resume" (
    python scripts/progress_tracker.py resume
    echo.
    echo ========================================
    echo Copy RESUME_PROMPT.md content to new chat!
    echo ========================================
    pause
    exit /b
)

if "%1"=="status" (
    python scripts/progress_tracker.py status
    pause
    exit /b
)

if "%1"=="open" (
    start "" "D:\svony_studio\PROGRESS_TRACKER.md"
    exit /b
)

if "%1"=="edit" (
    start "" "D:\svony_studio\PROJECT_STATE.json"
    exit /b
)

echo.
echo Usage:
echo   track.bat          - Generate progress files
echo   track.bat mark X   - Mark item X complete
echo   track.bat resume   - Generate resume prompt
echo   track.bat status   - Quick progress check
echo   track.bat open     - Open progress tracker
echo   track.bat edit     - Open state JSON
echo.
pause
