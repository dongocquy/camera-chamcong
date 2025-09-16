@echo off
echo ========================================
echo    Face Recognition Dual Camera Setup
echo ========================================
echo.

echo Bước 1: Cấu hình database
echo -------------------------
set /p MSSQL_HOST="Nhập SQL Server Host: "
set /p MSSQL_USER="Nhập SQL Server Username: "
set /p MSSQL_PASS="Nhập SQL Server Password: "
set /p MSSQL_DATA="Nhập Database Name: "

echo.
echo Bước 2: Cấu hình Slack
echo ----------------------
set /p SLACK_BOT_TOKEN="Nhập Slack Bot Token: "
set /p CHANNEL_ID="Nhập Channel ID chấm công: "
set /p CHANNEL_ID_KSL="Nhập Channel ID cân sản lượng: "

echo.
echo Bước 3: Cấu hình AWS (tùy chọn)
echo --------------------------------
set /p AWS_REGION="Nhập AWS Region (mặc định: ap-southeast-1): "
if "%AWS_REGION%"=="" set AWS_REGION=ap-southeast-1
set /p S3_BUCKET="Nhập S3 Bucket Name: "

echo.
echo Bước 4: Tạo file .env
echo ---------------------
(
echo # Database Configuration
echo MSSQL_HOST=%MSSQL_HOST%
echo MSSQL_USER=%MSSQL_USER%
echo MSSQL_PASS=%MSSQL_PASS%
echo MSSQL_DATA=%MSSQL_DATA%
echo.
echo # Slack Configuration
echo SLACK_BOT_TOKEN=%SLACK_BOT_TOKEN%
echo CHANNEL_ID=%CHANNEL_ID%
echo CHANNEL_ID_KSL=%CHANNEL_ID_KSL%
echo.
echo # AWS Configuration
echo AWS_REGION=%AWS_REGION%
echo S3_BUCKET=%S3_BUCKET%
echo PRESIGNED_URL_EXPIRY=259200
) > .env

echo ✅ File .env đã được tạo
echo.
echo Bước 5: Chạy Face Recognition
echo ------------------------------
echo Khởi động FaceRecognitionDualCamera.exe...
echo.
echo 💡 Tính năng chính:
echo    - Camera 0: Face detection, zoom, red box
echo    - Camera 1: Hiển thị video HD 1280x720
echo    - Layout: 2 camera xếp theo chiều ngang
echo    - Chế độ: Chấm công / Cân sản lượng
echo    - Gửi ảnh lên Slack khi nhận diện
echo.
pause
