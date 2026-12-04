@echo off
cd /d "%~dp0"
echo Evidence Exchange - local LM Studio demo
echo Keep this window open while using the demo
where py >nul 2>nul
if not errorlevel 1 (
    py -X utf8 app.py
) else (
    python -X utf8 app.py
)
echo.
echo If Python was not found, install Python 3.10 or newer from python.org
pause
