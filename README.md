# Face Recognition System

Hệ thống nhận diện khuôn mặt sử dụng AWS Rekognition và PyQt5 GUI với tích hợp SQL Server và Web Server tra cứu.

## Cấu trúc dự án

```
NewFaceRecog_Full/
├── main.py                 # File chính khởi chạy ứng dụng
├── web_server.py           # Web server tra cứu dữ liệu
├── config.py              # Cấu hình và biến môi trường
├── aws_services.py        # Dịch vụ AWS Rekognition và S3
├── slack_service.py       # Dịch vụ gửi tin nhắn Slack
├── audio_service.py       # Dịch vụ âm thanh
├── database_service.py    # Dịch vụ kết nối SQL Server
├── utils.py              # Các hàm tiện ích
├── video_thread.py       # Thread xử lý video
├── main_window.py        # Giao diện chính
├── templates/            # Template HTML cho web server
│   └── index.html       # Trang tra cứu dữ liệu
├── requirements.txt      # Danh sách thư viện cần thiết
├── README.md            # Hướng dẫn sử dụng
└── bak_face_recognition_rekognition.py  # File gốc (backup)
```

## Cài đặt

1. Cài đặt các thư viện cần thiết:
```bash
pip install -r requirements.txt
```

2. Cài đặt SQL Server ODBC Driver:
   - Windows: Tải từ Microsoft (ODBC Driver 17 for SQL Server)
   - Linux: `sudo apt-get install unixodbc-dev`

3. Tạo file `.env` với các biến môi trường:
```env
# AWS Configuration
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=ap-southeast-1

# Face Recognition
FACE_COLLECTION_ID=your_face_collection_id

# S3 Configuration
S3_BUCKET=your_s3_bucket_name
S3_PREFIX_CHAMCONG=attendance/
S3_PREFIX_KSL=ksl/
PRESIGNED_URL_EXPIRY=259200

# Slack Configuration
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
CHANNEL_ID=C1234567890
CHANNEL_ID_KSL=C0987654321

# SQL Server Configuration
MSSQL_HOST=your_sql_server_host
MSSQL_USER=your_sql_server_username
MSSQL_PASS=your_sql_server_password
MSSQL_DATA=your_database_name
```

## Sử dụng

### Chạy ứng dụng chính:
```bash
python main.py
```

### Chạy web server tra cứu:
```bash
python web_server.py
```
Sau đó truy cập: http://localhost:5000

## Tính năng

- **Nhận diện khuôn mặt**: Sử dụng AWS Rekognition để nhận diện nhân viên
- **Chế độ Chấm công**: Ghi nhận thời gian chấm công
- **Chế độ Cân sản lượng**: Ghi nhận cân sản lượng
- **Gửi thông báo Slack**: Tự động gửi ảnh và thông tin lên Slack
- **Phát âm thanh**: Thông báo bằng giọng nói
- **Lưu trữ S3**: Tải ảnh lên AWS S3 với presigned URL
- **Lưu trữ SQL Server**: Tự động lưu thông tin vào bảng ThongKeSanLuong (chỉ chế độ Khoán sản lượng)
- **Web Server tra cứu**: Giao diện web để tra cứu và xem hình ảnh
- **Giao diện GUI**: PyQt5 với Always On Top
- **Performance Monitoring**: Theo dõi hiệu suất hệ thống
- **Face Recognition Cache**: Cache kết quả nhận diện để tăng tốc

## Cấu hình

### Camera
- `CAMERA_INDEX`: Chỉ số camera (mặc định: 0)
- `FRAME_WIDTH`: Chiều rộng frame (mặc định: 640)
- `FRAME_HEIGHT`: Chiều cao frame (mặc định: 360)

### AWS
- `FACE_COLLECTION_ID`: ID collection khuôn mặt nhân viên
- `S3_BUCKET`: Tên bucket S3
- `S3_PREFIX_CHAMCONG`: Prefix cho ảnh chấm công
- `S3_PREFIX_KSL`: Prefix cho ảnh cân sản lượng

### Slack
- `SLACK_BOT_TOKEN`: Token bot Slack
- `CHANNEL_ID`: ID kênh chấm công
- `CHANNEL_ID_KSL`: ID kênh cân sản lượng

### SQL Server
- `MSSQL_HOST`: Địa chỉ SQL Server
- `MSSQL_USER`: Tên đăng nhập SQL Server
- `MSSQL_PASS`: Mật khẩu SQL Server
- `MSSQL_DATA`: Tên database

## Database Schema

Hệ thống tự động lưu thông tin vào bảng `ThongKeSanLuong` **chỉ khi ở chế độ Khoán sản lượng**:

```sql
INSERT INTO ThongKeSanLuong (Oid, NgayThucHien, GhiChu, NguoiThucHienMa, ThanhPham, SoLuongGhiChep, SoLuong) 
VALUES (GUID, GETDATE(), 'Tên nhân viên - Tên file ảnh S3', NguoiThucHienMa, ThanhPham, SoLuongGhiChep, SoLuong)
```

**Lưu ý**: Chế độ Chấm công sẽ không lưu thông tin vào SQL Server, chỉ gửi thông báo Slack và phát âm thanh.

## Thư mục

- `audio/`: File âm thanh chấm công
- `audio_ksl/`: File âm thanh cân sản lượng
- `dataset/`: Dữ liệu ảnh
- `debug_frames/`: Ảnh debug

## Lưu ý

- Cần cấu hình AWS credentials
- Cần tạo face collection trước khi sử dụng
- Đảm bảo camera hoạt động bình thường
- Kiểm tra kết nối internet cho Slack và AWS
- Cần cài đặt SQL Server ODBC Driver
- Đảm bảo SQL Server có thể truy cập từ máy client 

## Web Server Tra cứu

### Tính năng:
- **Tra cứu theo tên nhân viên**: Tìm kiếm theo tên hoặc ghi chú
- **Tra cứu theo mã nhân viên**: Tìm kiếm theo mã nhân viên
- **Lọc theo ngày**: Tìm kiếm trong khoảng thời gian
- **Thống kê**: Hiển thị tổng số bản ghi, hôm nay, tuần này
- **Xem hình ảnh**: Mở trực tiếp hình ảnh S3 trong tab mới
- **Responsive**: Giao diện đẹp, tương thích mobile

### API Endpoints:
- `GET /`: Trang chủ tra cứu
- `GET /api/search`: API tìm kiếm dữ liệu
- `GET /api/search_human`: API tìm kiếm thông tin nhân viên
- `GET /api/stats`: API lấy thống kê
- `GET /api/test`: API test dữ liệu

### URL S3:
Hình ảnh được tạo presigned URL cho S3 private bucket:
```
https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{s3_image_name}?X-Amz-Algorithm=...
```

**Lưu ý**: S3 bucket ở chế độ private, hệ thống tự động tạo presigned URL có thời hạn để truy cập hình ảnh. 