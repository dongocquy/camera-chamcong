# Face Recognition Web Service Launcher
Write-Host "========================================" -ForegroundColor Green
Write-Host "   Face Recognition Web Service" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""

Write-Host "Setting environment variables..." -ForegroundColor Yellow
$env:MSSQL_HOST = "115.74.202.60"
$env:MSSQL_USER = "sa"
$env:MSSQL_PASS = "BingoEXV@@21042024"
$env:MSSQL_DATA = "BingoEXV_new3"
$env:AWS_REGION = "ap-southeast-1"
$env:S3_BUCKET = "bingo-chamcong-nhandien-guongmat"
$env:PRESIGNED_URL_EXPIRY = "259200"

Write-Host ""
Write-Host "Starting web service..." -ForegroundColor Yellow
Write-Host "Web service will be available at: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the service" -ForegroundColor Cyan
Write-Host ""

# Chạy web service
.\FaceRecogWebService.exe

Write-Host ""
Write-Host "Press any key to exit..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown") 