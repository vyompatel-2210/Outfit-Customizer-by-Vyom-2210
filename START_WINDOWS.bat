@echo off
setlocal
cd /d "%~dp0"
echo Outfit Customizer 2.0
echo.
if exist ".venv\Scripts\python.exe" goto install
echo First-time setup: preparing your Python environment. Please wait...
where py >nul 2>nul
if errorlevel 1 goto use_python
py -3 -m venv .venv
goto check_env
:use_python
python -m venv .venv
:check_env
if errorlevel 1 goto setup_failed
:install
echo Checking app libraries...
".venv\Scripts\python.exe" -c "import customtkinter, PIL" >nul 2>nul
if not errorlevel 1 goto launch
echo Downloading the required libraries. Keep this window open...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto setup_failed
:launch
echo Opening Outfit Customizer. Keep this window open while using the app.
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause
exit /b
:setup_failed
echo.
echo Setup could not finish. Install Python 3.10 or newer with pip and Tk support.
echo Keep an internet connection available for the first run, then try again.
pause
exit /b 1
