@echo off
echo ========================================
echo    Face Recognition Web Service
echo ========================================
echo.

echo Setting environment variables...
set MSSQL_HOST=115.74.202.60
set MSSQL_USER=sa
set MSSQL_PASS=BingoEXV@@21042024
set MSSQL_DATA=BingoEXV_new3
set AWS_REGION=ap-southeast-1
set S3_BUCKET=bingo-chamcong-nhandien-guongmat
set PRESIGNED_URL_EXPIRY=259200
set COGNITO_USER_POOL_ID=ap-southeast-1_QeGYyKPto
set COGNITO_CLIENT_ID=7rjbt220344328re8fcd4ne7lb
set COGNITO_CLIENT_SECRET=ollao3funb4jnfkh2vlc79pu5ke5pe5vu4gqugs3oqif4pa8hjh
set COGNITO_DOMAIN=https://bingo.auth.ap-southeast-1.amazoncognito.com
set SECRET_KEY=29a03e6319b4a6ff4e49b2a1567be2c932417ebe9a86ed7b3c1ce43c1342fa7a
echo.
echo Starting web service...
echo Web service will be available at: http://localhost:5000
echo Press Ctrl+C to stop the service
echo.

FaceRecogWebService.exe

pause 