#!/usr/bin/env python3
"""
Script debug để kiểm tra việc đọc file .env
"""

import os
import sys

def debug_env_loading():
    """Debug việc load file .env"""
    print("🔍 Debug Environment Loading")
    print("=" * 50)
    
    # 1. Kiểm tra thư mục hiện tại
    print(f"📁 Thư mục hiện tại: {os.getcwd()}")
    
    # 2. Kiểm tra thư mục chứa script/exe
    if getattr(sys, 'frozen', False):
        print(f"📁 Thư mục chứa exe: {os.path.dirname(sys.executable)}")
        script_dir = os.path.dirname(sys.executable)
    else:
        print(f"📁 Thư mục chứa script: {os.path.dirname(os.path.abspath(__file__))}")
        script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 3. Tìm file .env
    possible_env_paths = [
        os.path.join(os.getcwd(), '.env'),
        os.path.join(script_dir, '.env'),
        os.path.join(os.path.dirname(script_dir), '.env'),
        '.env'
    ]
    
    print("\n🔍 Tìm kiếm file .env:")
    env_found = False
    for i, env_path in enumerate(possible_env_paths, 1):
        exists = os.path.exists(env_path)
        print(f"  {i}. {env_path} - {'✅ Tìm thấy' if exists else '❌ Không tìm thấy'}")
        if exists:
            env_found = True
            print(f"     📄 Kích thước: {os.path.getsize(env_path)} bytes")
            
            # Đọc nội dung file
            try:
                with open(env_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                print(f"     📝 Nội dung:")
                for line in content.split('\n'):
                    if line.strip() and not line.strip().startswith('#'):
                        if 'PASS' in line:
                            print(f"       {line.split('=')[0]}=***")
                        else:
                            print(f"       {line}")
            except Exception as e:
                print(f"     ❌ Lỗi đọc file: {e}")
    
    # 4. Kiểm tra environment variables
    print("\n🔍 Environment Variables:")
    env_vars = ['MSSQL_HOST', 'MSSQL_USER', 'MSSQL_PASS', 'MSSQL_DATA']
    for var in env_vars:
        value = os.getenv(var)
        if value:
            if 'PASS' in var:
                print(f"  {var}=***")
            else:
                print(f"  {var}={value}")
        else:
            print(f"  {var}=❌ Không có")
    
    # 5. Test decouple
    print("\n🔍 Test python-decouple:")
    try:
        from decouple import config
        print("  ✅ python-decouple đã được import")
        
        # Test đọc từ file .env nếu tìm thấy
        if env_found:
            for var in env_vars:
                try:
                    value = config(var, default="")
                    if value:
                        if 'PASS' in var:
                            print(f"  {var}=*** (từ .env)")
                        else:
                            print(f"  {var}={value} (từ .env)")
                    else:
                        print(f"  {var}=❌ Không có trong .env")
                except Exception as e:
                    print(f"  {var}=❌ Lỗi: {e}")
        else:
            print("  ⚠️ Không có file .env để test")
            
    except ImportError:
        print("  ❌ python-decouple chưa được cài đặt")
    except Exception as e:
        print(f"  ❌ Lỗi: {e}")
    
    # 6. Kết luận
    print("\n📋 Kết luận:")
    if env_found:
        print("  ✅ File .env đã được tìm thấy")
        print("  📝 Kiểm tra nội dung file .env ở trên")
    else:
        print("  ❌ Không tìm thấy file .env")
        print("  💡 Tạo file .env trong cùng thư mục với exe")
    
    if any(os.getenv(var) for var in env_vars):
        print("  ✅ Có environment variables từ hệ thống")
    else:
        print("  ⚠️ Không có environment variables từ hệ thống")

def create_sample_env():
    """Tạo file .env mẫu"""
    sample_content = """# SQL Server Configuration
MSSQL_HOST=your_sql_server_host
MSSQL_USER=your_sql_server_username
MSSQL_PASS=your_sql_server_password
MSSQL_DATA=your_database_name

# Optional AWS Configuration
AWS_REGION=ap-southeast-1
S3_BUCKET=your_s3_bucket_name
PRESIGNED_URL_EXPIRY=259200
"""
    
    env_path = os.path.join(os.getcwd(), '.env')
    if not os.path.exists(env_path):
        with open(env_path, 'w', encoding='utf-8') as f:
            f.write(sample_content)
        print(f"✅ Đã tạo file .env mẫu tại: {env_path}")
        print("📝 Vui lòng cập nhật thông tin database trong file .env")
    else:
        print(f"⚠️ File .env đã tồn tại tại: {env_path}")

def main():
    """Hàm chính"""
    print("🚀 Debug Environment Configuration")
    print("=" * 50)
    
    # Debug environment loading
    debug_env_loading()
    
    print("\n" + "=" * 50)
    
    # Hỏi người dùng có muốn tạo file .env mẫu không
    response = input("\nBạn có muốn tạo file .env mẫu không? (y/n): ")
    if response.lower() in ['y', 'yes', 'có']:
        create_sample_env()
    
    input("\nNhấn Enter để thoát...")

if __name__ == "__main__":
    main() 