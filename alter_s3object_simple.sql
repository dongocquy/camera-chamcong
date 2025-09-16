-- Câu lệnh đơn giản để tăng kích thước cột S3Object từ 100 lên 254 ký tự
ALTER TABLE [dbo].[ThongKeSanLuong] 
ALTER COLUMN [S3Object] [nvarchar](254) NULL 