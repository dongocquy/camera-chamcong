import os
import uuid
import logging
import pyodbc
from datetime import datetime
from decouple import config

# Cấu hình SQL Server từ .env
MSSQL_HOST = config("MSSQL_HOST", default="")
MSSQL_USER = config("MSSQL_USER", default="")
MSSQL_PASS = config("MSSQL_PASS", default="")
MSSQL_DATA = config("MSSQL_DATA", default="")

def get_connection():
    """Tạo kết nối đến SQL Server"""
    try:
        if not all([MSSQL_HOST, MSSQL_USER, MSSQL_PASS, MSSQL_DATA]):
            logging.warning("Thiếu thông tin kết nối SQL Server trong .env")
            return None
            
        connection_string = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={MSSQL_HOST};DATABASE={MSSQL_DATA};UID={MSSQL_USER};PWD={MSSQL_PASS}"
        conn = pyodbc.connect(connection_string)
        logging.info(f"Kết nối SQL Server thành công: {MSSQL_HOST}/{MSSQL_DATA}")
        return conn
    except Exception as e:
        logging.error(f"Lỗi kết nối SQL Server: {e}")
        print(f"❌ Lỗi kết nối SQL Server: {e}")
        return None

def get_human_oid_by_trello_id(trello_id):
    """Tìm Oid trong bảng Humans với TrelloID"""
    try:
        conn = get_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        
        # Tìm Oid trong bảng Humans với TrelloID
        sql = "SELECT Oid FROM Humans WHERE TrelloID = ?"
        cursor.execute(sql, (trello_id,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            oid = result[0]
            logging.info(f"✅ Tìm thấy Oid trong bảng Humans: {oid} cho TrelloID: {trello_id}")
            print(f"✅ Tìm thấy Oid trong bảng Humans: {oid} cho TrelloID: {trello_id}")
            return oid
        else:
            logging.warning(f"⚠️ Không tìm thấy Oid trong bảng Humans cho TrelloID: {trello_id}")
            print(f"⚠️ Không tìm thấy Oid trong bảng Humans cho TrelloID: {trello_id}")
            return None
            
    except Exception as e:
        logging.error(f"❌ Lỗi tìm Oid trong bảng Humans: {e}")
        print(f"❌ Lỗi tìm Oid trong bảng Humans: {e}")
        if conn:
            conn.close()
        return None

def insert_thong_ke_san_luong(name, s3_image_name, trello_id=None, thanh_pham=None, so_luong_ghichep=None, so_luong=None):
    """Insert thông tin vào bảng ThongKeSanLuong (chỉ cho nhân viên)"""
    try:
        conn = get_connection()
        if not conn:
            return False
            
        cursor = conn.cursor()
        
        # Tạo Oid (GUID) cho bảng ThongKeSanLuong
        oid = str(uuid.uuid4())
        
        # Thời gian hiện tại
        ngay_thuc_hien = datetime.now()
        
        # Ghi chú
        ghi_chu = f"{name} - {s3_image_name}"
        
        # Tìm NguoiThucHienMa từ bảng Humans nếu có trello_id
        nguoi_thuc_hien_ma = None
        if trello_id:
            nguoi_thuc_hien_ma = get_human_oid_by_trello_id(trello_id)
        
        # SQL insert với NguoiThucHienMa và các trường mới
        if nguoi_thuc_hien_ma:
            sql = """
            INSERT INTO ThongKeSanLuong 
            (Oid, NgayThucHien, GhiChu, NguoiThucHienMa, ThanhPham, SoLuongGhiChep, SoLuong) 
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            cursor.execute(sql, (oid, ngay_thuc_hien, ghi_chu, nguoi_thuc_hien_ma, thanh_pham, so_luong_ghichep, so_luong))
            print(f"📊 Đã lưu với NguoiThucHienMa: {nguoi_thuc_hien_ma}")
        else:
            sql = """
            INSERT INTO ThongKeSanLuong 
            (Oid, NgayThucHien, GhiChu, ThanhPham, SoLuongGhiChep, SoLuong) 
            VALUES (?, ?, ?, ?, ?, ?)
            """
            cursor.execute(sql, (oid, ngay_thuc_hien, ghi_chu, thanh_pham, so_luong_ghichep, so_luong))
            print(f"📊 Đã lưu không có NguoiThucHienMa")
        
        conn.commit()
        
        logging.info(f"✅ Đã lưu thông tin vào SQL Server: {name} - {s3_image_name}")
        print(f"✅ Đã lưu thông tin vào SQL Server: {name} - {s3_image_name}")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        logging.error(f"❌ Lỗi lưu thông tin vào SQL Server: {e}")
        print(f"❌ Lỗi lưu thông tin vào SQL Server: {e}")
        if conn:
            conn.close()
        return False

def test_connection():
    """Test kết nối SQL Server"""
    try:
        conn = get_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT TOP 1 Oid FROM ThongKeSanLuong")
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            print(f"✅ Test kết nối SQL Server thành công")
            logging.info("Test kết nối SQL Server thành công")
            return True
        else:
            print(f"❌ Test kết nối SQL Server thất bại")
            logging.error("Test kết nối SQL Server thất bại")
            return False
    except Exception as e:
        print(f"❌ Lỗi test kết nối SQL Server: {e}")
        logging.error(f"Lỗi test kết nối SQL Server: {e}")
        return False

def get_thanh_pham_name_by_quy_cach_oid(quy_cach_oid):
    """Lấy tên thành phẩm từ Oid của QuyCachDongGoi
    
    Args:
        quy_cach_oid: Oid của bảng QuyCachDongGoi
        
    Returns:
        str: Tên thành phẩm (TenVatTu + TenHienThi) hoặc None nếu không tìm thấy
    """
    try:
        conn = get_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        
        # SQL query để join 3 bảng và lấy thông tin
        sql = """
        SELECT 
            vt.TenVatTu,
            pl.TenHienThi
        FROM QuyCachDongGoi qc
        INNER JOIN VatTuSanXuat vt ON qc.MaSanPham = vt.Oid
        INNER JOIN PhanLoaiDongGoi pl ON qc.PhanLoaiDongGoi = pl.Oid
        WHERE qc.Oid = ?
        """
        
        cursor.execute(sql, (quy_cach_oid,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            ten_vat_tu = result[0]
            ten_hien_thi = result[1]
            
            # Ghép tên thành phẩm
            ten_thanh_pham = f"{ten_vat_tu} - {ten_hien_thi}"
            
            logging.info(f"✅ Tìm thấy tên thành phẩm: {ten_thanh_pham} cho QuyCachDongGoi Oid: {quy_cach_oid}")
            print(f"✅ Tìm thấy tên thành phẩm: {ten_thanh_pham} cho QuyCachDongGoi Oid: {quy_cach_oid}")
            return ten_thanh_pham
        else:
            logging.warning(f"⚠️ Không tìm thấy thông tin cho QuyCachDongGoi Oid: {quy_cach_oid}")
            print(f"⚠️ Không tìm thấy thông tin cho QuyCachDongGoi Oid: {quy_cach_oid}")
            return None
            
    except Exception as e:
        logging.error(f"❌ Lỗi lấy tên thành phẩm: {e}")
        print(f"❌ Lỗi lấy tên thành phẩm: {e}")
        if conn:
            conn.close()
        return None

def get_quy_cach_info_by_oid(quy_cach_oid):
    """Lấy thông tin chi tiết của QuyCachDongGoi từ Oid
    
    Args:
        quy_cach_oid: Oid của bảng QuyCachDongGoi
        
    Returns:
        dict: Thông tin chi tiết hoặc None nếu không tìm thấy
    """
    try:
        conn = get_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        
        # SQL query để lấy thông tin chi tiết
        sql = """
        SELECT 
            qc.Oid as QuyCachOid,
            vt.Oid as VatTuOid,
            vt.TenVatTu,
            pl.Oid as PhanLoaiOid,
            pl.TenHienThi,
            qc.MaSanPham,
            qc.PhanLoaiDongGoi
        FROM QuyCachDongGoi qc
        INNER JOIN VatTuSanXuat vt ON qc.MaSanPham = vt.Oid
        INNER JOIN PhanLoaiDongGoi pl ON qc.PhanLoaiDongGoi = pl.Oid
        WHERE qc.Oid = ?
        """
        
        cursor.execute(sql, (quy_cach_oid,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            info = {
                'quy_cach_oid': result[0],
                'vat_tu_oid': result[1],
                'ten_vat_tu': result[2],
                'phan_loai_oid': result[3],
                'ten_hien_thi': result[4],
                'ma_san_pham': result[5],
                'phan_loai_dong_goi': result[6],
                'ten_thanh_pham': f"{result[2]} - {result[4]}"
            }
            
            logging.info(f"✅ Tìm thấy thông tin chi tiết cho QuyCachDongGoi Oid: {quy_cach_oid}")
            print(f"✅ Tìm thấy thông tin chi tiết cho QuyCachDongGoi Oid: {quy_cach_oid}")
            return info
        else:
            logging.warning(f"⚠️ Không tìm thấy thông tin chi tiết cho QuyCachDongGoi Oid: {quy_cach_oid}")
            print(f"⚠️ Không tìm thấy thông tin chi tiết cho QuyCachDongGoi Oid: {quy_cach_oid}")
            return None
            
    except Exception as e:
        logging.error(f"❌ Lỗi lấy thông tin chi tiết QuyCachDongGoi: {e}")
        print(f"❌ Lỗi lấy thông tin chi tiết QuyCachDongGoi: {e}")
        if conn:
            conn.close()
        return None 