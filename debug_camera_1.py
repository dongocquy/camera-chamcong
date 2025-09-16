import cv2
import numpy as np
import time
import os
import uuid

def debug_camera_1():
    """Debug camera index 1 và chụp ảnh"""
    print("🔍 Debug Camera Index 1")
    print("=" * 50)
    
    # Thử mở camera index 1
    print("📹 Đang mở camera index 1...")
    cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("❌ Không thể mở camera index 1")
        return False
    
    print("✅ Camera index 1 đã được mở")
    
    # Thiết lập độ phân giải
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    actual_width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    actual_height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    print(f"📐 Độ phân giải thực tế: {actual_width:.0f}x{actual_height:.0f}")
    
    # Thử đọc frame
    print("📸 Đang thử đọc frame...")
    ret, frame = cap.read()
    
    if not ret or frame is None:
        print("❌ Không thể đọc frame từ camera index 1")
        cap.release()
        return False
    
    print(f"✅ Đọc frame thành công: {frame.shape}")
    
    # Hiển thị frame trong 5 giây
    print("🎥 Hiển thị frame trong 5 giây...")
    start_time = time.time()
    
    while time.time() - start_time < 5:
        ret, frame = cap.read()
        if ret and frame is not None:
            # Thêm thông tin debug
            cv2.putText(frame, f"Camera 1 - {frame.shape[1]}x{frame.shape[0]}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, f"Time: {time.time() - start_time:.1f}s", (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.imshow('Camera 1 Debug', frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        else:
            print("❌ Lỗi đọc frame trong vòng lặp")
            break
    
    cv2.destroyAllWindows()
    
    # Thử chụp ảnh
    print("📸 Đang thử chụp ảnh...")
    ret, frame = cap.read()
    
    if ret and frame is not None:
        # Tạo thư mục dataset nếu chưa có
        dataset_dir = "dataset/default"
        os.makedirs(dataset_dir, exist_ok=True)
        
        # Lưu ảnh
        image_path = os.path.join(dataset_dir, f"debug_camera1_{uuid.uuid4().hex}.jpg")
        success = cv2.imwrite(image_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
        
        if success:
            file_size = os.path.getsize(image_path) / (1024 * 1024)
            print(f"✅ Đã lưu ảnh debug: {image_path} ({file_size:.2f} MB)")
            
            # Kiểm tra ảnh có bị đen không
            img = cv2.imread(image_path)
            if img is not None:
                # Tính trung bình độ sáng
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                brightness = np.mean(gray)
                print(f"💡 Độ sáng trung bình: {brightness:.2f}")
                
                if brightness < 10:
                    print("⚠️ Ảnh có vẻ bị tối (độ sáng < 10)")
                elif brightness > 240:
                    print("⚠️ Ảnh có vẻ bị sáng quá (độ sáng > 240)")
                else:
                    print("✅ Độ sáng ảnh bình thường")
            else:
                print("❌ Không thể đọc lại ảnh đã lưu")
        else:
            print("❌ Không thể lưu ảnh")
    else:
        print("❌ Không thể đọc frame để chụp ảnh")
    
    # Giải phóng camera
    cap.release()
    print("✅ Đã giải phóng camera")
    
    return True

def test_camera_1_full_hd():
    """Test chụp ảnh Full HD từ camera 1"""
    print("\n🔍 Test Camera 1 Full HD")
    print("=" * 50)
    
    cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print("❌ Không thể mở camera index 1")
        return False
    
    # Thiết lập độ phân giải Full HD
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    
    actual_width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    actual_height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    print(f"📐 Độ phân giải Full HD thực tế: {actual_width:.0f}x{actual_height:.0f}")
    
    # Đọc frame Full HD
    ret, frame = cap.read()
    
    if ret and frame is not None:
        print(f"✅ Đọc frame Full HD thành công: {frame.shape}")
        
        # Lưu ảnh Full HD
        dataset_dir = "dataset/default"
        os.makedirs(dataset_dir, exist_ok=True)
        
        image_path = os.path.join(dataset_dir, f"debug_camera1_fullhd_{uuid.uuid4().hex}.jpg")
        success = cv2.imwrite(image_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
        
        if success:
            file_size = os.path.getsize(image_path) / (1024 * 1024)
            print(f"✅ Đã lưu ảnh Full HD: {image_path} ({file_size:.2f} MB)")
            
            # Kiểm tra độ sáng
            img = cv2.imread(image_path)
            if img is not None:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                brightness = np.mean(gray)
                print(f"💡 Độ sáng Full HD: {brightness:.2f}")
        else:
            print("❌ Không thể lưu ảnh Full HD")
    else:
        print("❌ Không thể đọc frame Full HD")
    
    cap.release()
    return True

if __name__ == "__main__":
    print("🎥 Camera 1 Debug Tool")
    print("=" * 50)
    
    try:
        # Test camera cơ bản
        if debug_camera_1():
            # Test Full HD
            test_camera_1_full_hd()
        
        print("\n✅ Hoàn thành debug camera 1!")
        
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    
    input("\nNhấn Enter để thoát...") 