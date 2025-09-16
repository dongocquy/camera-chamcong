@echo off
echo 🚀 Starting deployment...

REM Backup current code
echo 📦 Creating backup...
if exist backup_old (
    rmdir /s /q backup_old
)
if exist web_server.py (
    mkdir backup_old
    copy web_server.py backup_old\
    copy slack_service.py backup_old\
    copy templates\*.html backup_old\
    echo ✅ Backup created
)

REM Stop web service if running
echo 🛑 Stopping web service...
taskkill /f /im python.exe /fi "WINDOWTITLE eq web_server*" 2>nul
taskkill /f /im FaceRecogWebService.exe 2>nul

REM Copy new files
echo 📋 Copying new files...
copy deploy_package\*.py .
copy deploy_package\*.txt .
copy deploy_package\*.bat .
copy deploy_package\*.ps1 .
xcopy deploy_package\templates\ templates\ /s /y
xcopy deploy_package\static\ static\ /s /y

echo ✅ Files copied successfully

REM Start web service
echo 🚀 Starting web service...
start run_webservice.bat

echo 🎉 Deployment completed!
echo 📊 Test edit link: https://chamcong-ksl.bingoexv.com/dl/[OID]
pause
