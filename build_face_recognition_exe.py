#!/usr/bin/env python3
"""
Script tự động build exe cho Face Recognition với 2 camera
"""

import os
import sys
import subprocess
import shutil
import logging
from datetime import datetime

# Thiết lập logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('build_exe.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def log_info(message):
    """Ghi log thông tin"""
    print(f"ℹ️ {message}")
    logging.info(message)

def log_error(message):
    """Ghi log lỗi"""
    print(f"❌ {message}")
    logging.error(message)

def log_success(message):
    """Ghi log thành công"""
    print(f"✅ {message}")
    logging.info(message)

def log_warning(message):
    """Ghi log cảnh báo"""
    print(f"⚠️ {message}")
    logging.warning(message)

def check_pyinstaller():
    """Kiểm tra PyInstaller đã được cài đặt chưa"""
    try:
        import PyInstaller
        log_success("PyInstaller đã được cài đặt")
        return True
    except ImportError:
        log_error("PyInstaller chưa được cài đặt")
        return False

def install_pyinstaller():
    """Cài đặt PyInstaller"""
    log_info("Đang cài đặt PyInstaller...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        log_success("Cài đặt PyInstaller thành công")
        return True
    except subprocess.CalledProcessError as e:
        log_error(f"Lỗi cài đặt PyInstaller: {e}")
        return False

def check_required_files():
    """Kiểm tra các file cần thiết"""
    required_files = [
        'main.py',
        'main_window.py',
        'video_thread.py',
        'config.py',
        'utils.py',
        'audio_service.py',
        'slack_service.py',
        'database_service.py',
        'performance_monitor.py',
        'face_cache.py',
        'cognito_auth.py',
        'aws_services.py',
        'console_log_config.py',
        'requirements.txt',
        'requirements_modern.txt',
        'env_example.txt'
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        log_error("Thiếu các file sau:")
        for file_path in missing_files:
            log_error(f"   - {file_path}")
        return False
    
    log_success("Tất cả file cần thiết đã có")
    return True

def clean_build_dirs():
    """Dọn dẹp thư mục build cũ"""
    dirs_to_clean = ['build', 'dist', '__pycache__']
    
    for dir_name in dirs_to_clean:
        if os.path.exists(dir_name):
            log_info(f"Đang xóa thư mục {dir_name}...")
            shutil.rmtree(dir_name)

def create_spec_file():
    """Tạo file spec cho PyInstaller"""
    spec_content = '''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        # Audio files
        ('audio', 'audio'),
        ('audio_ksl', 'audio_ksl'),
        
        # Dataset structure
        ('dataset', 'dataset'),
        
        # Config files
        ('env_example.txt', '.'),
        ('requirements.txt', '.'),
        ('requirements_modern.txt', '.'),
        ('gpts_config.yaml', '.'),
        ('gpts_openapi_schema.json', '.'),
        
        # Logs directory
        ('logs', 'logs'),
        
        # Debug files
        ('debug_env.py', '.'),
        ('console_log_config.py', '.'),
    ],
    hiddenimports=[
        # PyQt5
        'PyQt5',
        'PyQt5.QtWidgets',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.sip',
        
        # OpenCV
        'cv2',
        'cv2.cv2',
        
        # Face Recognition
        'face_recognition',
        'face_recognition.face_recognition',
        'face_recognition.face_detection',
        'face_recognition.face_landmarks',
        'face_recognition.face_encodings',
        'face_recognition.compare_faces',
        'face_recognition.face_distance',
        'face_recognition.load_image_file',
        'face_recognition.face_locations',
        
        # MediaPipe
        'mediapipe',
        'mediapipe.python',
        'mediapipe.python.solutions',
        'mediapipe.python.solutions.face_detection',
        'mediapipe.python.solutions.face_mesh',
        'mediapipe.python.solutions.drawing_utils',
        'mediapipe.python.solutions.drawing_styles',
        
        # AWS
        'boto3',
        'botocore',
        'botocore.client',
        'botocore.exceptions',
        
        # Database
        'pyodbc',
        'pyodbc.Error',
        
        # Slack
        'slack_sdk',
        'slack_sdk.web',
        'slack_sdk.errors',
        
        # Other dependencies
        'numpy',
        'PIL',
        'PIL.Image',
        'PIL.ImageDraw',
        'PIL.ImageFont',
        'requests',
        'urllib3',
        'certifi',
        'charset_normalizer',
        'idna',
        'python_decouple',
        'decouple',
        'psutil',
        'threading',
        'queue',
        'time',
        'datetime',
        'logging',
        'os',
        'sys',
        'signal',
        'subprocess',
        'platform',
        'uuid',
        'json',
        'base64',
        'hashlib',
        'hmac',
        'urllib',
        'urllib.parse',
        'urllib.request',
        'ssl',
        'socket',
        'tempfile',
        'shutil',
        'glob',
        're',
        'math',
        'statistics',
        'collections',
        'functools',
        'itertools',
        'contextlib',
        'pathlib',
        'typing',
        'enum',
        'dataclasses',
        'abc',
        'weakref',
        'copy',
        'pickle',
        'struct',
        'array',
        'mmap',
        'select',
        'asyncio',
        'concurrent',
        'concurrent.futures',
        'multiprocessing',
        'multiprocessing.pool',
        'multiprocessing.managers',
        'multiprocessing.synchronize',
        'multiprocessing.heap',
        'multiprocessing.popen_fork',
        'multiprocessing.popen_forkserver',
        'multiprocessing.popen_spawn_posix',
        'multiprocessing.popen_spawn_win32',
        'multiprocessing.popen_multiprocessing',
        'multiprocessing.sharedctypes',
        'multiprocessing.managers',
        'multiprocessing.synchronize',
        'multiprocessing.heap',
        'multiprocessing.popen_fork',
        'multiprocessing.popen_forkserver',
        'multiprocessing.popen_spawn_posix',
        'multiprocessing.popen_spawn_win32',
        'multiprocessing.popen_multiprocessing',
        'multiprocessing.sharedctypes',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='FaceRecognitionDualCamera',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Hiển thị console để ghi log chi tiết
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Có thể thêm icon nếu muốn
)
'''
    
    with open('face_recognition.spec', 'w', encoding='utf-8') as f:
        f.write(spec_content)
    
    log_success("Đã tạo file face_recognition.spec")

def build_exe():
    """Build exe file"""
    log_info("Đang build exe file...")
    try:
        # Sử dụng spec file
        log_info("Chạy lệnh: python -m PyInstaller --clean face_recognition.spec")
        result = subprocess.run([
            sys.executable, "-m", "PyInstaller", 
            "--clean", 
            "face_recognition.spec"
        ], capture_output=True, text=True, encoding='utf-8')
        
        if result.returncode == 0:
            log_success("Build exe thành công!")
            log_info(f"STDOUT: {result.stdout}")
            return True
        else:
            log_error(f"Lỗi build exe: {result.stderr}")
            log_info(f"STDOUT: {result.stdout}")
            return False
    except subprocess.CalledProcessError as e:
        log_error(f"Lỗi build exe: {e}")
        return False
    except Exception as e:
        log_error(f"Lỗi không xác định: {e}")
        return False

def create_setup_script():
    """Tạo script setup cho exe"""
    setup_content = """@echo off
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
"""
    
    with open('setup_face_recognition.bat', 'w', encoding='utf-8') as f:
        f.write(setup_content)
    
    log_success("Đã tạo file setup_face_recognition.bat")

def create_run_script():
    """Tạo script chạy exe"""
    run_content = """@echo off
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
"""
    
    with open('run_face_recognition.bat', 'w', encoding='utf-8') as f:
        f.write(run_content)
    
    log_success("Đã tạo file run_face_recognition.bat")

def copy_additional_files():
    """Copy các file bổ sung vào dist"""
    log_info("Đang copy các file bổ sung...")
    try:
        # Copy thư mục logs nếu chưa có
        if os.path.exists('logs'):
            shutil.copytree('logs', 'dist/logs', dirs_exist_ok=True)
            log_success("Đã copy thư mục logs")
        
        # Copy thư mục dataset nếu chưa có
        if os.path.exists('dataset'):
            shutil.copytree('dataset', 'dist/dataset', dirs_exist_ok=True)
            log_success("Đã copy thư mục dataset")
        
        # Copy các file config
        config_files = [
            'env_example.txt',
            'requirements.txt',
            'requirements_modern.txt',
            'gpts_config.yaml',
            'gpts_openapi_schema.json'
        ]
        
        for file_name in config_files:
            if os.path.exists(file_name):
                shutil.copy2(file_name, f'dist/{file_name}')
                log_success(f"Đã copy {file_name}")
        
        return True
    except Exception as e:
        log_error(f"Lỗi copy additional files: {e}")
        return False

def create_readme():
    """Tạo file README cho exe"""
    readme_content = """# Face Recognition Dual Camera

## Mô tả
Hệ thống nhận diện khuôn mặt với 2 camera:
- **Camera 0**: Face detection, zoom, red box
- **Camera 1**: Hiển thị video HD 1280x720
- **Layout**: 2 camera xếp theo chiều ngang
- **Chế độ**: Chấm công / Cân sản lượng

## Cài đặt

### Bước 1: Cấu hình
Chạy `setup_face_recognition.bat` để cấu hình:
- Database SQL Server
- Slack Bot Token
- AWS S3 (tùy chọn)

### Bước 2: Chạy chương trình
Chạy `run_face_recognition.bat` hoặc `FaceRecognitionDualCamera.exe`

## Tính năng

### Camera 0 (Camera chính)
- ✅ Face detection với MediaPipe
- ✅ Zoom vào khuôn mặt
- ✅ Ô vuông đỏ xung quanh khuôn mặt
- ✅ Chụp ảnh Full HD khi nhận diện
- ✅ Gửi ảnh lên Slack

### Camera 1 (Camera phụ)
- ✅ Hiển thị video HD 1280x720
- ✅ Không face detection
- ✅ Chụp ảnh HD khi camera 0 nhận diện
- ✅ Gửi ảnh lên Slack cùng camera 0

### Chế độ hoạt động
- **Chấm công**: Nhận diện và ghi nhận thời gian
- **Cân sản lượng**: Nhận diện và chụp ảnh gửi Slack

### Gửi Slack
- 📸 Chụp 2 ảnh: Camera 0 + Camera 1
- 📤 Gửi 1 tin nhắn chứa cả 2 ảnh
- 💾 Lưu thông tin vào database
- 🏷️ Tên file: ksl/timestamp.jpg

## Cấu trúc thư mục
```
dist/
├── FaceRecognitionDualCamera.exe
├── setup_face_recognition.bat
├── run_face_recognition.bat
├── .env (sau khi setup)
├── audio/ (âm thanh chụp ảnh)
├── audio_ksl/ (âm thanh cân sản lượng)
├── dataset/ (dữ liệu khuôn mặt)
├── logs/ (log files)
└── [các file config khác]
```

## Yêu cầu hệ thống
- Windows 10/11
- 2 camera USB
- Kết nối internet (Slack, AWS)
- SQL Server database

## Xử lý lỗi
- Camera bị đen: Kiểm tra kết nối USB
- Không gửi Slack: Kiểm tra token và channel ID
- Lỗi database: Kiểm tra thông tin SQL Server
- Thiếu mediapipe: Cài đặt lại requirements

## Hỗ trợ
- Log files: `logs/`
- Debug: Chạy với console để xem lỗi
- Performance: Sử dụng nút "Performance Stats"
"""
    
    with open('dist/README.md', 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    log_success("Đã tạo file README.md")

def main():
    """Hàm chính"""
    log_info("🚀 Bắt đầu build exe cho Face Recognition Dual Camera")
    log_info("=" * 70)
    
    # Kiểm tra PyInstaller
    if not check_pyinstaller():
        if not install_pyinstaller():
            log_error("Không thể cài đặt PyInstaller")
            input("\nNhấn Enter để thoát...")
            return
    
    # Kiểm tra file cần thiết
    if not check_required_files():
        log_error("Thiếu file cần thiết")
        input("\nNhấn Enter để thoát...")
        return
    
    # Dọn dẹp build cũ
    clean_build_dirs()
    
    # Tạo spec file
    create_spec_file()
    
    # Build exe
    if build_exe():
        log_success("\n🎉 Build thành công!")
        log_info("📁 File exe được tạo tại: dist/FaceRecognitionDualCamera.exe")
        
        # Copy additional files
        if copy_additional_files():
            log_success("Additional files đã được copy")
        else:
            log_warning("Additional files chưa được copy đầy đủ")
        
        # Tạo script setup và run
        create_setup_script()
        create_run_script()
        
        # Tạo README
        create_readme()
        
        log_info("\n📋 Hướng dẫn sử dụng:")
        log_info("1. Copy toàn bộ thư mục 'dist' đến máy mới")
        log_info("2. Chạy 'setup_face_recognition.bat' để cấu hình")
        log_info("3. Chạy 'run_face_recognition.bat' để khởi động")
        log_info("4. Hoặc chạy trực tiếp 'FaceRecognitionDualCamera.exe'")
        log_info("5. Đảm bảo 2 camera được kết nối")
        log_info("6. Kiểm tra file .env đã được tạo đúng")
        
        log_info("\n💡 Tính năng chính:")
        log_info("   - Camera 0: Face detection, zoom, red box")
        log_info("   - Camera 1: Hiển thị video HD 1280x720")
        log_info("   - Layout: 2 camera xếp theo chiều ngang")
        log_info("   - Chế độ: Chấm công / Cân sản lượng")
        log_info("   - Gửi ảnh lên Slack khi nhận diện")
        log_info("   - Lưu thông tin vào database")
        
    else:
        log_error("\n❌ Build thất bại!")
    
    input("\nNhấn Enter để thoát...")

def test_exe():
    """Test chạy exe và ghi log lỗi"""
    log_info("🧪 Bắt đầu test chạy exe...")
    
    exe_path = "dist/FaceRecognitionDualCamera.exe"
    if not os.path.exists(exe_path):
        log_error(f"Không tìm thấy file exe: {exe_path}")
        return False
    
    log_info(f"Tìm thấy file exe: {exe_path}")
    log_info("Đang chạy exe để test...")
    
    try:
        # Chạy exe với timeout 30 giây
        result = subprocess.run([exe_path], 
                              capture_output=True, 
                              text=True, 
                              encoding='utf-8',
                              timeout=30)
        
        log_info(f"Exe đã thoát với return code: {result.returncode}")
        log_info(f"STDOUT: {result.stdout}")
        log_info(f"STDERR: {result.stderr}")
        
        if result.returncode == 0:
            log_success("Exe chạy thành công!")
            return True
        else:
            log_error("Exe chạy thất bại!")
            return False
            
    except subprocess.TimeoutExpired:
        log_warning("Exe chạy quá 30 giây, có thể đang khởi động GUI...")
        return True
    except Exception as e:
        log_error(f"Lỗi khi chạy exe: {e}")
        return False

if __name__ == "__main__":
    main()
    
    # Test chạy exe sau khi build
    log_info("\n" + "=" * 70)
    test_exe() 