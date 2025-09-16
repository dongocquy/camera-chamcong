@echo off
echo 🚨 QUICK FIX FOR CLOUDFLARED EDIT LINK 404

echo 📋 Checking current web_server.py...
findstr /C:"def create_edit_link" web_server.py
if %errorlevel% neq 0 (
    echo ❌ create_edit_link function not found!
    echo 💡 Need to deploy new code
    pause
    exit /b 1
)

echo 📋 Checking route /dl/...
findstr /C:"@app.route('/dl/" web_server.py
if %errorlevel% neq 0 (
    echo ❌ /dl/ route not found!
    echo 💡 Need to deploy new code
    pause
    exit /b 1
)

echo ✅ Code looks correct
echo 💡 Try restarting web service:
echo   1. Stop current service
echo   2. Start run_webservice.bat
echo   3. Test localhost:5000/dl/[OID]

pause
