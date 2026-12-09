@echo off
setlocal
cd /d "%~dp0"
echo Economy Studio - install or update
echo Close any running Economy Studio window before installing.
echo Existing conversations and provider settings will be preserved.
echo This installs desktop dependencies and the tested Aider, Ruff and ast-grep tools.
where py >nul 2>nul
if errorlevel 1 goto python
py -3.12 -c "import sys; sys.exit(0)" >nul 2>nul
if not errorlevel 1 goto py312
py -3.11 -c "import sys; sys.exit(0)" >nul 2>nul
if not errorlevel 1 goto py311
goto python
:py312
py -3.12 "%~dp0install_desktop.py"
goto done
:py311
py -3.11 "%~dp0install_desktop.py"
goto done
:python
where python >nul 2>nul
if errorlevel 1 goto installed
python -c "import sys; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) else 1)" >nul 2>nul
if errorlevel 1 goto installed
python "%~dp0install_desktop.py"
goto done
:installed
set "EXISTING_PY=%LOCALAPPDATA%\EconomyStudio\venv\Scripts\python.exe"
if not exist "%EXISTING_PY%" goto missing
"%EXISTING_PY%" -c "import sys; sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) else 1)" >nul 2>nul
if errorlevel 1 goto missing
"%EXISTING_PY%" "%~dp0install_desktop.py"
goto done
:missing
echo Python 3.11 or 3.12 is required. https://www.python.org/downloads/
if /I not "%~1"=="--no-pause" pause
exit /b 1
:done
set "INSTALL_EXIT=%ERRORLEVEL%"
if not "%INSTALL_EXIT%"=="0" echo Installation did not complete. Review the error above and rerun. Do not delete the previous installation or state.
if /I not "%~1"=="--no-pause" pause
exit /b %INSTALL_EXIT%
