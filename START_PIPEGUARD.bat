@echo off
rem ======================================================================
rem  PIPEGUARD - one-click start for Windows
rem  Double-click this file. The first time it sets everything up
rem  (needs internet, about 3-5 minutes). After that it starts in seconds.
rem  Keep the black window open while you use the app. Close it to stop.
rem ======================================================================
setlocal EnableExtensions
title PIPEGUARD
cd /d "%~dp0"

echo.
echo  ===============================================
echo    PIPEGUARD - Pipeline CP and Integrity Tool
echo  ===============================================
echo.

rem --- 1. Make sure we are not running from inside the ZIP file ----------
if not exist "app\streamlit_app.py" goto not_extracted
echo "%CD%" | find /i "\AppData\Local\Temp\" >nul
if not errorlevel 1 goto not_extracted

rem --- 2. Find Python 3.10 or newer (3.12 preferred) ---------------------
set "PY="
for %%V in (3.12 3.13 3.11 3.14 3.10) do (
    if not defined PY (
        py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
    )
)
if defined PY goto have_python
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 goto no_python
set "PY=python"
:have_python
echo  Using Python: %PY%

rem --- 3. Create the private Python environment (.venv) the first time ---
if exist ".venv\Scripts\python.exe" goto check_install
echo  [1/3] First run: creating a private Python environment in .venv ...
%PY% -m venv .venv
if errorlevel 1 goto venv_failed

:check_install
rem Re-install only when requirements.txt changed since the last install.
fc /b requirements.txt ".venv\installed-requirements.txt" >nul 2>&1
if not errorlevel 1 goto ready
echo  [2/3] Installing the libraries PIPEGUARD needs.
echo        This needs internet and takes a few minutes the first time ...
echo.
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --upgrade pip >nul 2>&1
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto install_failed
copy /y requirements.txt ".venv\installed-requirements.txt" >nul

:ready
if /i "%~1"=="test" goto run_tests

rem --- 4. Start the app ---------------------------------------------------
echo.
echo  [3/3] Starting PIPEGUARD ...
echo.
echo        Your web browser will open at  http://localhost:8501
echo        If it does not, open your browser and type that address.
echo.
echo        KEEP THIS WINDOW OPEN while you use the app.
echo        To stop PIPEGUARD, close this window (or press Ctrl+C).
echo.
".venv\Scripts\python.exe" -m streamlit run app\streamlit_app.py
echo.
echo  PIPEGUARD has stopped.
pause
exit /b 0

:run_tests
echo.
echo  Running the automatic tests (takes about 1 minute) ...
echo.
".venv\Scripts\python.exe" -m pytest -q
set "TEST_RESULT=%errorlevel%"
echo.
echo  Running the validation against ASME B31G worked examples ...
echo.
".venv\Scripts\python.exe" validation\validate.py
set "VAL_RESULT=%errorlevel%"
echo.
if "%TEST_RESULT%%VAL_RESULT%"=="00" (
    echo  RESULT: ALL TESTS AND VALIDATION CASES PASSED.
) else (
    echo  RESULT: SOMETHING FAILED. Scroll up and look for the word FAILED.
)
echo.
pause
exit /b 0

rem --- Error messages -------------------------------------------------------
:not_extracted
echo  PROBLEM: You opened this file from inside the ZIP.
echo.
echo  Fix: close this window, right-click the ZIP file, choose "Extract All...",
echo       open the extracted pipeguard folder and double-click
echo       START_PIPEGUARD.bat again.
echo.
pause
exit /b 1

:no_python
echo  PROBLEM: Python 3.10 or newer was not found on this computer.
echo.
echo  Fix:
echo   1. Go to  https://www.python.org/downloads/  and install Python 3.12.
echo   2. On the first screen of the installer TICK the box
echo      "Add python.exe to PATH", then click "Install Now".
echo   3. Double-click START_PIPEGUARD.bat again.
echo.
start "" "https://www.python.org/downloads/"
pause
exit /b 1

:venv_failed
echo  PROBLEM: Could not create the .venv folder.
echo  Fix: move the pipeguard folder somewhere simple, for example
echo       C:\pipeguard  or your Desktop, and try again.
echo.
pause
exit /b 1

:install_failed
echo.
echo  PROBLEM: Installing the libraries failed.
echo  Most common reasons and fixes:
echo   - No internet: connect to Wi-Fi and double-click this file again.
echo   - Half-finished install: delete the ".venv" folder inside pipeguard,
echo     then double-click this file again.
echo   - Very new Python version: install Python 3.12 from python.org,
echo     delete the ".venv" folder, and try again.
echo.
pause
exit /b 1
