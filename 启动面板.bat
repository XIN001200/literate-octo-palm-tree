@echo off
chcp 65001 >nul
title Python Finder Panel Launcher
cd /d "%~dp0"

set "PY="
if exist "E:\Python\python.exe" set "PY=E:\Python\python.exe"
if not defined PY (
  python --version >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY (
  py -3 --version >nul 2>nul
  if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
  if exist "%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\python.exe" set "PY=%USERPROFILE%\.workbuddy\binaries\python\versions\3.13.12\python.exe"
)
if not defined PY (
  echo [ERROR] Python 3 not found. Please install Python 3 and add it to PATH.
  pause
  exit /b 1
)

echo Using Python: %PY%
echo Starting Python backend and opening browser...
echo Keep this window open while using the panel. Press Ctrl+C to stop.
echo.
%PY% server.py --open
echo.
echo Server stopped.
pause
