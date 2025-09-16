# Sửa lỗi FPS và Dataset - Cải thiện hiển thị và điều hướng

## Vấn đề
1. **Dataset**: Nút "Mở Dataset" mở thư mục cha thay vì thư mục dataset chính xác
2. **FPS**: Hiển thị FPS trên console gây rối mắt, cần đưa lên khung hình video
3. **Performance**: FPS cần chạy trong thread riêng để không ảnh hưởng thread chính

## Giải pháp đã thực hiện

### 1. **Sửa đường dẫn Dataset**
**File**: `main_window.py`
- **Trước**: Mở thư mục cha của dataset (`os.path.dirname(DATASET_DIR)`)
- **Sau**: Mở trực tiếp thư mục dataset (`DATASET_DIR`)
- **Kết quả**: Khi bấm "Mở Dataset" sẽ mở đúng thư mục `dataset/` chứa các thư mục con như `default/`, `24/`, etc.

### 2. **Cải thiện hiển thị FPS**
**File**: `video_thread.py`
- Thêm signal mới: `fps_signal = pyqtSignal(float)`
- Bỏ `self.status_signal.emit(f"FPS: {fps:.2f}")` khỏi console
- Thay bằng `self.fps_signal.emit(fps)` để gửi FPS qua signal riêng

**File**: `main_window.py`
- Thêm biến lưu FPS: `self.fps_1`, `self.fps_2`
- Thêm hàm cập nhật FPS: `update_fps_1()`, `update_fps_2()`
- Kết nối FPS signal: `self.video_thread_1.fps_signal.connect(self.update_fps_1)`
- Sửa hàm `convert_cv_qt()` để hiển thị FPS trực tiếp trên khung hình video

### 3. **Hiển thị FPS trên khung hình**
- FPS được hiển thị ở góc trên bên trái của mỗi khung hình video
- Format: `FPS: X.X` với màu xanh lá
- Cập nhật real-time mỗi giây
- Không ảnh hưởng đến performance của thread chính

## Cấu trúc thư mục Dataset
```
dataset/
├── default/          # Ảnh mặc định
├── 24/              # Ảnh nhân viên ID 24
├── 25/              # Ảnh nhân viên ID 25
└── ...              # Các thư mục khác
```

## Kết quả
- ✅ **Dataset**: Nút "Mở Dataset" mở đúng thư mục dataset
- ✅ **FPS Console**: Không còn hiển thị FPS trên console
- ✅ **FPS Video**: FPS hiển thị trực tiếp trên khung hình video
- ✅ **Performance**: FPS chạy trong thread riêng, không ảnh hưởng thread chính
- ✅ **Real-time**: FPS cập nhật mỗi giây với độ chính xác cao

## Lưu ý
- FPS chỉ hiển thị khi có giá trị > 0
- Mỗi camera có FPS riêng biệt
- Thông tin FPS được lưu trong biến instance của MainWindow
- Không ảnh hưởng đến các tính năng khác của ứng dụng 