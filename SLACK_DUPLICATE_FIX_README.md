# 🔧 Sửa lỗi Duplicate Slack và Database

## 📋 **Vấn đề đã phát hiện:**

### 1. **❌ Gửi 2 lần tin nhắn lên Slack với 1 lần nhận diện:**
- **Nguyên nhân:** Có 2 hàm gửi Slack khác nhau:
  - `upload_image_to_slack()` - gửi 1 ảnh
  - `send_dual_images_to_slack()` - gửi 2 ảnh
- **Hậu quả:** Mỗi lần nhận diện có thể gửi 2 tin nhắn Slack riêng biệt

### 2. **❌ Save to database 2 lần với 1 lần nhận diện:**
- **Nguyên nhân:** Cả 2 hàm đều có logic lưu database riêng biệt
- **Hậu quả:** Tạo 2 record database cho cùng 1 lần nhận diện

### 3. **❌ Chức năng giống nhau được viết thành nhiều hàm:**
- `upload_image_to_slack()` trong `slack_service.py`
- `send_dual_images_to_slack()` trong `video_thread.py` 
- `send_additional_image_to_slack()` trong `video_thread.py`

## ✅ **Giải pháp đã thực hiện:**

### 1. **Tạo hàm thống nhất `send_images_to_slack()`:**
```python
def send_images_to_slack(image_paths, channel_id, name, timestamp, id_name, slack_bot_token, mode):
    """Gửi 1 hoặc nhiều ảnh lên Slack với retry và lưu chấm công (hàm thống nhất)"""
```

**Tính năng:**
- Xử lý cả 1 ảnh và nhiều ảnh trong 1 hàm
- Upload tất cả ảnh lên S3 và tạo presigned URL
- Tạo message với tất cả ảnh
- Lưu database chỉ 1 lần cho mỗi lần nhận diện
- Gửi 1 tin nhắn Slack duy nhất

### 2. **Wrapper function để tương thích ngược:**
```python
def upload_image_to_slack(image_path, channel_id, name, timestamp, id_name, slack_bot_token, mode):
    """Wrapper function để tương thích ngược - gọi send_images_to_slack với 1 ảnh"""
    return send_images_to_slack([image_path], channel_id, name, timestamp, id_name, slack_bot_token, mode)
```

### 3. **Cập nhật `video_thread.py`:**
- Thay thế logic gọi 2 hàm riêng biệt bằng 1 hàm thống nhất
- Tạo list `image_paths` chứa tất cả ảnh cần gửi
- Gọi `send_images_to_slack()` với list ảnh

### 4. **Xóa các hàm cũ:**
- Xóa `send_dual_images_to_slack()` trong `video_thread.py`
- Xóa `send_additional_image_to_slack()` trong `video_thread.py`
- Giữ lại `upload_image_to_slack()` như wrapper function

## 🔄 **Cách hoạt động mới:**

### **Khi có 1 camera:**
1. Chụp 1 ảnh từ camera chính
2. Tạo list `image_paths = [image_path]`
3. Gọi `send_images_to_slack(image_paths, ...)`
4. Upload 1 ảnh lên S3
5. Tạo message với 1 ảnh
6. Lưu 1 record database
7. Gửi 1 tin nhắn Slack

### **Khi có 2 camera (chế độ Cân sản lượng):**
1. Chụp 2 ảnh từ 2 camera
2. Tạo list `image_paths = [image_path, other_camera_path]`
3. Gọi `send_images_to_slack(image_paths, ...)`
4. Upload 2 ảnh lên S3
5. Tạo message với 2 ảnh
6. Lưu 1 record database với thông tin 2 ảnh
7. Gửi 1 tin nhắn Slack

## 📁 **Files đã thay đổi:**

### 1. **`slack_service.py`:**
- ✅ Thêm hàm `send_images_to_slack()` thống nhất
- ✅ Thêm wrapper `upload_image_to_slack()` để tương thích ngược
- ✅ Xử lý cả 1 ảnh và nhiều ảnh
- ✅ Lưu database chỉ 1 lần

### 2. **`video_thread.py`:**
- ✅ Cập nhật `send_slack_image()` để sử dụng hàm thống nhất
- ✅ Tạo list `image_paths` thay vì gọi 2 hàm riêng biệt
- ✅ Xóa các hàm `send_dual_images_to_slack()` và `send_additional_image_to_slack()`

### 3. **`deploy_package/slack_service.py`:**
- ✅ Cập nhật tương tự như file chính
- ✅ Đảm bảo tính nhất quán giữa development và production

## 🎯 **Kết quả đạt được:**

### ✅ **Đã sửa:**
1. **Không còn gửi 2 tin nhắn Slack** - chỉ 1 tin nhắn duy nhất
2. **Không còn save database 2 lần** - chỉ 1 record duy nhất
3. **Code gọn gàng hơn** - 1 hàm thống nhất thay vì 3 hàm riêng biệt
4. **Dễ bảo trì** - logic tập trung tại 1 nơi

### 🔒 **Đảm bảo:**
- Tương thích ngược với code cũ
- Không ảnh hưởng đến chức năng hiện tại
- Performance tốt hơn (ít API call hơn)
- Database sạch sẽ hơn (không duplicate)

## 🚀 **Cách test:**

1. **Test 1 camera:**
   - Nhận diện khuôn mặt
   - Kiểm tra chỉ có 1 tin nhắn Slack
   - Kiểm tra chỉ có 1 record database

2. **Test 2 camera (Cân sản lượng):**
   - Nhận diện khuôn mặt với 2 camera
   - Kiểm tra chỉ có 1 tin nhắn Slack với 2 ảnh
   - Kiểm tra chỉ có 1 record database với thông tin 2 ảnh

3. **Test performance:**
   - Kiểm tra thời gian xử lý nhanh hơn
   - Kiểm tra ít API call hơn
   - Kiểm tra ít database query hơn 