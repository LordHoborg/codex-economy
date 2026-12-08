@echo off
setlocal
cd /d "%~dp0"
echo Economy Studio - desktop installation
echo Close any running Economy Studio window before installing or updating.
echo This installs pywebview and keyring from PyPI in an isolated user environment.
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0install_desktop.py"
goto done
:python
where python >nul 2>nul
if errorlevel 1 goto missing
python "%~dp0install_desktop.py"
goto done
:missing
echo Python 3.11 or newer is required. https://www.python.org/downloads/
pause
exit /b 1
:done
pause
