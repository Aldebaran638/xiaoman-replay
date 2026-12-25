@echo off
cd /d "%~dp0"
if exist "D:\XiaomanLab\env\Scripts\python.exe" (
 "D:\XiaomanLab\env\Scripts\python.exe" -X utf8 dashboard.py
) else (
 python -X utf8 dashboard.py
)
if errorlevel 1 pause
