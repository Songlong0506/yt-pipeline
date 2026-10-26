@echo off
rem Bấm đúp file này để mở giao diện Xưởng video (http://127.0.0.1:8770). Đóng cửa sổ này để tắt.
rem Máy mới chưa có môi trường → hỏi có cài tự động không (scripts\setup.ps1).
chcp 65001 >nul
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" "%PY%" -c "import yaml, numpy, PIL, playwright" >nul 2>&1 && goto run

echo.
if exist "%PY%" echo Moi truong cai chua xong hoac bi thieu thu vien.
if not exist "%PY%" echo May nay chua cai moi truong cho Xuong video.
echo.
echo Cai dat tu dong se:
echo   - cai Python 3.12 va ffmpeg qua winget, neu may chua co
echo   - tao thu muc .venv va cai thu vien trong requirements.txt
echo   - tai trinh duyet Chromium dung de render
echo Mat khoang 5-10 phut, can Internet. Co the duoc hoi quyen Admin khi cai Python/ffmpeg.
echo.
choice /c YN /m "Cai dat ngay bay gio"
if errorlevel 2 goto skip

powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup.ps1"
if errorlevel 1 goto failed
rem nạp lại PATH từ registry để thấy ffmpeg/Python vừa cài mà không phải mở lại cửa sổ
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%P"
goto run

:skip
echo Bo qua. Muon cai bang tay: xem muc "1. Cai dat" trong README.md
pause
exit /b 1

:failed
echo.
echo Cai dat chua xong - doc loi o tren. Sua xong thi bam dup lai file nay de cai tiep.
pause
exit /b 1

:run
"%PY%" tools\studio.py %*
pause
