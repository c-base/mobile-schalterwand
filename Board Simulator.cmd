@echo off
setlocal
cd /d "%~dp0"
title UNTER DRUCK - Board simulator
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" app.py simulator
) else (
  python app.py simulator
)
if errorlevel 1 pause
