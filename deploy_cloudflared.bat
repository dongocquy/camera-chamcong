@echo off
echo 🚀 Starting cloudflared server deployment...

REM Backup current code
echo 📦 Creating backup...
if exist backup_cloudflared_old (
    rmdir /s /q backup_cloudflared_old
)
if exist web_server.py (
    mkdir backup_cloudflared_old
    copy web_server.py backup_cloudflared_old\
    copy slack_service.py backup_cloudflared_old\
    copy templates\*.html backup_cloudflared_old\
    echo ✅ Backup created
)

REM Stop web service if running
echo 🛑 Stopping web service...
taskkill /f /im python.exe /fi "WINDOWTITLE eq web_server*" 2>nul
taskkill /f /im FaceRecogWebService.exe 2>nul

REM Copy new files
echo 📋 Copying new files...
copy cloudflared_deploy\*.py .
copy cloudflared_deploy\*.txt .
copy cloudflared_deploy\*.bat .
copy cloudflared_deploy\*.ps1 .
xcopy cloudflared_deploy\templates\ templates\ /s /y
xcopy cloudflared_deploy\static\ static\ /s /y

echo ✅ Files copied successfully

REM Start web service
echo 🚀 Starting web service...
start run_webservice.bat

echo 🎉 Cloudflared deployment completed!
echo 📊 Test edit link: localhost:5000/dl/[OID]
pause
