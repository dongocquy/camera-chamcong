import cv2
import numpy as np
import time
import sys
import os

# Thêm thư mục cha vào path để import các module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_rtsp_camera():
    """Test kết nối camera RTSP"""
    
    # Thông tin camera RTSP
    username = "admin"
    password = "SVQKDV"
    ip_address = "192.168.1.57"  # Sửa từ 554 thành 54 (port 554 là port mặc định cho RTSP)
    channel = "ch1/main"
    
    # Tạo URL RTSP
    rtsp_url = f"rtsp://{username}:{password}@{ip_address}:554/{channel}"
    
    print(f"🔗 Đang kết nối đến camera RTSP...")
    print(f"📡 URL: {rtsp_url}")
    print(f"👤 Username: {username}")
    print(f"🔑 Password: {password}")
    print(f"🌐 IP: {ip_address}")
    print(f"📺 Channel: {channel}")
    print("-" * 50)
    
    # Khởi tạo VideoCapture với RTSP
    cap = cv2.VideoCapture(rtsp_url)
    
    # Thiết lập các tham số cho RTSP
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Giảm buffer để giảm độ trễ
    cap.set(cv2.CAP_PROP_FPS, 25)  # Thiết lập FPS
    
    # Kiểm tra kết nối
    if not cap.isOpened():
        print("❌ Không thể kết nối đến camera RTSP!")
        print("🔍 Kiểm tra:")
        print("   - Địa chỉ IP có đúng không?")
        print("   - Username/Password có đúng không?")
        print("   - Camera có bật RTSP không?")
        print("   - Mạng có thông không?")
        return False
    
    print("✅ Kết nối thành công!")
    
    # Lấy thông tin camera
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"📐 Độ phân giải: {width}x{height}")
    print(f"🎬 FPS: {fps}")
    print("-" * 50)
    
    # Đọc và hiển thị video
    frame_count = 0
    start_time = time.time()
    
    print("🎥 Bắt đầu hiển thị video...")
    print("💡 Nhấn 'q' để thoát, 's' để lưu ảnh")
    
    try:
        while True:
            ret, frame = cap.read()
            
            if not ret:
                print("❌ Không đọc được frame từ camera")
                break
            
            frame_count += 1
            
            # Tính FPS thực tế
            if frame_count % 30 == 0:
                elapsed_time = time.time() - start_time
                actual_fps = frame_count / elapsed_time
                print(f"📊 FPS thực tế: {actual_fps:.2f}")
            
            # Hiển thị thông tin trên frame
            info_text = f"RTSP Camera - Frame: {frame_count}"
            cv2.putText(frame, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Hiển thị frame
            cv2.imshow('RTSP Camera Test', frame)
            
            # Xử lý phím nhấn
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("👋 Thoát chương trình...")
                break
            elif key == ord('s'):
                # Lưu ảnh
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                filename = f"rtsp_capture_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                print(f"📸 Đã lưu ảnh: {filename}")
    
    except KeyboardInterrupt:
        print("\n👋 Dừng chương trình bởi người dùng...")
    
    finally:
        # Dọn dẹp
        cap.release()
        cv2.destroyAllWindows()
        
        # Thống kê
        elapsed_time = time.time() - start_time
        if elapsed_time > 0:
            avg_fps = frame_count / elapsed_time
            print(f"\n📈 Thống kê:")
            print(f"   - Tổng số frame: {frame_count}")
            print(f"   - Thời gian chạy: {elapsed_time:.2f} giây")
            print(f"   - FPS trung bình: {avg_fps:.2f}")
        
        print("✅ Test hoàn thành!")

def test_rtsp_connection_only():
    """Chỉ test kết nối mà không hiển thị video"""
    
    username = "admin"
    password = "SVQKDV"
    ip_address = "192.168.1.57"
    channel = "ch1/main"
    
    rtsp_url = f"rtsp://{username}:{password}@{ip_address}:554/{channel}"
    
    print(f"🔗 Testing connection to: {rtsp_url}")
    
    cap = cv2.VideoCapture(rtsp_url)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    if not cap.isOpened():
        print("❌ Connection failed!")
        return False
    
    # Thử đọc một frame
    ret, frame = cap.read()
    if ret:
        print("✅ Connection successful!")
        print(f"📐 Frame size: {frame.shape}")
        cap.release()
        return True
    else:
        print("❌ Connection successful but cannot read frame!")
        cap.release()
        return False

if __name__ == "__main__":
    print("🚀 RTSP Camera Test Script")
    print("=" * 50)
    
    # Kiểm tra tham số dòng lệnh
    if len(sys.argv) > 1 and sys.argv[1] == "--connection-only":
        test_rtsp_connection_only()
    else:
        test_rtsp_camera() 