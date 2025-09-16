# DEPLOYMENT PACKAGE

## 📋 Files đã được cập nhật:

### Core Files:
- web_server.py - Web server chính với edit link vĩnh viễn
- slack_service.py - Service gửi thông báo Slack
- cognito_auth.py - Authentication với AWS Cognito
- config.py - Cấu hình hệ thống
- database_service.py - Service kết nối database
- utils.py - Utilities

### Templates:
- templates/edit_error.html - Trang lỗi edit
- templates/edit_record.html - Trang edit record

### Scripts:
- run_webservice.py - Script chạy web service
- run_webservice.bat - Batch file launcher
- run_webservice.ps1 - PowerShell launcher

## 🚀 Hướng dẫn Deploy:

1. **Backup code hiện tại trên production server**
2. **Upload toàn bộ thư mục này lên production server**
3. **Restart web service**
4. **Test edit link**

## 🔗 Edit Link Changes:

- ✅ Sử dụng domain: https://chamcong-ksl.bingoexv.com/
- ✅ Link vĩnh viễn (không hết hạn)
- ✅ UUID = OID của ThongKeSanLuong
- ✅ Không cần bảng EditLinks

## 📞 Support:
Nếu có vấn đề, kiểm tra logs và contact admin.
