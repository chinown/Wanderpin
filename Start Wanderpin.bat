@echo off
title Wanderpin
cd /d "%~dp0"

REM The Python environment lives in a short path: the iPhone tunnel DLL fails to load from long paths.
set "VENV=%LOCALAPPDATA%\Wanderpin\venv"

if not exist "%VENV%\Scripts\python.exe" (
    echo First run: setting up Wanderpin. This takes a minute or two...
    python -m venv "%VENV%" || (echo Python 3 is required: https://www.python.org/downloads/ & pause & exit /b 1)
    "%VENV%\Scripts\python.exe" -m pip install --quiet --upgrade pip
    "%VENV%\Scripts\python.exe" -m pip install --quiet pymobiledevice3==11.67.2 charset_normalizer || (echo Install failed. & pause & exit /b 1)
)

"%VENV%\Scripts\python.exe" server.py
pause
