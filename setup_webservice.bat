@echo off
echo ========================================
echo    Face Recognition Web Service Setup
echo ========================================
echo.

echo Bước 1: Cấu hình database
echo -------------------------
set /p MSSQL_HOST="Nhập SQL Server Host: "
set /p MSSQL_USER="Nhập SQL Server Username: "
set /p MSSQL_PASS="Nhập SQL Server Password: "
set /p MSSQL_DATA="Nhập Database Name: "

echo.
echo Bước 2: Tạo file .env
echo ---------------------
(
echo MSSQL_HOST=%MSSQL_HOST%
echo MSSQL_USER=%MSSQL_USER%
echo MSSQL_PASS=%MSSQL_PASS%
echo MSSQL_DATA=%MSSQL_DATA%
echo.
echo # Optional AWS Configuration
echo AWS_REGION=ap-southeast-1
echo S3_BUCKET=your_s3_bucket_name
echo PRESIGNED_URL_EXPIRY=259200
) > .env

echo ✅ File .env đã được tạo
echo.
echo Bước 3: Chạy web service
echo ------------------------
echo Khởi động FaceRecogWebService.exe...
echo.
pause
