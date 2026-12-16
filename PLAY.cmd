@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if not errorlevel 1 (
    py -3 --version >nul 2>&1
    if not errorlevel 1 (
        py -3 "%~dp0frontier.py" %*
        if errorlevel 1 pause
        exit /b
    )
)
where python >nul 2>&1
if not errorlevel 1 (
    python --version >nul 2>&1
    if not errorlevel 1 (
        python "%~dp0frontier.py" %*
        if errorlevel 1 pause
        exit /b
    )
)
echo Python 3.9 or newer is required. Install Python and run PLAY.cmd again.
pause
exit /b 1
