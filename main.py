import mediapipe as mp
import sys
import logging
import time
from PyQt5.QtWidgets import QApplication

from config import print_config_status
from main_window import MainWindow
from audio_service import play_startup_greeting

def main():
    """Hàm chính khởi chạy ứng dụng"""
    # Thiết lập console logging
    from config import setup_console_logging
    setup_console_logging()
    
    # In trạng thái cấu hình
    print_config_status()
    
    # Khởi tạo ứng dụng PyQt
    app = QApplication(sys.argv)
    
    try:
        # Tạo và hiển thị cửa sổ chính
        window = MainWindow()
        window.show()
        
        print(f"✅ Ứng dụng đã khởi động thành công!")
        print(f"🖥️  GUI: Cửa sổ PyQt5")
        print(f"📊 Database: Đã kết nối")
        print(f"🪣 S3: Đã cấu hình")
        
        # Phát lời chào khởi động
        play_startup_greeting()
        
        # Chạy ứng dụng
        sys.exit(app.exec_())
    except Exception as e:
        logging.error(f"Lỗi khởi chạy ứng dụng: {e}")
        print(f"❌ Lỗi khởi chạy ứng dụng: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main() 