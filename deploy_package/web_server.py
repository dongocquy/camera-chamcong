from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import pyodbc
import logging
from datetime import datetime, timedelta
from decouple import config
import os
import boto3
from botocore.exceptions import ClientError
import sys
import re
import uuid

# Import Cognito authentication
from cognito_auth import cognito_auth, require_auth, require_admin

app = Flask(__name__)
app.secret_key = config('SECRET_KEY', default='your-secret-key-change-this')

# Cấu hình đường dẫn file .env cho PyInstaller
def get_env_path():
    """Lấy đường dẫn file .env cho cả development và PyInstaller"""
    # Thử tìm file .env trong thư mục hiện tại
    current_dir = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.join(current_dir, '.env')
    
    # Nếu không tìm thấy, thử thư mục chứa exe (cho PyInstaller)
    if not os.path.exists(env_path):
        # Lấy thư mục chứa exe
        if getattr(sys, 'frozen', False):
            # Chạy từ exe
            exe_dir = os.path.dirname(sys.executable)
            env_path = os.path.join(exe_dir, '.env')
        else:
            # Chạy từ Python script
            env_path = os.path.join(os.getcwd(), '.env')
    
    return env_path

# Load environment variables
env_path = get_env_path()
if os.path.exists(env_path):
    from decouple import Config, RepositoryEnv
    config = Config(RepositoryEnv(env_path))
    print(f"✅ Đã load file .env từ: {env_path}")
else:
    print(f"⚠️ Không tìm thấy file .env tại: {env_path}")
    print("📝 Sử dụng environment variables từ hệ thống")

# Cấu hình SQL Server từ .env
MSSQL_HOST = config("MSSQL_HOST", default="")
MSSQL_USER = config("MSSQL_USER", default="")
MSSQL_PASS = config("MSSQL_PASS", default="")
MSSQL_DATA = config("MSSQL_DATA", default="")
S3_BUCKET = config("S3_BUCKET", default="")
AWS_REGION = config("AWS_REGION", default="ap-southeast-1")
PRESIGNED_URL_EXPIRY = config("PRESIGNED_URL_EXPIRY", default=259200, cast=int)

# Khởi tạo AWS S3 client (chỉ khi có credentials)
try:
    s3_client = boto3.client('s3')
except Exception as e:
    print(f"⚠️ Không thể khởi tạo AWS S3 client: {e}")
    s3_client = None

def get_connection():
    """Tạo kết nối đến SQL Server"""
    try:
        if not all([MSSQL_HOST, MSSQL_USER, MSSQL_PASS, MSSQL_DATA]):
            logging.warning("Thiếu thông tin kết nối SQL Server trong .env")
            return None
            
        connection_string = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={MSSQL_HOST};DATABASE={MSSQL_DATA};UID={MSSQL_USER};PWD={MSSQL_PASS}"
        conn = pyodbc.connect(connection_string)
        return conn
    except Exception as e:
        logging.error(f"Lỗi kết nối SQL Server: {e}")
        return None

