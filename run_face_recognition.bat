@echo off
echo ========================================
echo    Face Recognition Dual Camera
echo ========================================
echo.

echo 🚀 Khởi động hệ thống nhận diện khuôn mặt...
echo.

echo 📹 Camera 0: Face detection, zoom, red box
echo 📹 Camera 1: Hiển thị video HD 1280x720
echo 📐 Layout: 2 camera xếp theo chiều ngang
echo 🎯 Chế độ: Chấm công / Cân sản lượng
echo 📸 Gửi ảnh lên Slack khi nhận diện
echo.

if exist ".env" (
    echo ✅ File .env đã được cấu hình
) else (
    echo ⚠️ File .env chưa được tạo
    echo 💡 Chạy setup_face_recognition.bat để cấu hình
    pause
    exit /b 1
)

echo.
echo 🔄 Đang khởi động FaceRecognitionDualCamera.exe...
echo.

FaceRecognitionDualCamera.exe

echo.
echo 👋 Đã thoát chương trình
pause
