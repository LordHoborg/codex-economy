@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0venv\Scripts\python.exe" (
  "%~dp0venv\Scripts\python.exe" "%~dp0repair_manager.py" gui
) else (
  py -3 "%~dp0repair_manager.py" gui
)
if errorlevel 1 pause
