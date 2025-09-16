# Sửa lỗi Debug Console - Chuyển thông tin debug lên GUI

## Vấn đề
- Các thông tin debug về việc lưu khung hình debug xuất hiện trên console với dạng: `INFO - Lưu khung hình debug: debug_frames\no_face_191571dd157749f6aaf12543393bcc0c.jpg`
- Người dùng muốn bỏ các dòng debug này khỏi console và chỉ hiển thị trên GUI

## Giải pháp đã thực hiện

### 1. Thêm cấu hình debug trong `config.py`
```python
# Cấu hình để tắt console logging cho debug frames
CONSOLE_DEBUG_ENABLED = False  # Tắt console logging cho debug frames

def debug_log(message):
    """Ghi log debug chỉ khi CONSOLE_DEBUG_ENABLED = True"""
    if CONSOLE_DEBUG_ENABLED:
        logging.info(message)
```

### 2. Sửa đổi `video_thread.py`
- Loại bỏ các dòng `logging.info()` cho debug frames
- Thêm import `debug_log` từ config
- Sử dụng `debug_log()` thay vì `logging.info()` cho các thông tin debug frames
- Giữ nguyên `self.status_signal.emit()` để hiển thị trên GUI

### 3. Các vị trí đã sửa
- **Static frame debug**: Khi khung hình không thay đổi
- **No face debug**: Khi không phát hiện khuôn mặt
- **Hang frame debug**: Khi vòng lặp bị treo

## Cách sử dụng

### Bật/tắt console debug
Để bật lại console debug (nếu cần), thay đổi trong `config.py`:
```python
CONSOLE_DEBUG_ENABLED = True  # Bật console logging cho debug frames
```

### Thông tin debug trên GUI
Tất cả thông tin debug vẫn được hiển thị trên GUI thông qua `status_log` trong cửa sổ chính.

## Kết quả
- ✅ Không còn thông tin debug frames trên console
- ✅ Thông tin debug vẫn hiển thị đầy đủ trên GUI
- ✅ Có thể dễ dàng bật/tắt console debug khi cần
- ✅ File log vẫn ghi đầy đủ thông tin (nếu cần)

## Lưu ý
- Các thông tin debug quan trọng khác (lỗi, cảnh báo) vẫn được ghi ra console
- Chỉ các thông tin debug frames được lọc
- GUI vẫn hiển thị đầy đủ thông tin để người dùng theo dõi 