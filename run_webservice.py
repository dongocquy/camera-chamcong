#!/usr/bin/env python3
"""
Script chính để chạy web service
"""

import os
import sys
import logging
from web_server import app

def setup_logging():
    """Thiết lập logging"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('webservice.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def check_environment():
    """Kiểm tra environment variables"""
    required_vars = ['MSSQL_HOST', 'MSSQL_USER', 'MSSQL_PASS', 'MSSQL_DATA']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print("❌ Thiếu các biến môi trường sau:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\n📝 Vui lòng tạo file .env với nội dung:")
        print("MSSQL_HOST=your_sql_server_host")
        print("MSSQL_USER=your_sql_server_username")
        print("MSSQL_PASS=your_sql_server_password")
        print("MSSQL_DATA=your_database_name")
        return False
    
    print("✅ Tất cả biến môi trường đã được cấu hình")
    return True

def main():
    """Hàm chính"""
    print("🚀 Khởi động Web Service...")
    print("=" * 50)
    
    # Thiết lập logging
    setup_logging()
    
    # Kiểm tra environment
    if not check_environment():
        input("\nNhấn Enter để thoát...")
        return
    
    try:
        print("🌐 Web service đang chạy tại: http://localhost:5000")
        print("📊 Dashboard: http://localhost:5000")
        print("🔍 API Endpoints:")
        print("   - GET /api/search - Tìm kiếm dữ liệu")
        print("   - GET /api/stats - Thống kê")
        print("   - GET /api/search_humans - Tìm kiếm nhân viên")
        print("\n⏹️  Nhấn Ctrl+C để dừng server")
        print("=" * 50)
        
        # Chạy Flask app
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=False,
            threaded=True
        )
        
    except KeyboardInterrupt:
        print("\n\n🛑 Đang dừng web service...")
        logging.info("Web service đã được dừng bởi người dùng")
    except Exception as e:
        print(f"\n❌ Lỗi: {e}")
        logging.error(f"Lỗi khởi động web service: {e}")
        input("\nNhấn Enter để thoát...")

if __name__ == "__main__":
    main() 