@echo off
cd /d "%~dp0"
echo Evidence Exchange - local LM Studio demo
echo Keep this window open while using the demo
where py >nul 2>nul
if not errorlevel 1 (
    py -3 -X utf8 start.py %*
) else (
    python -X utf8 start.py %*
)
set "DEMO_EXIT_CODE=%errorlevel%"
echo.
echo Read any startup error above. Python 3.10+ and LM Studio must be installed.
pause
exit /b %DEMO_EXIT_CODE%
