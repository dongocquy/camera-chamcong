-- Script tăng kích thước cột S3Object từ 100 lên 254 ký tự
-- Sử dụng cho bảng ThongKeSanLuong

USE [BingoEXV_new3]
GO

-- Kiểm tra cấu trúc hiện tại của cột S3Object
SELECT 
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS 
WHERE TABLE_NAME = 'ThongKeSanLuong' 
AND COLUMN_NAME = 'S3Object'
GO

-- Tăng kích thước cột S3Object từ 100 lên 254 ký tự
ALTER TABLE [dbo].[ThongKeSanLuong] 
ALTER COLUMN [S3Object] [nvarchar](254) NULL
GO

-- Kiểm tra lại cấu trúc sau khi thay đổi
SELECT 
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS 
WHERE TABLE_NAME = 'ThongKeSanLuong' 
AND COLUMN_NAME = 'S3Object'
GO

-- Thông báo hoàn thành
PRINT '✅ Đã tăng kích thước cột S3Object từ 100 lên 254 ký tự thành công!'
PRINT '📏 Cột S3Object hiện tại có thể lưu tối đa 254 ký tự'
PRINT '💡 Điều này sẽ tránh lỗi "String or binary data would be truncated"'
PRINT '📝 Format S3Object: ksl/[tenanh0] - ksl/[tenanh1]'
PRINT '📊 Ví dụ: ksl/ksl_26_1720272838.jpg - ksl/ksl_other_26_1720272838.jpg' 