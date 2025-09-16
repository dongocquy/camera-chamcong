@echo off
cd /d D:\Hosted\ChamCong

REM Kiểm tra nếu môi trường ảo không tồn tại
if not exist ".venv\Scripts\activate.bat" (
    echo ❌ Không tìm thấy môi trường ảo! Vui lòng tạo bằng: python -m venv .venv
    pause
    exit /b
)

call .venv\Scripts\activate.bat
cd /d D:\Hosted\ChamCong
REM Kiểm tra lại python
where python

REM Chạy chương trình
python main.py
pause
