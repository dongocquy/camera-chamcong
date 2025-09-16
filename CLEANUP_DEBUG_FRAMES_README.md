
# Chức năng Cleanup Debug Frames

## Mô tả
Chức năng này tự động xóa các ảnh debug cũ hơn 2 ngày trong thư mục `debug_frames/` để tiết kiệm dung lượng ổ cứng.

## Cách hoạt động
1. **Tự động chạy**: Chức năng được tích hợp vào `video_thread.py` và chạy tự động mỗi 1 giờ
2. **Xóa file cũ**: Chỉ xóa file có thời gian tạo cũ hơn 2 ngày (dựa trên `os.path.getctime()`)
3. **An toàn**: Chỉ xóa file trong thư mục `debug_frames/`, không ảnh hưởng đến file khác

## Cấu hình
- **CLEANUP_INTERVAL**: 3600 giây (1 giờ) - tần suất chạy cleanup
- **days_old**: 2 ngày - tuổi tối thiểu của file để bị xóa

## File được tạo
- `cleanup_debug_frames.py`: Module chính chứa logic cleanup
- Tích hợp vào `video_thread.py`: Chạy cleanup định kỳ
- Cấu hình trong `config.py`: Thêm CLEANUP_INTERVAL

## Test
- `test_cleanup_debug_frames.py`: Test với file giả
- `simple_test_cleanup.py`: Test đơn giản
- `real_test_cleanup.py`: Test với file thực tế

## Lưu ý
- Chức năng chỉ xóa file dựa trên thời gian tạo thực tế của file
- Không xóa file dựa trên timestamp trong tên file
- Log thông tin cleanup vào console và file log
