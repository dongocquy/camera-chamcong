# 🔧 Sửa lỗi lưu trùng lặp trong chế độ Chấm công

## 🐛 Vấn đề đã phát hiện

Khi ở chế độ **Chấm công**, sau khi nhận diện gương mặt, hệ thống đã lưu **2 lần** lên database do các nguyên nhân sau:

### 1. **Lưu trùng lặp từ 2 hàm khác nhau**
- **Hàm `upload_image_to_slack`** (trong `slack_service.py`): Lưu vào bảng `BO_BangChamCong`
- **Hàm `send_dual_images_to_slack`** (trong `video_thread.py`): Trước đây chỉ lưu cho chế độ "Cân sản lượng"

### 2. **Race condition trong multi-threading**
- Khi có nhiều thread cùng xử lý nhận diện gương mặt
- Logic kiểm tra thời gian `RECOGNITION_INTERVAL = 5s` có thể bị bypass
- Có thể gọi cả 2 hàm cùng lúc

### 3. **Logic gọi hàm không rõ ràng**
- Khi có 1 camera: gọi `upload_image_to_slack`
- Khi có 2 camera: gọi `send_dual_images_to_slack` (nhưng không lưu cho chế độ Chấm công)

## ✅ Giải pháp đã thực hiện

### 1. **Sửa hàm `send_dual_images_to_slack`**
```python
# Thêm logic lưu database cho chế độ Chấm công
if mode == "Chấm công":
    # Lưu vào BO_BangChamCong cho chế độ Chấm công
    record_oid = save_cham_cong_record(...)
elif mode == "Cân sản lượng":
    # Lưu vào ThongKeSanLuong cho chế độ Cân sản lượng
    record_oid = save_thong_ke_san_luong_record(...)
```

### 2. **Thêm hàm kiểm tra trùng lặp**
```python
def check_duplicate_cham_cong(ma_nhan_vien_oid, ngay_cham_cong, time_window_minutes=2):
    """Kiểm tra xem đã có record chấm công trong khoảng thời gian gần đây chưa"""
    # Kiểm tra trong khoảng ±2 phút
    # Chỉ kiểm tra record có CreateBy = 'FaceRecognition'
```

### 3. **Cải thiện logic kiểm tra thời gian**
```python
# Đánh dấu ID này đang được xử lý NGAY LẬP TỨC
self.processing_slack_ids.add(id_name)
self.last_slack_id = id_name
self.last_slack_time[id_name] = current_time

# Sau đó mới tạo thread
slack_thread = Thread(target=self.send_slack_image, ...)
```

### 4. **Thêm kiểm tra trùng lặp trước khi lưu**
```python
# Trong cả 2 hàm upload_image_to_slack và send_dual_images_to_slack
if check_duplicate_cham_cong(ma_nhan_vien_oid, datetime.fromtimestamp(timestamp)):
    message += "\n⚠️ Đã có record chấm công trùng lặp"
    # Không lưu nữa
else:
    # Lưu bình thường
    record_oid = save_cham_cong_record(...)
```

## 📁 Files đã thay đổi

### 1. **`video_thread.py`**
- ✅ Sửa hàm `send_dual_images_to_slack` để lưu database cho chế độ Chấm công
- ✅ Cải thiện logic kiểm tra thời gian trong `send_slack_image`
- ✅ Thêm kiểm tra trùng lặp trước khi lưu

### 2. **`slack_service.py`**
- ✅ Thêm hàm `check_duplicate_cham_cong()` để kiểm tra trùng lặp
- ✅ Thêm kiểm tra trùng lặp trong `upload_image_to_slack`
- ✅ Import thêm `save_cham_cong_record` trong `send_dual_images_to_slack`

### 3. **`test_duplicate_fix.py`** (Mới)
- ✅ Script test để kiểm tra logic chống trùng lặp
- ✅ Test các trường hợp: chưa có record, có record, thời gian ngắn, thời gian dài

## 🧪 Cách test

### 1. **Chạy script test**
```bash
python test_duplicate_fix.py
```

### 2. **Test thủ công**
1. Chuyển sang chế độ "Chấm công"
2. Đứng trước camera để nhận diện
3. Kiểm tra log để xem có thông báo trùng lặp không
4. Kiểm tra database để xem chỉ có 1 record

### 3. **Kiểm tra database**
```sql
-- Kiểm tra record chấm công gần đây
SELECT TOP 10 * FROM BO_BangChamCong 
WHERE CreateBy = 'FaceRecognition' 
ORDER BY CreateAt DESC

-- Kiểm tra trùng lặp theo nhân viên và thời gian
SELECT MaNhanVien, COUNT(*) as count, 
       MIN(NgayChamCong) as first_time, 
       MAX(NgayChamCong) as last_time
FROM BO_BangChamCong 
WHERE CreateBy = 'FaceRecognition'
GROUP BY MaNhanVien
HAVING COUNT(*) > 1
```

## ⚙️ Cấu hình

### **Thời gian kiểm tra trùng lặp**
- Mặc định: **2 phút** (trước và sau thời điểm chấm công)
- Có thể thay đổi trong hàm `check_duplicate_cham_cong(time_window_minutes=2)`

### **Thời gian chờ giữa các lần nhận diện**
- Mặc định: **5 giây** (`RECOGNITION_INTERVAL = 5`)
- Có thể thay đổi trong `config.py`

## 🔍 Log messages

### **Khi phát hiện trùng lặp**
```
⚠️ Phát hiện 1 record chấm công trùng lặp trong khoảng 2 phút
⚠️ Đã có record chấm công trùng lặp
```

### **Khi lưu thành công**
```
✅ Đã lưu chấm công vào database - Oid: {record_oid}
📊 Đã lưu chấm công - Record ID: {record_oid}
```

### **Khi có lỗi**
```
❌ Lỗi kiểm tra trùng lặp chấm công: {error}
❌ Lỗi lưu chấm công: {error}
```

## 🎯 Kết quả mong đợi

Sau khi áp dụng các thay đổi:

1. ✅ **Chỉ lưu 1 record** cho mỗi lần chấm công
2. ✅ **Phát hiện và ngăn chặn** trùng lặp trong khoảng 2 phút
3. ✅ **Hoạt động đúng** cho cả 1 camera và 2 camera
4. ✅ **Log rõ ràng** khi có trùng lặp hoặc lỗi
5. ✅ **Không ảnh hưởng** đến chế độ "Cân sản lượng"

## 📝 Lưu ý

- Các thay đổi này **không ảnh hưởng** đến dữ liệu đã có
- Logic kiểm tra trùng lặp chỉ áp dụng cho record có `CreateBy = 'FaceRecognition'`
- Có thể điều chỉnh thời gian kiểm tra trùng lặp tùy theo nhu cầu
- Nên test kỹ trước khi deploy lên production 