def get_thanh_pham_name_by_quy_cach_oid(quy_cach_oid):
    """Lấy tên thành phẩm từ Oid của QuyCachDongGoi"""
    try:
        conn = get_connection()
        if not conn:
            return None
            
        cursor = conn.cursor()
        
        # SQL query để join 3 bảng và lấy thông tin
        sql = """
        SELECT 
            vt.Name,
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
            return ten_thanh_pham
        else:
            logging.warning(f"⚠️ Không tìm thấy thông tin cho QuyCachDongGoi Oid: {quy_cach_oid}")
            return None
            
    except Exception as e:
        logging.error(f"❌ Lỗi lấy tên thành phẩm: {e}")
        return None

def convert_thanh_pham_to_name(thanh_pham_value):
    """Chuyển đổi giá trị ThanhPhamNew từ GUID thành tên thành phẩm"""
    try:
        if not thanh_pham_value:
            return 'N/A'
        
        thanh_pham_str = str(thanh_pham_value).strip()
        
        # Kiểm tra xem có phải là GUID không (format: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx)
        if len(thanh_pham_str) == 36 and thanh_pham_str.count('-') == 4:
            # Có thể là GUID của QuyCachDongGoi, thử lấy tên thành phẩm
            ten_thanh_pham = get_thanh_pham_name_by_quy_cach_oid(thanh_pham_str)
            if ten_thanh_pham:
                return ten_thanh_pham
            else:
                # Nếu không tìm thấy, trả về GUID rút gọn
                logging.warning(f"⚠️ Không tìm thấy tên thành phẩm cho GUID: {thanh_pham_str}")
                return f"GUID: {thanh_pham_str[:8]}..."
        else:
            # Không phải GUID, trả về giá trị gốc
            return thanh_pham_str
            
    except Exception as e:
        logging.error(f"❌ Lỗi chuyển đổi ThanhPhamNew: {e}")
        return str(thanh_pham_value) if thanh_pham_value else 'N/A'

@app.route('/')
@require_auth
def index():
    """Trang chủ tra cứu - Yêu cầu xác thực"""
    return render_template('index.html')

@app.route('/offline')
def offline():
    """Trang offline cho PWA"""
    return render_template('offline.html')

@app.route('/static/manifest.json')
def manifest():
    """Serve PWA manifest"""
    return app.send_static_file('manifest.json')

@app.route('/static/sw.js')
def service_worker():
    """Serve service worker"""
    response = app.send_static_file('sw.js')
    response.headers['Content-Type'] = 'application/javascript'
    return response

@app.route('/api/search')
@require_auth
def search_records():
    """API tìm kiếm bản ghi ThongKeSanLuong - Yêu cầu xác thực"""
    try:
        name = request.args.get('name', '').strip()
        human_code = request.args.get('human_code', '').strip()
        date_from = request.args.get('date_from', '').strip()
        date_to = request.args.get('date_to', '').strip()
        limit = int(request.args.get('limit', 50))
        
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        if human_code:
            # Tìm theo mã nhân viên
            human_query = """
            SELECT Oid, HoVaTen FROM Humans 
            WHERE HumanCode = ? AND GCRecord IS NULL AND OutOfWork = 0
            """
            cursor.execute(human_query, (human_code,))
            human_result = cursor.fetchone()
            
            if not human_result:
                cursor.close()
                conn.close()
                return jsonify({
                    'success': True,
                    'data': [],
                    'total': 0,
                    'message': f'Không tìm thấy nhân viên đang làm việc với mã: {human_code}'
                })
            
            human_oid, ho_va_ten = human_result
            
            query = """
            SELECT TOP (?) 
                tksl.Oid,
                tksl.NgayThucHien,
                tksl.GhiChu,
                tksl.NguoiThucHienMa,
                h.TrelloID,
                h.HoVaTen,
                tksl.ThanhPhamNew,
                tksl.SoLuongGhiChep,
                tksl.SoLuong,
                tksl.SoNguoiTrongNhom,
                tksl.DonGia,
                tksl.CongDoan,
                cdsxtp.TenCongDoan
            FROM ThongKeSanLuong tksl
            LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
            LEFT JOIN CongDoanSanXuatThanhPham cdsxtp ON tksl.CongDoan = cdsxtp.Oid
            WHERE tksl.NguoiThucHienMa = ? AND tksl.GCRecord IS NULL
            """
            params = [limit, human_oid]
            
            if date_from:
                query += " AND tksl.NgayThucHien >= ?"
                params.append(date_from)
                
            if date_to:
                query += " AND tksl.NgayThucHien <= ?"
                params.append(date_to + " 23:59:59")
                
            query += " ORDER BY tksl.NgayThucHien DESC"
            
        else:
            # Tìm kiếm thông thường
            query = """
            SELECT TOP (?) 
                tksl.Oid,
                tksl.NgayThucHien,
                tksl.GhiChu,
                tksl.NguoiThucHienMa,
                h.TrelloID,
                h.HoVaTen,
                tksl.ThanhPhamNew,
                tksl.SoLuongGhiChep,
                tksl.SoLuong,
                tksl.SoNguoiTrongNhom,
                tksl.DonGia,
                tksl.CongDoan,
                cdsxtp.TenCongDoan
            FROM ThongKeSanLuong tksl
            LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
            LEFT JOIN CongDoanSanXuatThanhPham cdsxtp ON tksl.CongDoan = cdsxtp.Oid
            WHERE tksl.GCRecord IS NULL
            """
            params = [limit]
            
            if name:
                query += " AND (tksl.GhiChu LIKE ? OR h.HoVaTen LIKE ? OR h.HumanCode LIKE ?)"
                params.extend([f'%{name}%', f'%{name}%', f'%{name}%'])
                
            if date_from:
                query += " AND tksl.NgayThucHien >= ?"
                params.append(date_from)
                
            if date_to:
                query += " AND tksl.NgayThucHien <= ?"
                params.append(date_to + " 23:59:59")
                
            query += " ORDER BY tksl.NgayThucHien DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Chuyển đổi kết quả
        results = []
        for row in rows:
            if row is None:
                continue
                
            oid, ngay_thuc_hien, ghi_chu, nguoi_thuc_hien_ma, trello_id, ho_va_ten, thanh_pham_new, so_luong_ghichep, so_luong, so_nguoi_trong_nhom, don_gia, cong_doan, ten_cong_doan = row
            
            # Tạo S3 presigned URL
            s3_image_name = ghi_chu.split(' - ')[-1] if ghi_chu and ' - ' in ghi_chu else ''
            s3_url = generate_presigned_url(s3_image_name) if s3_image_name else ""
            
            # Chuyển đổi ThanhPhamNew từ GUID thành tên thành phẩm
            thanh_pham_display = convert_thanh_pham_to_name(thanh_pham_new)
            
            results.append({
                'oid': str(oid) if oid else '',
                'ngay_thuc_hien': ngay_thuc_hien.strftime('%Y-%m-%d %H:%M:%S') if ngay_thuc_hien else '',
                'ghi_chu': str(ghi_chu) if ghi_chu else '',
                'nguoi_thuc_hien_ma': str(nguoi_thuc_hien_ma) if nguoi_thuc_hien_ma else '',
                'trello_id': str(trello_id) if trello_id else '',
                'ho_va_ten': str(ho_va_ten) if ho_va_ten else '',
                'thanh_pham': thanh_pham_display,
                'thanh_pham_original': str(thanh_pham_new) if thanh_pham_new else 'N/A',
                'so_luong_ghichep': float(so_luong_ghichep) if so_luong_ghichep is not None else 0.0,
                'so_luong': int(so_luong) if so_luong is not None else 0,
                'so_nguoi_trong_nhom': int(so_nguoi_trong_nhom) if so_nguoi_trong_nhom is not None else 0,
                'don_gia': float(don_gia) if don_gia is not None else 0,
                'cong_doan': str(ten_cong_doan) if ten_cong_doan else '',
                'cong_doan_original': str(cong_doan) if cong_doan else '',
                's3_url': s3_url
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'data': results,
            'total': len(results)
        })
        
    except Exception as e:
        logging.error(f"Lỗi tìm kiếm: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/search_human')
@require_auth
def search_human():
    """API tìm kiếm thông tin nhân viên theo mã"""
    try:
        human_code = request.args.get('human_code', '')
        
        if not human_code:
            return jsonify({'error': 'Vui lòng nhập mã nhân viên'}), 400
        
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Tìm thông tin nhân viên, chỉ lấy nhân viên đang làm việc
        query = """
        SELECT Oid, HoVaTen, HumanCode, TrelloID 
        FROM Humans 
        WHERE HumanCode = ? AND GCRecord IS NULL AND OutOfWork = 0
        """
        cursor.execute(query, (human_code,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            oid, ho_va_ten, human_code, trello_id = result
            return jsonify({
                'success': True,
                'data': {
                    'oid': oid,
                    'ho_va_ten': ho_va_ten,
                    'human_code': human_code,
                    'trello_id': trello_id
                }
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Không tìm thấy nhân viên đang làm việc với mã: {human_code}'
            })
        
    except Exception as e:
        logging.error(f"Lỗi tìm kiếm nhân viên: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/search_humans')
@require_auth
def search_humans():
    """API tìm kiếm danh sách nhân viên cho search box"""
    try:
        keyword = request.args.get('keyword', '').strip()
        limit = int(request.args.get('limit', 20))
        
        if not keyword:
            return jsonify({'error': 'Vui lòng nhập từ khóa tìm kiếm'}), 400
        
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Tìm kiếm nhân viên theo mã hoặc tên, chỉ lấy nhân viên đang làm việc
        sql = """
        SELECT TOP (?) 
            Oid,
            HumanCode,
            HoVaTen,
            TrelloID
        FROM Humans 
        WHERE GCRecord IS NULL
        AND OutOfWork = 0
        AND (
            HumanCode LIKE ? OR 
            HoVaTen LIKE ? OR
            CONCAT(HumanCode, ' - ', HoVaTen) LIKE ?
        )
        ORDER BY HoVaTen
        """
        
        search_pattern = f'%{keyword}%'
        cursor.execute(sql, (limit, search_pattern, search_pattern, search_pattern))
        rows = cursor.fetchall()
        
        options = []
        for row in rows:
            oid, human_code, ho_va_ten, trello_id = row
            display_text = f"{human_code} - {ho_va_ten}"
            options.append({
                'oid': str(oid),
                'human_code': str(human_code) if human_code else '',
                'ho_va_ten': str(ho_va_ten) if ho_va_ten else '',
                'trello_id': str(trello_id) if trello_id else '',
                'display_text': display_text
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'options': options,
            'total': len(options),
            'keyword': keyword
        })
        
    except Exception as e:
        logging.error(f"Lỗi tìm kiếm danh sách nhân viên: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
@require_auth
def get_stats():
    """API lấy thống kê"""
    try:
        # Lấy tham số tìm kiếm từ request
        name = request.args.get('name', '').strip()
        human_code = request.args.get('human_code', '').strip()
        date_from = request.args.get('date_from', '').strip()
        date_to = request.args.get('date_to', '').strip()
        
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Xây dựng điều kiện WHERE dựa trên tham số tìm kiếm
        where_conditions = ["tksl.GCRecord IS NULL"]
        params = []
        
        if human_code:
            # Tìm theo mã nhân viên
            human_query = """
            SELECT Oid, HoVaTen FROM Humans 
            WHERE HumanCode = ? AND GCRecord IS NULL AND OutOfWork = 0
            """
            cursor.execute(human_query, (human_code,))
            human_result = cursor.fetchone()
            
            if human_result:
                human_oid, ho_va_ten = human_result
                where_conditions.append("tksl.NguoiThucHienMa = ?")
                params.append(human_oid)
            else:
                # Không tìm thấy nhân viên, trả về 0
                cursor.close()
                conn.close()
                return jsonify({
                    'success': True,
                    'stats': {
                        'total_records': 0,
                        'today_records': 0,
                        'week_records': 0,
                        'total_amount': 0
                    }
                })
        
        if name and not human_code:
            # Tìm theo tên (chỉ khi không tìm theo mã nhân viên)
            where_conditions.append("(tksl.GhiChu LIKE ? OR h.HoVaTen LIKE ? OR h.HumanCode LIKE ?)")
            search_pattern = f'%{name}%'
            params.extend([search_pattern, search_pattern, search_pattern])
            
        if date_from:
            where_conditions.append("tksl.NgayThucHien >= ?")
            params.append(date_from)
            
        if date_to:
            where_conditions.append("tksl.NgayThucHien <= ?")
            params.append(date_to + " 23:59:59")
        
        # Tạo câu lệnh WHERE
        where_clause = " AND ".join(where_conditions)
        
        # Thống kê tổng số bản ghi theo bộ lọc
        total_query = f"""
        SELECT COUNT(*) 
        FROM ThongKeSanLuong tksl
        LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
        WHERE {where_clause}
        """
        cursor.execute(total_query, params)
        total_result = cursor.fetchone()
        total_records = total_result[0] if total_result and total_result[0] is not None else 0
        
        # Thống kê theo ngày hôm nay (với bộ lọc)
        today = datetime.now().strftime('%Y-%m-%d')
        today_conditions = where_conditions + ["CONVERT(date, tksl.NgayThucHien) = ?"]
        today_params = params + [today]
        today_where_clause = " AND ".join(today_conditions)
        
        today_query = f"""
        SELECT COUNT(*) 
        FROM ThongKeSanLuong tksl
        LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
        WHERE {today_where_clause}
        """
        cursor.execute(today_query, today_params)
        today_result = cursor.fetchone()
        today_records = today_result[0] if today_result and today_result[0] is not None else 0
        
        # Thống kê theo tuần này (với bộ lọc)
        week_start = (datetime.now() - timedelta(days=datetime.now().weekday())).strftime('%Y-%m-%d')
        week_conditions = where_conditions + ["CONVERT(date, tksl.NgayThucHien) >= ?"]
        week_params = params + [week_start]
        week_where_clause = " AND ".join(week_conditions)
        
        week_query = f"""
        SELECT COUNT(*) 
        FROM ThongKeSanLuong tksl
        LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
        WHERE {week_where_clause}
        """
        cursor.execute(week_query, week_params)
        week_result = cursor.fetchone()
        week_records = week_result[0] if week_result and week_result[0] is not None else 0
        
        # Tính tổng số tiền theo bộ lọc
        amount_query = f"""
        SELECT SUM(
            CASE 
                WHEN tksl.SoNguoiTrongNhom > 0 THEN (tksl.SoLuongGhiChep / tksl.SoNguoiTrongNhom) * ISNULL(tksl.DonGia, 0)
                ELSE 0 
            END
        ) as total_amount
        FROM ThongKeSanLuong tksl
        LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
        WHERE {where_clause}
        """
        cursor.execute(amount_query, params)
        total_amount_result = cursor.fetchone()
        total_amount = float(total_amount_result[0]) if total_amount_result and total_amount_result[0] is not None else 0
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_records': total_records,
                'today_records': today_records,
                'week_records': week_records,
                'total_amount': total_amount
            }
        })
        
    except Exception as e:
        logging.error(f"Lỗi lấy thống kê: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test')
def test_data():
    """API test để kiểm tra dữ liệu thực tế"""
    try:
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Kiểm tra cấu trúc bảng
        cursor.execute("""
        SELECT TOP 5 
            Oid, NgayThucHien, GhiChu, NguoiThucHienMa, 
            ThanhPham, SoLuongGhiChep, SoLuong
        FROM ThongKeSanLuong 
        WHERE GCRecord IS NULL
        ORDER BY NgayThucHien DESC
        """)
        
        rows = cursor.fetchall()
        results = []
        
        for row in rows:
            oid, ngay_thuc_hien, ghi_chu, nguoi_thuc_hien_ma, thanh_pham, so_luong_ghichep, so_luong = row
            
            # Chuyển đổi ThanhPham từ GUID thành tên thành phẩm
            thanh_pham_display = convert_thanh_pham_to_name(thanh_pham)
            
            results.append({
                'oid': str(oid) if oid else '',
                'ngay_thuc_hien': ngay_thuc_hien.strftime('%Y-%m-%d %H:%M:%S') if ngay_thuc_hien else '',
                'ghi_chu': str(ghi_chu) if ghi_chu else '',
                'nguoi_thuc_hien_ma': str(nguoi_thuc_hien_ma) if nguoi_thuc_hien_ma else '',
                'thanh_pham': thanh_pham_display,
                'thanh_pham_original': str(thanh_pham) if thanh_pham else 'NULL',  # Giữ lại giá trị gốc để debug
                'so_luong_ghichep': int(so_luong_ghichep) if so_luong_ghichep is not None else 'NULL',
                'so_luong': int(so_luong) if so_luong is not None else 'NULL'
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'data': results,
            'total': len(results)
        })
        
    except Exception as e:
        logging.error(f"Lỗi test data: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/test_guid_conversion')
def test_guid_conversion():
    """API test để kiểm tra việc chuyển đổi GUID thành tên thành phẩm"""
    try:
        guid_to_test = request.args.get('guid', '')
        
        if not guid_to_test:
            return jsonify({'error': 'Vui lòng cung cấp GUID để test'}), 400
        
        # Test chuyển đổi
        result = convert_thanh_pham_to_name(guid_to_test)
        
        return jsonify({
            'success': True,
            'input_guid': guid_to_test,
            'converted_name': result,
            'is_guid': len(guid_to_test) == 36 and guid_to_test.count('-') == 4
        })
        
    except Exception as e:
        logging.error(f"Lỗi test GUID conversion: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/thanh_pham_options')
def get_thanh_pham_options():
    """API lấy danh sách thành phẩm cho dropdown"""
    try:
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Lấy danh sách QuyCachDongGoi với tên thành phẩm đã được ghép
        sql = """
        SELECT 
            qc.Oid,
            CONCAT(vt.Name, ' - ', pl.TenHienThi) as TenThanhPham
        FROM QuyCachDongGoi qc
        INNER JOIN VatTuSanXuat vt ON qc.MaSanPham = vt.Oid
        INNER JOIN PhanLoaiDongGoi pl ON qc.PhanLoaiDongGoi = pl.Oid
        WHERE qc.GCRecord IS NULL
        ORDER BY TenThanhPham
        """
        
        cursor.execute(sql)
        rows = cursor.fetchall()
        
        options = []
        for row in rows:
            oid, ten_thanh_pham = row
            options.append({
                'oid': str(oid),
                'ten_thanh_pham': ten_thanh_pham
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'options': options,
            'total': len(options)
        })
        
    except Exception as e:
        logging.error(f"Lỗi lấy danh sách thành phẩm: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/update_record', methods=['POST'])
@require_auth
def update_record():
    """API cập nhật bản ghi ThongKeSanLuong"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Không có dữ liệu'}), 400
        
        oid = data.get('oid')
        ghi_chu = data.get('ghi_chu')
        thanh_pham = data.get('thanh_pham')
        so_luong_ghichep = data.get('so_luong_ghichep')
        so_nguoi_trong_nhom = data.get('so_nguoi_trong_nhom')
        cong_doan = data.get('cong_doan')  # Thêm công đoạn
        # Đơn giá không được cập nhật
        
        if not oid:
            return jsonify({'error': 'Thiếu OID'}), 400
        
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Cập nhật bản ghi (không thay đổi NgayThucHien, SoLuong và DonGia)
        sql = """
        UPDATE ThongKeSanLuong 
        SET 
            GhiChu = ?,
            ThanhPhamNew = ?,
            SoLuongGhiChep = ?,
            SoNguoiTrongNhom = ?,
            CongDoan = ?
        WHERE Oid = ? AND GCRecord IS NULL
        """
        
        # Chuyển đổi số lượng
        so_luong_ghichep_float = float(so_luong_ghichep) if so_luong_ghichep else None
        so_nguoi_trong_nhom_int = int(so_nguoi_trong_nhom) if so_nguoi_trong_nhom else None
        
        # Xử lý thanh_pham và cong_doan - chấp nhận null, undefined, chuỗi rỗng hoặc GUID hợp lệ
        thanh_pham_guid = None
        if thanh_pham is not None and thanh_pham != '' and str(thanh_pham).strip() != '':
            thanh_pham_str = str(thanh_pham).strip()
            # Kiểm tra xem có phải GUID hợp lệ không
            guid_pattern = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
            if guid_pattern.match(thanh_pham_str):
                thanh_pham_guid = thanh_pham_str
                logging.info(f"Valid GUID for thanh_pham: {thanh_pham_guid}")
            else:
                logging.warning(f"Invalid GUID format for thanh_pham: {thanh_pham} - setting to NULL")
                thanh_pham_guid = None
        else:
            logging.info(f"thanh_pham is null/empty: {thanh_pham} - setting to NULL")
            thanh_pham_guid = None
        
        cong_doan_guid = None
        if cong_doan is not None and cong_doan != '' and str(cong_doan).strip() != '':
            cong_doan_str = str(cong_doan).strip()
            # Kiểm tra xem có phải GUID hợp lệ không
            guid_pattern = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
            if guid_pattern.match(cong_doan_str):
                cong_doan_guid = cong_doan_str
                logging.info(f"Valid GUID for cong_doan: {cong_doan_guid}")
            else:
                logging.warning(f"Invalid GUID format for cong_doan: {cong_doan} - setting to NULL")
                cong_doan_guid = None
        else:
            logging.info(f"cong_doan is null/empty: {cong_doan} - setting to NULL")
            cong_doan_guid = None
        
        # Log dữ liệu trước khi execute
        logging.info(f"Updating record OID: {oid}")
        logging.info(f"Data: ghi_chu={ghi_chu}, thanh_pham={thanh_pham_guid}, so_luong_ghichep={so_luong_ghichep_float}, so_nguoi_trong_nhom={so_nguoi_trong_nhom_int}, cong_doan={cong_doan_guid}")
        
        cursor.execute(sql, (
            ghi_chu,
            thanh_pham_guid,
            so_luong_ghichep_float,
            so_nguoi_trong_nhom_int,
            cong_doan_guid,  # Thêm công đoạn
            oid
        ))
        
        # Kiểm tra xem có bản ghi nào được cập nhật không
        if cursor.rowcount == 0:
            logging.warning(f"No rows updated for OID: {oid}")
            cursor.close()
            conn.close()
            return jsonify({'error': 'Không tìm thấy bản ghi để cập nhật'}), 404
        
        logging.info(f"Successfully updated {cursor.rowcount} row(s) for OID: {oid}")
        conn.commit()
        logging.info(f"Transaction committed for OID: {oid}")
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Cập nhật thành công'
        })
        
    except Exception as e:
        logging.error(f"Lỗi cập nhật bản ghi: {e}")
        # Đảm bảo đóng connection và cursor trong trường hợp lỗi
        try:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
        except:
            pass
        return jsonify({'error': str(e)}), 500

