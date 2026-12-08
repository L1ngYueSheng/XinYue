@echo off
chcp 65001 >nul
python "%~dp0tools\launch_emulator.py"
if errorlevel 1 pause
