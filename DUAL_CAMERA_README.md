# 🎥 Dual Camera Face Recognition System

## 📋 Tổng quan

Hệ thống đã được cập nhật để hỗ trợ **2 camera đồng thời** với các tính năng khác nhau cho từng camera.

## 🔧 Tính năng mới

### Camera 0 (Camera chính)
- ✅ **Face Detection**: Sử dụng MediaPipe để phát hiện khuôn mặt
- ✅ **Zoom**: Áp dụng zoom 1.5x vào trung tâm
- ✅ **Red Box**: Hiển thị ô vuông đỏ để định vị khuôn mặt
- ✅ **Face Recognition**: Nhận diện khuôn mặt và gửi thông báo Slack
- ✅ **Capture**: Chụp ảnh Full HD

### Camera 1 (Camera phụ)
- ✅ **Video Display**: Chỉ hiển thị video stream
- ❌ **Face Detection**: Không sử dụng MediaPipe
- ❌ **Zoom**: Không áp dụng zoom
- ❌ **Red Box**: Không hiển thị ô vuông đỏ
- ✅ **Capture**: Vẫn có thể chụp ảnh

## 🎯 Hiển thị

### Index Camera
- Mỗi camera hiển thị index ở **góc cao bên phải**
- Format: `Cam 0`, `Cam 1`

### Layout
- Camera 0: Bên trái (viền xanh)
- Camera 1: Bên phải (viền xanh lá)
- Cả 2 camera hiển thị song song

## 🚀 Cách sử dụng

### 1. Chạy chương trình chính
```bash
python main.py
```

### 2. Test dual camera
```bash
python test_dual_camera.py
# hoặc
test_dual_camera.bat
```

### 3. Kiểm tra camera có sẵn
```bash
python list_cameras.py
```

## ⚙️ Cấu hình

### VideoThread Parameters
```python
VideoThread(
    camera_index=0,                    # Index camera (0, 1, 2...)
    enable_face_detection=True,        # Bật/tắt face detection
    enable_zoom=True,                  # Bật/tắt zoom
    enable_red_box=True               # Bật/tắt ô vuông đỏ
)
```

### Ví dụ cấu hình
```python
# Camera 0: Đầy đủ tính năng
video_thread_1 = VideoThread(
    camera_index=0, 
    enable_face_detection=True, 
    enable_zoom=True, 
    enable_red_box=True
)

# Camera 1: Chỉ hiển thị video
video_thread_2 = VideoThread(
    camera_index=1, 
    enable_face_detection=False, 
    enable_zoom=False, 
    enable_red_box=False
)
```

## 🔍 Troubleshooting

### Không thấy camera
1. Kiểm tra kết nối USB
2. Chạy `python list_cameras.py` để kiểm tra
3. Đảm bảo camera không bị sử dụng bởi ứng dụng khác

### Camera bị lag
1. Giảm độ phân giải trong `config.py`
2. Tắt face detection cho camera phụ
3. Kiểm tra hiệu năng CPU

### Lỗi MediaPipe
1. Cài đặt lại MediaPipe: `pip install mediapipe`
2. Kiểm tra phiên bản Python (yêu cầu Python 3.7+)
3. Tắt face detection nếu không cần thiết

## 📝 Ghi chú

- Camera index 0 thường là camera mặc định
- Camera index 1 thường là camera USB thứ 2
- Có thể thay đổi index trong `config.py` nếu cần
- Face detection chỉ hoạt động trên camera được bật tính năng này

## 🎯 Lợi ích

1. **Hiệu năng tốt hơn**: Camera phụ không tốn tài nguyên cho face detection
2. **Linh hoạt**: Có thể cấu hình từng camera riêng biệt
3. **Quan sát tốt hơn**: 2 góc nhìn khác nhau
4. **Backup**: Nếu camera chính bị lỗi, camera phụ vẫn hoạt động

## 🔄 Cập nhật tương lai

- [ ] Hỗ trợ nhiều hơn 2 camera
- [ ] Cấu hình camera qua file config
- [ ] Recording video từ cả 2 camera
- [ ] Face detection trên cả 2 camera (tùy chọn) 