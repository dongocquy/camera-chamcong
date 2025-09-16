# RTSP Camera Test Script - PowerShell Version
param(
    [switch]$ConnectionOnly,
    [switch]$Help
)

if ($Help) {
    Write-Host "RTSP Camera Test Script" -ForegroundColor Green
    Write-Host "========================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Usage:" -ForegroundColor Yellow
    Write-Host "  .\test_rtsp_camera.ps1                    # Chạy test đầy đủ với video"
    Write-Host "  .\test_rtsp_camera.ps1 -ConnectionOnly    # Chỉ test kết nối"
    Write-Host "  .\test_rtsp_camera.ps1 -Help              # Hiển thị trợ giúp"
    Write-Host ""
    Write-Host "Camera Info:" -ForegroundColor Yellow
    Write-Host "  URL: rtsp://admin:SVQKDV@192.168.157.54:554/ch1main"
    Write-Host "  Username: admin"
    Write-Host "  Password: SVQKDV"
    Write-Host "  IP: 192.168.157.54"
    Write-Host "  Channel: ch1main"
    exit
}

Write-Host "🚀 RTSP Camera Test Script (PowerShell)" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
Write-Host ""

# Kiểm tra Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found! Please install Python first." -ForegroundColor Red
    exit 1
}

# Kiểm tra OpenCV
try {
    python -c "import cv2; print(f'OpenCV version: {cv2.__version__}')" 2>$null
    Write-Host "✅ OpenCV found" -ForegroundColor Green
} catch {
    Write-Host "❌ OpenCV not found! Installing..." -ForegroundColor Yellow
    pip install opencv-python
}

# Kiểm tra NumPy
try {
    python -c "import numpy; print(f'NumPy version: {numpy.__version__}')" 2>$null
    Write-Host "✅ NumPy found" -ForegroundColor Green
} catch {
    Write-Host "❌ NumPy not found! Installing..." -ForegroundColor Yellow
    pip install numpy
}

Write-Host ""

# Chạy script Python
if ($ConnectionOnly) {
    Write-Host "🔗 Testing connection only..." -ForegroundColor Yellow
    python test_rtsp_camera.py --connection-only
} else {
    Write-Host "🎥 Running full camera test..." -ForegroundColor Yellow
    python test_rtsp_camera.py
}

Write-Host ""
Write-Host "✅ Script completed!" -ForegroundColor Green 