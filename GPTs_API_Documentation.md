# API Documentation cho GPTs Integration

## 🌐 Base URL
```
http://localhost:5000/api/gpts
```

## 📋 Endpoints

### 1. Health Check
**Kiểm tra trạng thái API**

- **URL:** `/health`
- **Method:** `GET`
- **Description:** Kiểm tra kết nối database và trạng thái service

**Response:**
```json
{
  "success": true,
  "status": "healthy",
  "message": "Database connection successful",
  "timestamp": "2025-06-30T11:30:00",
  "version": "1.0.0",
  "service": "Face Recognition Production API"
}
```

---

### 2. Tìm kiếm dữ liệu sản xuất
**Tìm kiếm bản ghi sản xuất theo các tiêu chí**

- **URL:** `/search_records`
- **Method:** `POST`
- **Content-Type:** `application/json`

**Request Body:**
```json
{
  "name": "Nguyễn Văn A",
  "human_code": "NV001",
  "date_from": "2025-01-01",
  "date_to": "2025-06-30",
  "limit": 20
}
```

**Parameters:**
- `name` (optional): Tên nhân viên
- `human_code` (optional): Mã nhân viên
- `date_from` (optional): Ngày bắt đầu (YYYY-MM-DD)
- `date_to` (optional): Ngày kết thúc (YYYY-MM-DD)
- `limit` (optional): Số lượng kết quả tối đa (default: 20)

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": "12345678-1234-1234-1234-123456789012",
      "ngay_thuc_hien": "2025-06-30 10:30:00",
      "ho_va_ten": "Nguyễn Văn A",
      "trello_id": "TRELLO001",
      "thanh_pham": "Cà chua - Hộp 500g",
      "so_luong_ghi_chep": 100,
      "so_nguoi_trong_nhom": 5,
      "ghi_chu": "Sản xuất theo đơn hàng"
    }
  ],
  "total": 1,
  "query_info": {
    "name": "Nguyễn Văn A",
    "human_code": "",
    "date_from": "2025-01-01",
    "date_to": "2025-06-30",
    "limit": 20
  }
}
```

---

### 3. Lấy thống kê tổng quan
**Lấy thông tin thống kê về sản xuất**

- **URL:** `/get_stats`
- **Method:** `GET`
- **Description:** Thống kê tổng quan về dữ liệu sản xuất

**Response:**
```json
{
  "success": true,
  "stats": {
    "tong_so_ban_ghi": 1500,
    "tong_so_cong_nhan": 50,
    "tong_san_luong": 25000,
    "trung_binh_nhom": 4.5,
    "ngay_dau_tien": "2025-01-01",
    "ngay_moi_nhat": "2025-06-30",
    "tuan_nay": {
      "so_ban_ghi": 45,
      "san_luong": 1200
    },
    "top_san_pham": [
      {
        "ten_thanh_pham": "Cà chua - Hộp 500g",
        "so_lan_san_xuat": 120,
        "tong_so_luong": 6000
      },
      {
        "ten_thanh_pham": "Cà rốt - Túi 1kg",
        "so_lan_san_xuat": 95,
        "tong_so_luong": 9500
      }
    ]
  }
}
```

---

### 4. Tìm kiếm nhân viên
**Tìm kiếm nhân viên đang làm việc**

- **URL:** `/search_workers`
- **Method:** `POST`
- **Content-Type:** `application/json`

**Request Body:**
```json
{
  "keyword": "Nguyễn",
  "limit": 10
}
```

**Parameters:**
- `keyword` (required): Từ khóa tìm kiếm (tên hoặc mã nhân viên)
- `limit` (optional): Số lượng kết quả tối đa (default: 10)

**Response:**
```json
{
  "success": true,
  "workers": [
    {
      "id": "12345678-1234-1234-1234-123456789012",
      "ma_nhan_vien": "NV001",
      "ho_va_ten": "Nguyễn Văn A",
      "trello_id": "TRELLO001",
      "display_name": "NV001 - Nguyễn Văn A"
    }
  ],
  "total": 1,
  "keyword": "Nguyễn"
}
```

## 🔧 Cách sử dụng trong GPTs

### 1. Cấu hình GPTs
Trong ChatGPT GPTs Builder, thêm các actions sau:

**Action 1: Health Check**
```yaml
name: health_check
description: Kiểm tra trạng thái API
url: http://localhost:5000/api/gpts/health
method: GET
```

**Action 2: Search Records**
```yaml
name: search_production_records
description: Tìm kiếm dữ liệu sản xuất
url: http://localhost:5000/api/gpts/search_records
method: POST
parameters:
  - name: name
    type: string
    description: Tên nhân viên
  - name: human_code
    type: string
    description: Mã nhân viên
  - name: date_from
    type: string
    description: Ngày bắt đầu (YYYY-MM-DD)
  - name: date_to
    type: string
    description: Ngày kết thúc (YYYY-MM-DD)
  - name: limit
    type: integer
    description: Số lượng kết quả tối đa
