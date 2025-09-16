# RTSP Camera Test Script

Script độc lập để test kết nối camera RTSP với thông tin:
- **Username**: admin
- **Password**: SVQKDV  
- **IP**: 192.168.157.54
- **Channel**: ch1main
- **URL**: `rtsp://admin:SVQKDV@192.168.157.54:554/ch1main`

## 📁 Files được tạo

1. **`test_rtsp_camera.py`** - Script Python chính
2. **`test_rtsp_camera.bat`** - File batch để chạy trên Windows
3. **`test_rtsp_camera.ps1`** - Script PowerShell với nhiều tùy chọn
4. **`RTSP_CAMERA_TEST_README.md`** - File hướng dẫn này

## 🚀 Cách sử dụng

### Phương pháp 1: Chạy trực tiếp Python
```bash
# Test đầy đủ với video
python test_rtsp_camera.py

# Chỉ test kết nối
python test_rtsp_camera.py --connection-only
```

### Phương pháp 2: Sử dụng file batch (Windows)
```bash
# Double-click file hoặc chạy trong cmd
test_rtsp_camera.bat
```

### Phương pháp 3: Sử dụng PowerShell (Windows)
```powershell
# Test đầy đủ với video
.\test_rtsp_camera.ps1

# Chỉ test kết nối
.\test_rtsp_camera.ps1 -ConnectionOnly

# Hiển thị trợ giúp
.\test_rtsp_camera.ps1 -Help
```

## 🎯 Tính năng

### Test đầy đủ (`test_rtsp_camera()`)
- ✅ Kết nối đến camera RTSP
- 📊 Hiển thị thông tin kết nối
- 🎥 Hiển thị video real-time
- 📸 Lưu ảnh (nhấn 's')
- 📈 Thống kê FPS và performance
- 🔧 Xử lý lỗi và timeout

### Test kết nối (`test_rtsp_connection_only()`)
- 🔗 Kiểm tra kết nối nhanh
- 📐 Lấy thông tin frame size
- ⚡ Không hiển thị video (nhanh hơn)

## 🎮 Điều khiển

Khi chạy test đầy đủ:
- **`q`** - Thoát chương trình
- **`s`** - Lưu ảnh hiện tại
- **`Ctrl+C`** - Dừng chương trình

## 🔧 Cấu hình

### Thay đổi thông tin camera
Chỉnh sửa trong file `test_rtsp_camera.py`:

```python
# Thông tin camera RTSP
username = "admin"
password = "SVQKDV"
ip_address = "192.168.157.54"  # Thay đổi IP nếu cần
channel = "ch1main"            # Thay đổi channel nếu cần
```

### Các tham số RTSP
```python
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Giảm buffer để giảm độ trễ
cap.set(cv2.CAP_PROP_FPS, 25)        # Thiết lập FPS
```

## 🐛 Troubleshooting

### Lỗi kết nối
1. **Kiểm tra IP**: Đảm bảo IP `192.168.157.54` đúng
2. **Kiểm tra mạng**: Ping đến IP camera
3. **Kiểm tra credentials**: Username/password có đúng không
4. **Kiểm tra RTSP**: Camera có bật RTSP không
5. **Kiểm tra port**: Port 554 có mở không

### Lỗi OpenCV
```bash
# Cài đặt OpenCV
pip install opencv-python

# Hoặc với conda
conda install opencv
```

### Lỗi NumPy
```bash
# Cài đặt NumPy
pip install numpy
```

## 📊 Output mẫu

```
🚀 RTSP Camera Test Script
==================================================
🔗 Đang kết nối đến camera RTSP...
📡 URL: rtsp://admin:SVQKDV@192.168.157.54:554/ch1main
👤 Username: admin
🔑 Password: SVQKDV
🌐 IP: 192.168.157.54
📺 Channel: ch1main
--------------------------------------------------
✅ Kết nối thành công!
📐 Độ phân giải: 1920x1080
🎬 FPS: 25.0
--------------------------------------------------
🎥 Bắt đầu hiển thị video...
💡 Nhấn 'q' để thoát, 's' để lưu ảnh
📊 FPS thực tế: 24.85
```

## 🔗 Tích hợp với dự án chính

Sau khi test thành công, bạn có thể tích hợp vào dự án chính bằng cách:

1. Thay đổi `CAMERA_INDEX` trong `config.py` thành URL RTSP
2. Hoặc tạo một class RTSP camera riêng trong `video_thread.py`

## 📝 Ghi chú

- Script này độc lập với dự án chính
- Có thể chạy song song với ứng dụng face recognition
- Tự động cài đặt dependencies nếu thiếu
- Hỗ trợ cả Windows và Linux 