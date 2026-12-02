@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
    py web_app.py
) else (
    python web_app.py
)
pause
