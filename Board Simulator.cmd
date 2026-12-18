@echo off
setlocal
cd /d "%~dp0"
title UNTER DRUCK - Board simulator
python app.py simulator
if errorlevel 1 pause
