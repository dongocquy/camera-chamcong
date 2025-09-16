-- Script thêm cột S3Object vào bảng ThongKeSanLuong
-- Chạy script này để thêm cột lưu thông tin 2 ảnh

USE [BingoEXV_new3]
GO

-- Kiểm tra xem cột S3Object đã tồn tại chưa
IF NOT EXISTS (
    SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_NAME = 'ThongKeSanLuong' 
    AND COLUMN_NAME = 'S3Object'
)
BEGIN
    -- Thêm cột S3Object
    ALTER TABLE [dbo].[ThongKeSanLuong]
    ADD [S3Object] [nvarchar](500) NULL
    
    PRINT '✅ Đã thêm cột S3Object vào bảng ThongKeSanLuong'
END
ELSE
BEGIN
    PRINT '⚠️ Cột S3Object đã tồn tại trong bảng ThongKeSanLuong'
END

-- Kiểm tra cột đã được thêm
SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH
FROM INFORMATION_SCHEMA.COLUMNS 
WHERE TABLE_NAME = 'ThongKeSanLuong' 
AND COLUMN_NAME = 'S3Object'

PRINT '🎯 Cột S3Object sẽ lưu thông tin 2 ảnh theo format: ksl/[tenanh0] - ksl/[tenanh1]' 