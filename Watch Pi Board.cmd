@echo off
setlocal
cd /d "%~dp0"
title UNTER DRUCK - Watch Pi board
set "PIN=backups\Pi4-20261218-213132\pi4_known_hosts"
if exist "%PIN%" (
  python -m simulator.pi alien@10.0.1.40 --known-hosts "%PIN%" --alias unter-druck-pi4
) else (
  python -m simulator.pi alien@unter-druck.local
)
if errorlevel 1 pause
