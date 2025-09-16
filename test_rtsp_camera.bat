@echo off
echo ========================================
echo    RTSP Camera Test Script
echo ========================================
echo.

REM Kiểm tra xem có môi trường ảo không
if exist ".venv\Scripts\activate.bat" (
    echo [INFO] Kích hoạt môi trường ảo...
    call .venv\Scripts\activate.bat
) else (
    echo [WARNING] Không tìm thấy môi trường ảo .venv
    echo [INFO] Sử dụng Python hệ thống...
)

echo.
echo [INFO] Chạy script test RTSP camera...
echo [INFO] Camera: admin:SVQKDV@192.168.157.54/ch1main
echo.

REM Chạy script Python
python test_rtsp_camera.py

echo.
echo [INFO] Script đã hoàn thành.
pause 