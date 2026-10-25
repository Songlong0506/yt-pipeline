@echo off
rem Bấm đúp file này để mở giao diện Xưởng video (http://127.0.0.1:8770). Đóng cửa sổ này để tắt.
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Chua cai dat moi truong. Xem muc "1. Cai dat" trong README.md
  pause
  exit /b 1
)
".venv\Scripts\python.exe" tools\studio.py %*
pause
