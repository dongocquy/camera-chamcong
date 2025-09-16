import cv2
import numpy as np
import time
import sys
import os

# Thêm thư mục cha vào path để import các module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_dual_camera():
    """Test dual camera với các tùy chọn khác nhau"""
    print("🎥 Test Dual Camera System")
    print("=" * 50)
    
    # Kiểm tra camera có sẵn
    cameras = []
    for i in range(2):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                cameras.append((i, cap))
                print(f"✅ Camera {i}: Hoạt động")
            else:
                cap.release()
                print(f"❌ Camera {i}: Không thể đọc frame")
        else:
            print(f"❌ Camera {i}: Không thể mở")
    
    if len(cameras) < 2:
        print(f"⚠️ Chỉ tìm thấy {len(cameras)} camera. Cần ít nhất 2 camera để test.")
        return
    
    print(f"\n📹 Bắt đầu test với {len(cameras)} camera...")
    print("💡 Camera 0: Đầy đủ tính năng (face detection, zoom, red box)")
    print("💡 Camera 1: Chỉ hiển thị video")
    print("💡 Nhấn 'q' để thoát")
    
    try:
        while True:
            frames = []
            
            # Đọc frame từ cả 2 camera
            for i, cap in cameras:
                ret, frame = cap.read()
                if ret:
                    # Thêm index camera vào góc cao bên phải
                    cv2.putText(frame, f"Cam {i}", (frame.shape[1] - 120, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    
                    # Camera 0: Áp dụng zoom và vẽ ô vuông đỏ
                    if i == 0:
                        # Áp dụng zoom đơn giản
                        h, w = frame.shape[:2]
                        center_x, center_y = w // 2, h // 2
                        zoom_factor = 1.5
                        new_w = int(w / zoom_factor)
                        new_h = int(h / zoom_factor)
                        x1 = center_x - new_w // 2
                        y1 = center_y - new_h // 2
                        x2 = center_x + new_w // 2
                        y2 = center_y + new_h // 2
                        frame = frame[y1:y2, x1:x2]
                        frame = cv2.resize(frame, (w, h))
                        
                        # Vẽ ô vuông đỏ
                        cv2.rectangle(frame, (w//2-75, 40), (w//2+75, 190), (0, 0, 255), 2)
                        
                        # Thêm text "Face Detection ON"
                        cv2.putText(frame, "Face Detection ON", (10, frame.shape[0] - 20), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    
                    # Camera 1: Không zoom, không ô vuông
                    else:
                        # Thêm text "Face Detection OFF"
                        cv2.putText(frame, "Face Detection OFF", (10, frame.shape[0] - 20), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
                    
                    frames.append(frame)
                else:
                    # Tạo frame đen nếu không đọc được
                    black_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                    cv2.putText(black_frame, f"Camera {i} Error", (200, 240), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                    frames.append(black_frame)
            
            # Hiển thị cả 2 frame cạnh nhau
            if len(frames) == 2:
                combined_frame = np.hstack(frames)
                cv2.imshow('Dual Camera Test', combined_frame)
            
            # Nhấn 'q' để thoát
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
    except KeyboardInterrupt:
        print("\n⏹️ Dừng test...")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
    finally:
        # Giải phóng camera
        for i, cap in cameras:
            cap.release()
        cv2.destroyAllWindows()
        print("✅ Đã giải phóng camera")

if __name__ == "__main__":
    test_dual_camera() 