def generate_presigned_url(s3_key):
    """Tạo presigned URL cho S3 object"""
    try:
        if not s3_key:
            return None
            
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': S3_BUCKET, 'Key': s3_key},
            ExpiresIn=PRESIGNED_URL_EXPIRY
        )
        return presigned_url
    except ClientError as e:
        logging.error(f"Lỗi tạo presigned URL: {e}")
        return None

@app.route('/api/search_thanh_pham')
@require_auth
def search_thanh_pham():
    """API tìm kiếm thành phẩm theo từ khóa"""
    try:
        keyword = request.args.get('keyword', '').strip()
        limit = int(request.args.get('limit', 20))
        
        if not keyword:
            return jsonify({'error': 'Vui lòng nhập từ khóa tìm kiếm'}), 400
        
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Tìm kiếm thành phẩm theo từ khóa
        sql = """
        SELECT TOP (?) 
            qc.Oid,
            CONCAT(vt.Name, ' - ', pl.TenHienThi) as TenThanhPham
        FROM QuyCachDongGoi qc
        INNER JOIN VatTuSanXuat vt ON qc.MaSanPham = vt.Oid
        INNER JOIN PhanLoaiDongGoi pl ON qc.PhanLoaiDongGoi = pl.Oid
        WHERE qc.GCRecord IS NULL
        AND (
            vt.Name LIKE ? OR 
            pl.TenHienThi LIKE ? OR
            CONCAT(vt.Name, ' - ', pl.TenHienThi) LIKE ?
        )
        ORDER BY TenThanhPham
        """
        
        search_pattern = f'%{keyword}%'
        cursor.execute(sql, (limit, search_pattern, search_pattern, search_pattern))
        rows = cursor.fetchall()
        
        options = []
        for row in rows:
            oid, ten_thanh_pham = row
            options.append({
                'oid': str(oid),
                'ten_thanh_pham': ten_thanh_pham
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'options': options,
            'total': len(options),
            'keyword': keyword
        })
        
    except Exception as e:
        logging.error(f"Lỗi tìm kiếm thành phẩm: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/gpts/search_records', methods=['POST'])
def gpts_search_records():
    """API endpoint cho GPTs - Tìm kiếm dữ liệu sản xuất"""
    try:
        # Nhận JSON data từ GPTs
        data = request.get_json()
        
        # Parse parameters từ GPTs
        name = data.get('name', '')
        human_code = data.get('human_code', '')
        date_from = data.get('date_from', '')
        date_to = data.get('date_to', '')
        limit = int(data.get('limit', 20))
        
        conn = get_connection()
        if not conn:
            return jsonify({
                'success': False,
                'error': 'Không thể kết nối database'
            }), 500
            
        cursor = conn.cursor()
        
        # Logic tìm kiếm tương tự như API search
        if human_code:
            # Tìm theo mã nhân viên
            human_query = """
            SELECT Oid, HoVaTen FROM Humans 
            WHERE HumanCode = ? AND GCRecord IS NULL AND OutOfWork = 0
            """
            cursor.execute(human_query, (human_code,))
            human_result = cursor.fetchone()
            
            if not human_result:
                cursor.close()
                conn.close()
                return jsonify({
                    'success': True,
                    'data': [],
                    'total': 0,
                    'message': f'Không tìm thấy nhân viên đang làm việc với mã: {human_code}'
                })
            
            human_oid, ho_va_ten = human_result
            
            query = """
            SELECT TOP (?) 
                tksl.Oid,
                tksl.NgayThucHien,
                tksl.GhiChu,
                tksl.NguoiThucHienMa,
                h.TrelloID,
                h.HoVaTen,
                tksl.ThanhPhamNew,
                tksl.SoLuongGhiChep,
                tksl.SoLuong,
                tksl.SoNguoiTrongNhom,
                tksl.DonGia
            FROM ThongKeSanLuong tksl
            LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
            WHERE tksl.NguoiThucHienMa = ? AND tksl.GCRecord IS NULL
            """
            params = [limit, human_oid]
            
            if date_from:
                query += " AND tksl.NgayThucHien >= ?"
                params.append(date_from)
                
            if date_to:
                query += " AND tksl.NgayThucHien <= ?"
                params.append(date_to + " 23:59:59")
                
            query += " ORDER BY tksl.NgayThucHien DESC"
            
        else:
            # Tìm kiếm thông thường
            query = """
            SELECT TOP (?) 
                tksl.Oid,
                tksl.NgayThucHien,
                tksl.GhiChu,
                tksl.NguoiThucHienMa,
                h.TrelloID,
                h.HoVaTen,
                tksl.ThanhPhamNew,
                tksl.SoLuongGhiChep,
                tksl.SoLuong,
                tksl.SoNguoiTrongNhom,
                tksl.DonGia
            FROM ThongKeSanLuong tksl
            LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
            WHERE tksl.GCRecord IS NULL
            """
            params = [limit]
            
            if name:
                query += " AND (tksl.GhiChu LIKE ? OR h.HoVaTen LIKE ? OR h.HumanCode LIKE ?)"
                params.extend([f'%{name}%', f'%{name}%', f'%{name}%'])
                
            if date_from:
                query += " AND tksl.NgayThucHien >= ?"
                params.append(date_from)
                
            if date_to:
                query += " AND tksl.NgayThucHien <= ?"
                params.append(date_to + " 23:59:59")
                
            query += " ORDER BY tksl.NgayThucHien DESC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        
        # Format data cho GPTs
        records = []
        for row in rows:
            oid, ngay_thuc_hien, ghi_chu, nguoi_thuc_hien_ma, trello_id, ho_va_ten, thanh_pham_new, so_luong_ghi_chep, so_luong, so_nguoi_trong_nhom, don_gia = row
            
            # Chuyển đổi tên thành phẩm
            ten_thanh_pham = convert_thanh_pham_to_name(thanh_pham_new)
            
            record = {
                'id': str(oid),
                'ngay_thuc_hien': ngay_thuc_hien.strftime('%Y-%m-%d %H:%M:%S') if ngay_thuc_hien else '',
                'ho_va_ten': str(ho_va_ten) if ho_va_ten else 'N/A',
                'trello_id': str(trello_id) if trello_id else '',
                'thanh_pham': ten_thanh_pham,
                'so_luong_ghi_chep': int(so_luong_ghi_chep) if so_luong_ghi_chep else 0,
                'so_nguoi_trong_nhom': int(so_nguoi_trong_nhom) if so_nguoi_trong_nhom else 0,
                'ghi_chu': str(ghi_chu) if ghi_chu else '',
                'don_gia': float(don_gia) if don_gia is not None else 0
            }
            records.append(record)
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'data': records,
            'total': len(records),
            'query_info': {
                'name': name,
                'human_code': human_code,
                'date_from': date_from,
                'date_to': date_to,
                'limit': limit
            }
        })
        
    except Exception as e:
        logging.error(f"Lỗi API GPTs search: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/gpts/get_stats', methods=['GET'])
def gpts_get_stats():
    """API endpoint cho GPTs - Lấy thống kê tổng quan"""
    try:
        conn = get_connection()
        if not conn:
            return jsonify({
                'success': False,
                'error': 'Không thể kết nối database'
            }), 500
            
        cursor = conn.cursor()
        
        # Thống kê tổng quan
        stats_query = """
        SELECT 
            COUNT(*) as total_records,
            COUNT(DISTINCT tksl.NguoiThucHienMa) as total_workers,
            SUM(tksl.SoLuongGhiChep) as total_quantity,
            AVG(tksl.SoNguoiTrongNhom) as avg_group_size,
            MIN(tksl.NgayThucHien) as earliest_date,
            MAX(tksl.NgayThucHien) as latest_date
        FROM ThongKeSanLuong tksl
        WHERE tksl.GCRecord IS NULL
        """
        
        cursor.execute(stats_query)
        stats_row = cursor.fetchone()
        
        if stats_row:
            total_records, total_workers, total_quantity, avg_group_size, earliest_date, latest_date = stats_row
            
            # Thống kê theo ngày gần nhất
            recent_query = """
            SELECT 
                COUNT(*) as recent_records,
                SUM(tksl.SoLuongGhiChep) as recent_quantity
            FROM ThongKeSanLuong tksl
            WHERE tksl.GCRecord IS NULL 
            AND tksl.NgayThucHien >= DATEADD(day, -7, GETDATE())
            """
            
            cursor.execute(recent_query)
            recent_row = cursor.fetchone()
            
            # Top sản phẩm
            top_products_query = """
            SELECT TOP 5
                tksl.ThanhPhamNew,
                COUNT(*) as count,
                SUM(tksl.SoLuongGhiChep) as total_quantity
            FROM ThongKeSanLuong tksl
            WHERE tksl.GCRecord IS NULL
            GROUP BY tksl.ThanhPhamNew
            ORDER BY count DESC
            """
            
            cursor.execute(top_products_query)
            top_products = []
            for row in cursor.fetchall():
                thanh_pham_guid, count, total_qty = row
                ten_thanh_pham = convert_thanh_pham_to_name(thanh_pham_guid)
                top_products.append({
                    'ten_thanh_pham': ten_thanh_pham,
                    'so_lan_san_xuat': int(count),
                    'tong_so_luong': int(total_qty) if total_qty else 0
                })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'stats': {
                'tong_so_ban_ghi': int(total_records) if total_records else 0,
                'tong_so_cong_nhan': int(total_workers) if total_workers else 0,
                'tong_san_luong': int(total_quantity) if total_quantity else 0,
                'trung_binh_nhom': round(float(avg_group_size), 2) if avg_group_size else 0,
                'ngay_dau_tien': earliest_date.strftime('%Y-%m-%d') if earliest_date else '',
                'ngay_moi_nhat': latest_date.strftime('%Y-%m-%d') if latest_date else '',
                'tuan_nay': {
                    'so_ban_ghi': int(recent_row[0]) if recent_row and recent_row[0] else 0,
                    'san_luong': int(recent_row[1]) if recent_row and recent_row[1] else 0
                },
                'top_san_pham': top_products
            }
        })
        
    except Exception as e:
        logging.error(f"Lỗi API GPTs stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/gpts/search_workers', methods=['POST'])
def gpts_search_workers():
    """API endpoint cho GPTs - Tìm kiếm nhân viên"""
    try:
        data = request.get_json()
        keyword = data.get('keyword', '').strip()
        limit = int(data.get('limit', 10))
        
        if not keyword:
            return jsonify({
                'success': False,
                'error': 'Vui lòng nhập từ khóa tìm kiếm'
            }), 400
        
        conn = get_connection()
        if not conn:
            return jsonify({
                'success': False,
                'error': 'Không thể kết nối database'
            }), 500
            
        cursor = conn.cursor()
        
        # Tìm kiếm nhân viên đang làm việc
        sql = """
        SELECT TOP (?) 
            Oid,
            HumanCode,
            HoVaTen,
            TrelloID
        FROM Humans 
        WHERE GCRecord IS NULL
        AND OutOfWork = 0
        AND (
            HumanCode LIKE ? OR 
            HoVaTen LIKE ? OR
            CONCAT(HumanCode, ' - ', HoVaTen) LIKE ?
        )
        ORDER BY HoVaTen
        """
        
        search_pattern = f'%{keyword}%'
        cursor.execute(sql, (limit, search_pattern, search_pattern, search_pattern))
        rows = cursor.fetchall()
        
        workers = []
        for row in rows:
            oid, human_code, ho_va_ten, trello_id = row
            workers.append({
                'id': str(oid),
                'ma_nhan_vien': str(human_code) if human_code else '',
                'ho_va_ten': str(ho_va_ten) if ho_va_ten else '',
                'trello_id': str(trello_id) if trello_id else '',
                'display_name': f"{human_code} - {ho_va_ten}" if human_code and ho_va_ten else ho_va_ten
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'workers': workers,
            'total': len(workers),
            'keyword': keyword
        })
        
    except Exception as e:
        logging.error(f"Lỗi API GPTs search workers: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.after_request
def after_request(response):
    """Thêm CORS headers cho GPTs integration"""
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS')
    return response

@app.route('/api/gpts/health', methods=['GET', 'OPTIONS'])
def gpts_health_check():
    """API endpoint cho GPTs - Health check"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        conn = get_connection()
        if conn:
            conn.close()
            status = "healthy"
            message = "Database connection successful"
        else:
            status = "unhealthy"
            message = "Database connection failed"
            
        return jsonify({
            'success': True,
            'status': status,
            'message': message,
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0',
            'service': 'Face Recognition Production API'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'status': 'error',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route('/api/search_cong_doan')
@require_auth
def search_cong_doan():
    """API tìm kiếm công đoạn theo từ khóa"""
    try:
        keyword = request.args.get('keyword', '').strip()
        limit = int(request.args.get('limit', 20))
        
        if not keyword:
            return jsonify({'error': 'Vui lòng nhập từ khóa tìm kiếm'}), 400
        
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # Tìm kiếm công đoạn theo từ khóa
        sql = """
        SELECT TOP (?) 
            Oid,
            TenCongDoan
        FROM CongDoanSanXuatThanhPham
        WHERE GCRecord IS NULL
        AND TenCongDoan LIKE ?
        ORDER BY TenCongDoan
        """
        
        search_pattern = f'%{keyword}%'
        cursor.execute(sql, (limit, search_pattern))
        rows = cursor.fetchall()
        
        options = []
        for row in rows:
            oid, ten_cong_doan = row
            options.append({
                'oid': str(oid),
                'ten_cong_doan': ten_cong_doan
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'options': options,
            'total': len(options),
            'keyword': keyword
        })
        
    except Exception as e:
        logging.error(f"Lỗi tìm kiếm công đoạn: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== COGNITO AUTHENTICATION ROUTES ====================

@app.route('/auth/login', methods=['GET', 'POST'])
def login():
    """Trang đăng nhập"""
    if request.method == 'GET':
        return render_template('login.html')
    
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        if not username or not password:
            return jsonify({'success': False, 'error': 'Vui lòng nhập đầy đủ thông tin'}), 400
        
        # Xác thực với Cognito
        result = cognito_auth.login(username, password)
        
        if result['success']:
            # Lưu thông tin user vào session
            session['user'] = {
                'username': username,
                'access_token': result['access_token'],
                'id_token': result['id_token'],
                'refresh_token': result.get('refresh_token'),
                'expires_at': datetime.now() + timedelta(seconds=result['expires_in'])
            }
            
            return jsonify({
                'success': True,
                'message': 'Đăng nhập thành công',
                'redirect': '/'
            })
        else:
            return jsonify({'success': False, 'error': result['error']}), 401
            
    except Exception as e:
        logging.error(f"Login error: {e}")
        return jsonify({'success': False, 'error': 'Lỗi hệ thống'}), 500

@app.route('/auth/logout')
def logout():
    """Đăng xuất"""
    try:
        if 'user' in session and 'access_token' in session['user']:
            # Đăng xuất khỏi Cognito
            cognito_auth.logout(session['user']['access_token'])
        
        # Xóa session
        session.clear()
        
        return jsonify({'success': True, 'message': 'Đăng xuất thành công'})
        
    except Exception as e:
        logging.error(f"Logout error: {e}")
        session.clear()
        return jsonify({'success': True, 'message': 'Đăng xuất thành công'})

@app.route('/auth/check_session')
def check_session():
    """Kiểm tra session hiện tại"""
    if 'user' in session:
        # Kiểm tra token có hết hạn chưa
        expires_at = session['user'].get('expires_at')
        if expires_at and datetime.now() < expires_at:
            return jsonify({
                'authenticated': True,
                'user': {
                    'username': session['user']['username']
                }
            })
        else:
            # Token hết hạn, thử refresh
            try:
                refresh_token = session['user'].get('refresh_token')
                if refresh_token:
                    result = cognito_auth.refresh_token(refresh_token)
                    if result['success']:
                        session['user'].update({
                            'access_token': result['access_token'],
                            'id_token': result['id_token'],
                            'expires_at': datetime.now() + timedelta(seconds=result['expires_in'])
                        })
                        return jsonify({
                            'authenticated': True,
                            'user': {
                                'username': session['user']['username']
                            }
                        })
            except Exception as e:
                logging.error(f"Token refresh error: {e}")
            
            # Không thể refresh, xóa session
            session.clear()
    
    return jsonify({'authenticated': False})

@app.route('/auth/register', methods=['POST'])
def register():
    """Đăng ký tài khoản mới"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        
        if not username or not email or not password:
            return jsonify({'success': False, 'error': 'Vui lòng nhập đầy đủ thông tin'}), 400
        
        # Đăng ký với Cognito
        result = cognito_auth.register(username, email, password)
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Register error: {e}")
        return jsonify({'success': False, 'error': 'Lỗi hệ thống'}), 500

@app.route('/auth/confirm_registration', methods=['POST'])
def confirm_registration():
    """Xác nhận đăng ký"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        confirmation_code = data.get('confirmation_code', '').strip()
        
        if not username or not confirmation_code:
            return jsonify({'success': False, 'error': 'Vui lòng nhập đầy đủ thông tin'}), 400
        
        # Xác nhận với Cognito
        result = cognito_auth.confirm_registration(username, confirmation_code)
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Confirm registration error: {e}")
        return jsonify({'success': False, 'error': 'Lỗi hệ thống'}), 500

@app.route('/auth/forgot_password', methods=['POST'])
def forgot_password():
    """Gửi mã reset password"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        
        if not username:
            return jsonify({'success': False, 'error': 'Vui lòng nhập tên đăng nhập'}), 400
        
        # Gửi mã reset với Cognito
        result = cognito_auth.forgot_password(username)
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Forgot password error: {e}")
        return jsonify({'success': False, 'error': 'Lỗi hệ thống'}), 500

@app.route('/auth/confirm_forgot_password', methods=['POST'])
def confirm_forgot_password():
    """Xác nhận reset password"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        confirmation_code = data.get('confirmation_code', '').strip()
        new_password = data.get('new_password', '').strip()
        
        if not username or not confirmation_code or not new_password:
            return jsonify({'success': False, 'error': 'Vui lòng nhập đầy đủ thông tin'}), 400
        
        # Xác nhận reset với Cognito
        result = cognito_auth.confirm_forgot_password(username, confirmation_code, new_password)
        
        return jsonify(result)
        
    except Exception as e:
        logging.error(f"Confirm forgot password error: {e}")
        return jsonify({'success': False, 'error': 'Lỗi hệ thống'}), 500

# ==================== EDIT LINK ONE-TIME USE SYSTEM ====================

def create_edit_link(record_oid):
    """Tạo link edit vĩnh viễn cho record"""
    try:
        # Sử dụng Oid của ThongKeSanLuong làm link_uuid
        link_uuid = str(record_oid)
        
        # Tạo URL với domain production
        base_url = "https://chamcong-ksl.bingoexv.com"
        edit_url = f"{base_url}/dl/{link_uuid}"
        
        logging.info(f"✅ Đã tạo edit link vĩnh viễn: {edit_url} cho record: {record_oid}")
        return edit_url
        
    except Exception as e:
        logging.error(f"❌ Lỗi tạo edit link: {e}")
        return None

def validate_edit_link(link_uuid):
    """Kiểm tra và validate edit link vĩnh viễn"""
    try:
        # Link_uuid chính là Oid của ThongKeSanLuong
        record_oid = link_uuid
        
        # Kiểm tra record có tồn tại trong ThongKeSanLuong không
        conn = get_connection()
        if not conn:
            return None, "Không thể kết nối database"
            
        cursor = conn.cursor()
        
        sql = """
        SELECT Oid FROM ThongKeSanLuong 
        WHERE Oid = ? AND GCRecord IS NULL
        """
        
        cursor.execute(sql, (record_oid,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if not result:
            return None, "Record không tồn tại hoặc đã bị xóa"
        
        # Link vĩnh viễn, không cần kiểm tra IsUsed hay ExpiresAt
        return record_oid, None
        
    except Exception as e:
        logging.error(f"❌ Lỗi validate edit link: {e}")
        return None, str(e)

def mark_link_as_used(link_uuid):
    """Đánh dấu link đã được sử dụng"""
    try:
        conn = get_connection()
        if not conn:
            return False
            
        cursor = conn.cursor()
        
        sql = """
        UPDATE EditLinks 
        SET IsUsed = 1, UsedAt = GETDATE()
        WHERE LinkUUID = ?
        """
        
        cursor.execute(sql, (link_uuid,))
        conn.commit()
        
        cursor.close()
        conn.close()
        
        logging.info(f"✅ Đã đánh dấu link {link_uuid} đã sử dụng")
        return True
        
    except Exception as e:
        logging.error(f"❌ Lỗi đánh dấu link đã sử dụng: {e}")
        return False

@app.route('/dl/<link_uuid>')
def edit_record_page(link_uuid):
    """Trang edit record qua link one-time use"""
    try:
        # Validate link
        record_oid, error_message = validate_edit_link(link_uuid)
        
        if not record_oid:
            return render_template('edit_error.html', 
                                 error=error_message, 
                                 link_uuid=link_uuid)
        
        # Lấy thông tin record
        conn = get_connection()
        if not conn:
            return render_template('edit_error.html', 
                                 error="Không thể kết nối database", 
                                 link_uuid=link_uuid)
            
        cursor = conn.cursor()
        
        # Lấy thông tin record
        sql = """
        SELECT 
            tksl.Oid,
            tksl.NgayThucHien,
            tksl.GhiChu,
            tksl.NguoiThucHienMa,
            h.TrelloID,
            h.HoVaTen,
            tksl.ThanhPhamNew,
            tksl.SoLuongGhiChep,
            tksl.SoLuong,
            tksl.SoNguoiTrongNhom,
            tksl.DonGia,
            tksl.CongDoan,
            cdsxtp.TenCongDoan
        FROM ThongKeSanLuong tksl
        LEFT JOIN Humans h ON tksl.NguoiThucHienMa = h.Oid
        LEFT JOIN CongDoanSanXuatThanhPham cdsxtp ON tksl.CongDoan = cdsxtp.Oid
        WHERE tksl.Oid = ? AND tksl.GCRecord IS NULL
        """
        
        cursor.execute(sql, (record_oid,))
        result = cursor.fetchone()
        
        if not result:
            cursor.close()
            conn.close()
            return render_template('edit_error.html', 
                                 error="Không tìm thấy record", 
                                 link_uuid=link_uuid)
        
        # Parse kết quả
        oid, ngay_thuc_hien, ghi_chu, nguoi_thuc_hien_ma, trello_id, ho_va_ten, thanh_pham_new, so_luong_ghichep, so_luong, so_nguoi_trong_nhom, don_gia, cong_doan, ten_cong_doan = result
        
        # Chuyển đổi tên thành phẩm
        thanh_pham_display = convert_thanh_pham_to_name(thanh_pham_new)
        
        record_data = {
            'oid': str(oid),
            'ngay_thuc_hien': ngay_thuc_hien.strftime('%Y-%m-%d %H:%M:%S') if ngay_thuc_hien else '',
            'ghi_chu': str(ghi_chu) if ghi_chu else '',
            'nguoi_thuc_hien_ma': str(nguoi_thuc_hien_ma) if nguoi_thuc_hien_ma else '',
            'trello_id': str(trello_id) if trello_id else '',
            'ho_va_ten': str(ho_va_ten) if ho_va_ten else '',
            'thanh_pham': thanh_pham_display,
            'thanh_pham_original': str(thanh_pham_new) if thanh_pham_new else '',
            'so_luong_ghichep': float(so_luong_ghichep) if so_luong_ghichep is not None else 0.0,
            'so_luong': int(so_luong) if so_luong is not None else 0,
            'so_nguoi_trong_nhom': int(so_nguoi_trong_nhom) if so_nguoi_trong_nhom is not None else 0,
            'don_gia': float(don_gia) if don_gia is not None else 0,
            'cong_doan': str(ten_cong_doan) if ten_cong_doan else '',
            'cong_doan_original': str(cong_doan) if cong_doan else ''
        }
        
        cursor.close()
        conn.close()
        
        return render_template('edit_record.html', 
                             record=record_data, 
                             link_uuid=link_uuid)
        
    except Exception as e:
        logging.error(f"❌ Lỗi trang edit record: {e}")
        return render_template('edit_error.html', 
                             error=str(e), 
                             link_uuid=link_uuid)

@app.route('/api/edit_link/update', methods=['POST'])
def update_record_via_link():
    """API cập nhật record qua edit link"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Không có dữ liệu'}), 400
        
        link_uuid = data.get('link_uuid')
        ghi_chu = data.get('ghi_chu')
        thanh_pham = data.get('thanh_pham')
        so_luong_ghichep = data.get('so_luong_ghichep')
        so_nguoi_trong_nhom = data.get('so_nguoi_trong_nhom')
        cong_doan = data.get('cong_doan')
        
        if not link_uuid:
            return jsonify({'error': 'Thiếu link UUID'}), 400
        
        # Validate link
        record_oid, error_message = validate_edit_link(link_uuid)
        
        if not record_oid:
            return jsonify({'error': error_message}), 400
        
        # Cập nhật record
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        # SQL update
        sql = """
        UPDATE ThongKeSanLuong 
        SET 
            GhiChu = ?,
            ThanhPhamNew = ?,
            SoLuongGhiChep = ?,
            SoNguoiTrongNhom = ?,
            CongDoan = ?
        WHERE Oid = ? AND GCRecord IS NULL
        """
        
        # Chuyển đổi dữ liệu
        so_luong_ghichep_float = float(so_luong_ghichep) if so_luong_ghichep else None
        so_nguoi_trong_nhom_int = int(so_nguoi_trong_nhom) if so_nguoi_trong_nhom else None
        
        # Xử lý GUID
        thanh_pham_guid = None
        if thanh_pham is not None and thanh_pham != '' and str(thanh_pham).strip() != '':
            thanh_pham_str = str(thanh_pham).strip()
            guid_pattern = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
            if guid_pattern.match(thanh_pham_str):
                thanh_pham_guid = thanh_pham_str
        
        cong_doan_guid = None
        if cong_doan is not None and cong_doan != '' and str(cong_doan).strip() != '':
            cong_doan_str = str(cong_doan).strip()
            guid_pattern = re.compile(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$')
            if guid_pattern.match(cong_doan_str):
                cong_doan_guid = cong_doan_str
        
        # Thực hiện update
        cursor.execute(sql, (
            ghi_chu,
            thanh_pham_guid,
            so_luong_ghichep_float,
            so_nguoi_trong_nhom_int,
            cong_doan_guid,
            record_oid
        ))
        
        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Không tìm thấy record để cập nhật'}), 404
        
        # Link vĩnh viễn, không cần đánh dấu đã sử dụng
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': 'Cập nhật thành công',
            'record_oid': record_oid
        })
        
    except Exception as e:
        logging.error(f"❌ Lỗi cập nhật record qua link: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/create_edit_link/<record_oid>')
@require_auth
def create_edit_link_api(record_oid):
    """API tạo edit link cho record"""
    try:
        # Kiểm tra record có tồn tại không
        conn = get_connection()
        if not conn:
            return jsonify({'error': 'Không thể kết nối database'}), 500
            
        cursor = conn.cursor()
        
        sql = """
        SELECT Oid FROM ThongKeSanLuong 
        WHERE Oid = ? AND GCRecord IS NULL
        """
        
        cursor.execute(sql, (record_oid,))
        result = cursor.fetchone()
        
        if not result:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Không tìm thấy record'}), 404
        
        cursor.close()
        conn.close()
        
        # Tạo edit link
        edit_url = create_edit_link(record_oid)
        
        if not edit_url:
            return jsonify({'error': 'Không thể tạo edit link'}), 500
        
        return jsonify({
            'success': True,
            'edit_url': edit_url,
            'record_oid': record_oid
        })
        
    except Exception as e:
        logging.error(f"❌ Lỗi tạo edit link API: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Tạo thư mục templates nếu chưa có
    os.makedirs('templates', exist_ok=True)
    
    print(f"🌐 Web server đang khởi động...")
    print(f"📊 Database: {MSSQL_HOST}/{MSSQL_DATA}")
    print(f"🪣 S3 Bucket: {S3_BUCKET}")
    print(f"🌍 Region: {AWS_REGION}")
    print(f"🔗 Truy cập: http://localhost:5000")
    
    app.run(host='0.0.0.0', port=5000, debug=True) 