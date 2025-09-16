@echo off
echo ========================================
echo    Tao file .env tu env_example.txt
echo ========================================

if exist .env (
    echo File .env da ton tai!
    echo Ban co muon ghi de khong? (y/n)
    set /p choice=
    if /i "%choice%"=="y" (
        echo Ghi de file .env...
    ) else (
        echo Huy tao file .env
        pause
        exit /b
    )
)

if exist env_example.txt (
    copy env_example.txt .env
    echo.
    echo ========================================
    echo    Da tao file .env thanh cong!
    echo ========================================
    echo.
    echo Vui long cap nhat thong tin thuc te trong file .env:
    echo - SLACK_BOT_TOKEN: Token Slack Bot thuc te
    echo - CHANNEL_ID: Channel ID Slack thuc te  
    echo - CHANNEL_ID_KSL: Channel ID KSL thuc te
    echo - COGNITO_USER_POOL_ID: User Pool ID thuc te
    echo - COGNITO_CLIENT_ID: Client ID thuc te
    echo.
    echo Sau do chay: python test_env_config.py
    echo.
) else (
    echo.
    echo ========================================
    echo    LOI: Khong tim thay env_example.txt
    echo ========================================
    echo.
    echo Vui long tao file env_example.txt truoc
)

pause 