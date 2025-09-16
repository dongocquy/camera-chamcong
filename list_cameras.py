import cv2
import sys

def list_available_cameras():
    """Liệt kê tất cả camera có sẵn"""
    print("🔍 Đang kiểm tra camera có sẵn...")
    print("=" * 50)
    
    available_cameras = []
    max_cameras_to_check = 10  # Kiểm tra tối đa 10 camera
    
    for i in range(max_cameras_to_check):
        print(f"📹 Đang kiểm tra camera {i}...")
        
        # Thử mở camera với DirectShow backend
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        
        if cap.isOpened():
            # Đọc một frame để kiểm tra camera có hoạt động không
            ret, frame = cap.read()
            if ret and frame is not None:
                height, width = frame.shape[:2]
                print(f"✅ Camera {i}: Hoạt động - Độ phân giải: {width}x{height}")
                available_cameras.append({
                    'index': i,
                    'width': width,
                    'height': height,
                    'cap': cap
                })
            else:
                print(f"❌ Camera {i}: Không thể đọc frame")
                cap.release()
        else:
            print(f"❌ Camera {i}: Không thể mở")
    
    print("=" * 50)
    print(f"📊 Tổng số camera hoạt động: {len(available_cameras)}")
    
    if available_cameras:
        print("\n📋 Danh sách camera có sẵn:")
        for camera in available_cameras:
            print(f"   Camera {camera['index']}: {camera['width']}x{camera['height']}")
        
        # Hiển thị preview của camera đầu tiên nếu có
        if len(available_cameras) > 0:
            print(f"\n🎥 Hiển thị preview camera {available_cameras[0]['index']} (Nhấn 'q' để thoát)")
            show_camera_preview(available_cameras[0]['cap'], available_cameras[0]['index'])
    else:
        print("❌ Không tìm thấy camera nào hoạt động!")
    
    # Giải phóng tất cả camera
    for camera in available_cameras:
        camera['cap'].release()
    
    cv2.destroyAllWindows()

def show_camera_preview(cap, camera_index):
    """Hiển thị preview của camera"""
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print(f"❌ Không thể đọc frame từ camera {camera_index}")
                break
            
            # Hiển thị thông tin camera trên frame
            cv2.putText(frame, f"Camera {camera_index}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Hiển thị độ phân giải
            height, width = frame.shape[:2]
            cv2.putText(frame, f"{width}x{height}", (10, 70), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Hiển thị hướng dẫn
            cv2.putText(frame, "Press 'q' to quit", (10, height - 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.imshow(f'Camera {camera_index} Preview', frame)
            
            # Nhấn 'q' để thoát
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
    except KeyboardInterrupt:
        print("\n⏹️ Dừng preview...")
    except Exception as e:
        print(f"❌ Lỗi hiển thị preview: {e}")

def test_camera_settings():
    """Test các cài đặt camera khác nhau"""
    print("\n🔧 Test cài đặt camera...")
    print("=" * 50)
    
    # Test với camera 0
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if cap.isOpened():
        print("✅ Camera 0 có thể mở")
        
        # Test các độ phân giải khác nhau
        resolutions = [
            (640, 480),
            (1280, 720),
            (1920, 1080),
            (800, 600),
            (1024, 768)
        ]
        
        for width, height in resolutions:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            
            actual_width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            actual_height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            
            print(f"   Yêu cầu: {width}x{height} -> Thực tế: {actual_width:.0f}x{actual_height:.0f}")
        
        cap.release()
    else:
        print("❌ Không thể mở camera 0")

if __name__ == "__main__":
    print("🎥 Camera Detection Tool")
    print("=" * 50)
    
    try:
        list_available_cameras()
        test_camera_settings()
        
        print("\n✅ Hoàn thành kiểm tra camera!")
        print("\n💡 Gợi ý:")
        print("   - Nếu có 2 camera, sử dụng index 0 và 1")
        print("   - Nếu chỉ có 1 camera, chỉ sử dụng index 0")
        print("   - Kiểm tra kết nối USB nếu không thấy camera")
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        sys.exit(1) 