import cv2
import numpy as np
import time
import os
import uuid

def check_camera_1_status():
    """Kiểm tra trạng thái camera index 1"""
    print("🔍 Kiểm tra trạng thái Camera Index 1")
    print("=" * 50)
    
    # Kiểm tra camera có sẵn không
    cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("❌ Camera index 1 không thể mở")
        print("💡 Có thể do:")
        print("   - Camera không được kết nối")
        print("   - Camera đang được sử dụng bởi ứng dụng khác")
        print("   - Driver camera có vấn đề")
        return False
    
    print("✅ Camera index 1 có thể mở")
    
    # Thiết lập độ phân giải
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    # Đợi camera khởi tạo
    time.sleep(1)
    
    # Thử đọc frame
    ret, frame = cap.read()
    
    if not ret or frame is None:
        print("❌ Không thể đọc frame từ camera index 1")
        cap.release()
        return False
    
    print(f"✅ Đọc frame thành công: {frame.shape}")
    
    # Kiểm tra frame có bị đen không
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    brightness = float(np.mean(gray))
    print(f"💡 Độ sáng trung bình: {brightness:.2f}")
    
    if brightness < 10:
        print("⚠️ Frame bị tối (có thể camera bị che hoặc không có ánh sáng)")
    elif brightness > 240:
        print("⚠️ Frame bị sáng quá (có thể camera bị lỗi)")
    else:
        print("✅ Độ sáng bình thường")
    
    cap.release()
    return True

def fix_camera_1_issues():
    """Sửa các vấn đề thường gặp với camera index 1"""
    print("\n🔧 Sửa vấn đề Camera Index 1")
    print("=" * 50)
    
    # Thử các độ phân giải khác nhau
    resolutions = [
        (640, 480),
        (800, 600),
        (1280, 720),
        (1920, 1080)
    ]
    
    for width, height in resolutions:
        print(f"📐 Thử độ phân giải {width}x{height}...")
        
        cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)
        if not cap.isOpened():
            print(f"❌ Không thể mở camera với {width}x{height}")
            continue
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        # Đợi camera khởi tạo
        time.sleep(0.5)
        
        actual_width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        actual_height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        
        print(f"   Thực tế: {actual_width:.0f}x{actual_height:.0f}")
        
        # Thử đọc frame
        ret, frame = cap.read()
        if ret and frame is not None:
            print(f"   ✅ Hoạt động tốt")
            
            # Kiểm tra độ sáng
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = float(np.mean(gray))
            print(f"   💡 Độ sáng: {brightness:.2f}")
            
            if 10 <= brightness <= 240:
                print(f"   🎯 Độ phân giải {width}x{height} hoạt động tốt!")
                cap.release()
                return width, height
        else:
            print(f"   ❌ Không đọc được frame")
        
        cap.release()
    
    print("❌ Không tìm thấy độ phân giải phù hợp")
    return None, None

def test_camera_1_capture():
    """Test chụp ảnh từ camera index 1"""
    print("\n📸 Test chụp ảnh Camera Index 1")
    print("=" * 50)
    
    # Tìm độ phân giải tốt nhất
    width, height = fix_camera_1_issues()
    
    if width is None:
        print("❌ Không thể tìm độ phân giải phù hợp")
        return False
    
    print(f"🎯 Sử dụng độ phân giải: {width}x{height}")
    
    cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    
    # Đợi camera khởi tạo
    time.sleep(1)
    
    # Chụp ảnh
    ret, frame = cap.read()
    
    if ret and frame is not None:
        # Tạo thư mục
        dataset_dir = "dataset/default"
        os.makedirs(dataset_dir, exist_ok=True)
        
        # Lưu ảnh
        image_path = os.path.join(dataset_dir, f"fixed_camera1_{uuid.uuid4().hex}.jpg")
        success = cv2.imwrite(image_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
        
        if success:
            file_size = os.path.getsize(image_path) / (1024 * 1024)
            print(f"✅ Đã lưu ảnh: {image_path} ({file_size:.2f} MB)")
            
            # Kiểm tra ảnh
            img = cv2.imread(image_path)
            if img is not None:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                brightness = float(np.mean(gray))
                print(f"💡 Độ sáng ảnh: {brightness:.2f}")
                
                if brightness < 10:
                    print("⚠️ Ảnh bị tối - kiểm tra ánh sáng và camera")
                elif brightness > 240:
                    print("⚠️ Ảnh bị sáng quá - kiểm tra camera")
                else:
                    print("✅ Ảnh bình thường")
            else:
                print("❌ Không thể đọc lại ảnh")
        else:
            print("❌ Không thể lưu ảnh")
    else:
        print("❌ Không thể chụp ảnh")
    
    cap.release()
    return True

def main():
    """Hàm chính"""
    print("🎥 Camera 1 Fix Tool")
    print("=" * 50)
    
    try:
        # Kiểm tra trạng thái
        if not check_camera_1_status():
            print("\n❌ Camera index 1 có vấn đề nghiêm trọng")
            return
        
        # Sửa vấn đề
        fix_camera_1_issues()
        
        # Test chụp ảnh
        test_camera_1_capture()
        
        print("\n✅ Hoàn thành sửa lỗi camera 1!")
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")

if __name__ == "__main__":
    main()
    input("\nNhấn Enter để thoát...") 