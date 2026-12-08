@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0launch.py"
goto done
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0launch.py"
goto done
:missing
echo Python 3.11 or newer is required.
echo Install it from https://www.python.org/downloads/
pause
exit /b 1
:done
if errorlevel 1 pause