```

**Action 3: Get Statistics**
```yaml
name: get_production_stats
description: Lấy thống kê sản xuất
url: http://localhost:5000/api/gpts/get_stats
method: GET
```

**Action 4: Search Workers**
```yaml
name: search_workers
description: Tìm kiếm nhân viên
url: http://localhost:5000/api/gpts/search_workers
method: POST
parameters:
  - name: keyword
    type: string
    description: Từ khóa tìm kiếm
  - name: limit
    type: integer
    description: Số lượng kết quả tối đa
```

### 2. Instructions cho GPTs
```
Bạn là trợ lý AI cho hệ thống quản lý sản xuất. Bạn có thể:

1. Tìm kiếm dữ liệu sản xuất theo:
   - Tên nhân viên
   - Mã nhân viên
   - Khoảng thời gian
   
2. Lấy thống kê tổng quan về:
   - Tổng số bản ghi
   - Tổng số công nhân
   - Tổng sản lượng
   - Top sản phẩm
   
3. Tìm kiếm nhân viên đang làm việc

Khi người dùng hỏi về dữ liệu sản xuất, hãy sử dụng các API endpoints để lấy thông tin chính xác và trả lời bằng tiếng Việt.
```

### 3. Ví dụ sử dụng

**Người dùng:** "Tìm thông tin sản xuất của nhân viên Nguyễn Văn A trong tháng 6"

**GPTs sẽ gọi API:**
```json
POST /api/gpts/search_records
{
  "name": "Nguyễn Văn A",
  "date_from": "2025-06-01",
  "date_to": "2025-06-30",
  "limit": 50
}
```

**Và trả lời:**
"Tôi đã tìm thấy 5 bản ghi sản xuất của nhân viên Nguyễn Văn A trong tháng 6:
- Ngày 15/6: Sản xuất Cà chua - Hộp 500g, số lượng 100, nhóm 5 người
- Ngày 20/6: Sản xuất Cà rốt - Túi 1kg, số lượng 150, nhóm 3 người
..."

## 🚨 Error Handling

### Error Response Format
```json
{
  "success": false,
  "error": "Mô tả lỗi"
}
```

### Common Errors
- `400 Bad Request`: Tham số không hợp lệ
- `500 Internal Server Error`: Lỗi server hoặc database
- `Database connection failed`: Không thể kết nối database

## 🔒 Security

### CORS Configuration
API endpoints hỗ trợ CORS cho GPTs integration:
```python
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
    response.headers.add('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
    return response
```

### Rate Limiting
- Khuyến nghị: Tối đa 100 requests/phút
- Health check: Không giới hạn

## 📊 Monitoring

### Health Check
```bash
curl http://localhost:5000/api/gpts/health
```

### Log Monitoring
- Kiểm tra console output
- File `webservice.log`
- Database connection status

## 🎯 Best Practices

1. **Luôn gọi health check trước khi sử dụng API**
2. **Sử dụng limit hợp lý để tránh quá tải**
3. **Xử lý lỗi gracefully trong GPTs**
4. **Cache dữ liệu thống kê nếu cần**
5. **Validate input parameters**

## 📞 Support

Nếu gặp vấn đề:
1. Kiểm tra web service có đang chạy không
2. Test API endpoints bằng curl hoặc Postman
3. Kiểm tra database connection
4. Xem logs để debug

API đã sẵn sàng để tích hợp với ChatGPT GPTs! 🚀 