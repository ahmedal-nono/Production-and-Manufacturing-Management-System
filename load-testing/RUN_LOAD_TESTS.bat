@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title FPMS - Load Tests
set "PYTHONIOENCODING=utf-8"

rem --- 1. local virtual environment (never the global Python) -------------
if not exist ".venv\Scripts\python.exe" (
  echo [setup] creating load-testing\.venv ...
  py -3 -m venv .venv
  if not exist ".venv\Scripts\python.exe" python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
  echo [setup] Python 3 was not found. Install Python 3.10+ and tick "Add python.exe to PATH".
  pause
  exit /b 1
)

rem --- 2. dependencies ------------------------------------------------------
".venv\Scripts\python.exe" -c "import locust, psutil, yaml, pymysql" >nul 2>&1
if errorlevel 1 (
  echo [setup] installing requirements ...
  ".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -r requirements.txt
  if errorlevel 1 (
    echo [setup] pip install failed. Check the internet connection and retry.
    pause
    exit /b 1
  )
)

rem --- 3. menu (or pass runner arguments: RUN_LOAD_TESTS.bat --doctor) ------
".venv\Scripts\python.exe" menu.py %*
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
  echo The load-test command ended with errors ^(exit %RC%^).
) else (
  echo Finished.
)
if "%~1"=="" pause
exit /b %RC%
