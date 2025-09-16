import os
import time
import requests
import logging
import tenacity
import pyodbc
import uuid
from datetime import datetime, timedelta
from aws_services import upload_to_s3
from config import S3_BUCKET, S3_PREFIX_CHAMCONG, S3_PREFIX_KSL, MSSQL_HOST, MSSQL_USER, MSSQL_PASS, MSSQL_DATA
from performance_monitor import performance_monitor

def get_human_oid_by_id_name(id_name):
    """Lấy Oid từ table Humans dựa trên TrelloID (ID gương mặt)"""
    try:
        # Tạo connection string
        connection_string = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={MSSQL_HOST};DATABASE={MSSQL_DATA};UID={MSSQL_USER};PWD={MSSQL_PASS}"
        
        # Kết nối database
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Query để lấy Oid từ Humans table dựa trên TrelloID
        query = """
        SELECT Oid, HoVaTen, TrelloID, HumanCode 
        FROM Humans 
        WHERE TrelloID = ? AND GCRecord IS NULL AND OutOfWork = 0
        """
        
        cursor.execute(query, (id_name,))
        result = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        if result:
            oid, ho_va_ten, trello_id, human_code = result
            print(f"✅ Tìm thấy nhân viên: {ho_va_ten} (TrelloID: {trello_id}, HumanCode: {human_code}, Oid: {oid})")
            return oid, ho_va_ten
        else:
            print(f"❌ Không tìm thấy nhân viên với TrelloID: {id_name}")
            return None, None
            
    except Exception as e:
        print(f"❌ Lỗi query database: {e}")
        logging.error(f"Lỗi query database: {e}")
        return None, None

def check_duplicate_cham_cong(ma_nhan_vien_oid, ngay_cham_cong, time_window_minutes=2):
    """Kiểm tra xem đã có record chấm công trong khoảng thời gian gần đây chưa"""
    try:
        # Tạo connection string
        connection_string = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={MSSQL_HOST};DATABASE={MSSQL_DATA};UID={MSSQL_USER};PWD={MSSQL_PASS}"
        
        # Kết nối database
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Tính thời gian bắt đầu và kết thúc của cửa sổ thời gian
        start_time = ngay_cham_cong - timedelta(minutes=time_window_minutes)
        end_time = ngay_cham_cong + timedelta(minutes=time_window_minutes)
        
        # Kiểm tra record trùng lặp
        check_query = """
        SELECT COUNT(*) FROM BO_BangChamCong 
        WHERE MaNhanVien = ? 
        AND NgayChamCong BETWEEN ? AND ?
        AND CreateBy = 'FaceRecognition'
        """
        
        cursor.execute(check_query, (ma_nhan_vien_oid, start_time, end_time))
        result = cursor.fetchone()
        count = result[0] if result else 0
        
        cursor.close()
        conn.close()
        
        if count > 0:
            print(f"⚠️ Phát hiện {count} record chấm công trùng lặp trong khoảng {time_window_minutes} phút")
            logging.warning(f"Phát hiện {count} record chấm công trùng lặp trong khoảng {time_window_minutes} phút")
            return True
        else:
            return False
        
    except Exception as e:
        print(f"❌ Lỗi kiểm tra trùng lặp chấm công: {e}")
        logging.error(f"Lỗi kiểm tra trùng lặp chấm công: {e}")
        return False

def save_cham_cong_record(ma_nhan_vien_oid, ngay_cham_cong, ghi_chu, ten_report="Face Recognition System"):
    """Lưu record chấm công vào table BO_BangChamCong"""
    try:
        # Tạo connection string
        connection_string = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={MSSQL_HOST};DATABASE={MSSQL_DATA};UID={MSSQL_USER};PWD={MSSQL_PASS}"
        
        # Kết nối database
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Chuẩn hóa GUID
        ma_nhan_vien_guid = str(ma_nhan_vien_oid).strip()
        if not (ma_nhan_vien_guid and len(ma_nhan_vien_guid) == 36 and ma_nhan_vien_guid.count('-') == 4):
            print(f"❌ MaNhanVien GUID không hợp lệ: {ma_nhan_vien_guid}")
            return None
        
        # Lấy thời gian hiện tại
        current_time = datetime.now()
        
        # Tạo Oid mới cho record
        oid = str(uuid.uuid4())
        
        # Insert chuẩn với parameter binding
        insert_query = """
        INSERT INTO BO_BangChamCong (
            Oid, MaNhanVien, NgayChamCong, GhiChu, TenReport, 
            CreateAt, ObjectOwner, CreateBy, ChuKy, Prefix
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = (
            oid,                    # Oid (uniqueidentifier)
            ma_nhan_vien_guid,      # MaNhanVien (uniqueidentifier, string 36 ký tự)
            ngay_cham_cong,         # NgayChamCong (datetime)
            ghi_chu,                # GhiChu (nvarchar)
            ten_report,             # TenReport (nvarchar)
            current_time,           # CreateAt (datetime)
            None,                   # ObjectOwner (uniqueidentifier, có thể None)
            'FaceRecognition',      # CreateBy (nvarchar)
            1,                      # ChuKy (int)
            'CC'                    # Prefix (nvarchar)
        )
        
        print(f"📝 Đang lưu chấm công với params: {params}")
        
        cursor.execute(insert_query, params)
        conn.commit()
        
        cursor.close()
        conn.close()
        
        print(f"✅ Đã lưu chấm công thành công - Oid: {oid}")
        logging.info(f"Đã lưu chấm công thành công - Oid: {oid}")
        return oid
        
    except Exception as e:
        print(f"❌ Lỗi lưu chấm công: {e}")
        logging.error(f"Lỗi lưu chấm công: {e}")
        return None

def save_thong_ke_san_luong_record(ma_nhan_vien_oid, ngay_thuc_hien, ghi_chu, s3_image_name):
    """Lưu record vào bảng ThongKeSanLuong cho chế độ cân sản lượng"""
    try:
        # Tạo connection string
        connection_string = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={MSSQL_HOST};DATABASE={MSSQL_DATA};UID={MSSQL_USER};PWD={MSSQL_PASS}"
        
        # Kết nối database
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        
        # Tạo Oid mới cho record
        oid = str(uuid.uuid4())
        
        # Giữ nguyên ghi chú gốc, không thêm S3 URL vào
        # S3 URL sẽ được tạo lại từ tên file ảnh khi cần hiển thị
        
        # Insert vào ThongKeSanLuong
        insert_query = """
        INSERT INTO ThongKeSanLuong (
            Oid, NgayThucHien, GhiChu, NguoiThucHienMa, ThanhPhamNew, 
            SoLuongGhiChep, SoLuong, SoNguoiTrongNhom, DonGia, CongDoan, S3Object
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = (
            oid,                    # Oid (uniqueidentifier)
            ngay_thuc_hien,         # NgayThucHien (datetime)
            ghi_chu,                # GhiChu (nvarchar) - giữ nguyên ghi chú gốc
            ma_nhan_vien_oid,       # NguoiThucHienMa (uniqueidentifier)
            None,                   # ThanhPhamNew (uniqueidentifier, để trống)
            0.0,                    # SoLuongGhiChep (float, mặc định 0)
            0,                      # SoLuong (int, mặc định 0)
            1,                      # SoNguoiTrongNhom (int, mặc định 1)
            0.0,                    # DonGia (float, mặc định 0)
            None,                   # CongDoan (uniqueidentifier, để trống)
            s3_image_name           # S3Object (nvarchar) - thông tin 2 ảnh
        )
        
        print(f"📝 Đang lưu ThongKeSanLuong với params: {params}")
        
        cursor.execute(insert_query, params)
        conn.commit()
        
        cursor.close()
        conn.close()
        
        print(f"✅ Đã lưu ThongKeSanLuong thành công - Oid: {oid}")
        logging.info(f"Đã lưu ThongKeSanLuong thành công - Oid: {oid}")
        return oid
        
    except Exception as e:
        print(f"❌ Lỗi lưu ThongKeSanLuong: {e}")
        logging.error(f"Lỗi lưu ThongKeSanLuong: {e}")
        return None

def create_edit_link_for_record(record_oid, base_url):
    """Tạo edit link vĩnh viễn cho record ThongKeSanLuong"""
    try:
        # Sử dụng Oid của ThongKeSanLuong làm link_uuid
        link_uuid = str(record_oid)
        
        # Tạo URL
        edit_url = f"{base_url}/dl/{link_uuid}"
        
        print(f"✅ Đã tạo edit link vĩnh viễn: {edit_url} cho record: {record_oid}")
        logging.info(f"Đã tạo edit link vĩnh viễn: {edit_url} cho record: {record_oid}")
        return edit_url
        
    except Exception as e:
        print(f"❌ Lỗi tạo edit link: {e}")
        logging.error(f"Lỗi tạo edit link: {e}")
        return None

@tenacity.retry(stop=tenacity.stop_after_attempt(3), wait=tenacity.wait_exponential(multiplier=1, min=4, max=10),
                retry=tenacity.retry_if_exception_type((requests.exceptions.RequestException, TimeoutError)))
def send_images_to_slack(image_paths, channel_id, name, timestamp, id_name, slack_bot_token, mode):
    """Gửi 1 hoặc nhiều ảnh lên Slack với retry và lưu chấm công (hàm thống nhất)"""
    performance_monitor.start_timer('slack_upload')
    print(f"🚀 Bắt đầu gửi {len(image_paths)} ảnh lên Slack")
    logging.info(f"Bắt đầu gửi {len(image_paths)} ảnh lên Slack")
    
    try:
        if not slack_bot_token or not channel_id:
            print(f"⚠️ SLACK_BOT_TOKEN hoặc {'CHANNEL_ID' if mode == 'Chấm công' else 'CHANNEL_ID_KSL'} không được cấu hình")
            logging.warning(f"SLACK_BOT_TOKEN hoặc {'CHANNEL_ID' if mode == 'Chấm công' else 'CHANNEL_ID_KSL'} không được cấu hình")
            performance_monitor.end_timer('slack_upload')
            return False
            
        # Kiểm tra tất cả ảnh tồn tại
        for image_path in image_paths:
            if not os.path.exists(image_path):
                print(f"❌ Tệp ảnh không tồn tại: {image_path}")
                logging.error(f"Tệp ảnh không tồn tại: {image_path}")
                performance_monitor.end_timer('slack_upload')
                return False

        # Chọn S3 prefix dựa trên chế độ
        s3_prefix = S3_PREFIX_CHAMCONG if mode == "Chấm công" else S3_PREFIX_KSL

        # Tải tất cả ảnh lên S3 và lấy presigned URL
        s3_urls = []
        for image_path in image_paths:
            s3_url = upload_to_s3(image_path, S3_BUCKET, s3_prefix, name, mode, id_name)
            if not s3_url:
                print(f"❌ Không thể tải ảnh lên S3 hoặc tạo presigned URL: {image_path}")
                logging.error(f"Không thể tải ảnh lên S3 hoặc tạo presigned URL: {image_path}")
                performance_monitor.end_timer('slack_upload')
                return False
            s3_urls.append(s3_url)

        formatted_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))
        
        # Tạo message với tất cả ảnh
        if len(s3_urls) == 1:
            message = f"{name} ({id_name}) đã {'chấm công' if mode == 'Chấm công' else 'cân sản phẩm'} thành công vào lúc {formatted_time}\nẢnh: {s3_urls[0]}"
        else:
            message = f"{name} ({id_name}) đã {'chấm công' if mode == 'Chấm công' else 'cân sản phẩm'} thành công vào lúc {formatted_time}"
            for i, s3_url in enumerate(s3_urls):
                message += f"\nẢnh {i+1}: {s3_url}"
        
        print(f"📝 Tin nhắn Slack: {message}")
        logging.info(f"Tin nhắn Slack: {message}")

        # Lưu vào database tùy theo chế độ
        record_oid = None
        edit_url = None
        
        # Lấy Oid từ Humans table
        ma_nhan_vien_oid, ho_va_ten = get_human_oid_by_id_name(id_name)
        
        if ma_nhan_vien_oid:
            # Tạo ghi chú
            image_filename = os.path.basename(image_paths[0])
            if len(image_paths) > 1:
                ghi_chu = f"{ho_va_ten} - Dual camera capture - {image_filename}"
            else:
                ghi_chu = f"{ho_va_ten} - {image_filename}"
            
            if mode == "Chấm công":
                # Kiểm tra trùng lặp
                if check_duplicate_cham_cong(ma_nhan_vien_oid, datetime.fromtimestamp(timestamp)):
                    message += "\n⚠️ Đã có record chấm công trùng lặp"
                    print("⚠️ Đã có record chấm công trùng lặp")
                else:
                    # Lưu vào BO_BangChamCong
                    record_oid = save_cham_cong_record(
                        ma_nhan_vien_oid=ma_nhan_vien_oid,
                        ngay_cham_cong=datetime.fromtimestamp(timestamp),
                        ghi_chu=ghi_chu
                    )
                    
                    if record_oid:
                        message += f"\n📊 Đã lưu chấm công - Record ID: {record_oid}"
                        print(f"✅ Đã lưu chấm công vào database - Oid: {record_oid}")
                    else:
                        message += "\n⚠️ Không thể lưu chấm công vào database"
                        print("⚠️ Không thể lưu chấm công vào database")
            else:
                # Chế độ cân sản lượng - lưu vào ThongKeSanLuong
                if len(image_paths) > 1:
                    # Tạo thông tin nhiều ảnh cho cột S3Object
                    s3_image_names = []
                    for image_path in image_paths:
                        s3_image_names.append(os.path.basename(image_path))
                    s3_image_name = " - ".join([f"ksl/{name}" for name in s3_image_names])
                else:
                    s3_image_name = os.path.basename(image_paths[0])
                
                record_oid = save_thong_ke_san_luong_record(
                    ma_nhan_vien_oid=ma_nhan_vien_oid,
                    ngay_thuc_hien=datetime.fromtimestamp(timestamp),
                    ghi_chu=ghi_chu,
                    s3_image_name=s3_image_name
                )
                
                if record_oid:
                    # Tạo edit link cho Slack với domain thực tế
                    slack_base_url = "https://chamcong-ksl.bingoexv.com"  # Domain thực tế cho Slack
                    edit_url = create_edit_link_for_record(record_oid, slack_base_url)
                    
                    if edit_url:
                        message += f"\n📊 Đã lưu sản lượng - Record ID: {record_oid}"
                        message += f"\n✏️ <{edit_url}|Chỉnh sửa bản ghi>"
                        print(f"✅ Đã lưu sản lượng và tạo edit link vĩnh viễn cho Slack: {edit_url}")
                    else:
                        message += f"\n📊 Đã lưu sản lượng - Record ID: {record_oid}"
                        message += "\n⚠️ Không thể tạo link chỉnh sửa"
                        print(f"✅ Đã lưu sản lượng nhưng không tạo được edit link")
                else:
                    message += "\n⚠️ Không thể lưu sản lượng vào database"
                    print("⚠️ Không thể lưu sản lượng vào database")
        else:
            message += f"\n⚠️ Không tìm thấy nhân viên với ID: {id_name}"
            print(f"⚠️ Không tìm thấy nhân viên với ID: {id_name}")

        # Gửi tin nhắn với presigned URL lên Slack
        performance_monitor.start_timer('slack_api_call')
        
        headers = {"Authorization": f"Bearer {slack_bot_token}", "Content-Type": "application/json"}
        payload = {
            "channel": channel_id,
            "text": message
        }
        response = requests.post("https://slack.com/api/chat.postMessage", headers=headers, json=payload, timeout=30)
        api_call_time = performance_monitor.end_timer('slack_api_call')
        response_json = response.json()
        
        if response.ok and response_json.get("ok"):
            # Nếu có record_oid, tạo thread với thông tin chi tiết
            if record_oid and mode == "Chấm công":
                thread_message = f"📋 Chi tiết chấm công:\n• Nhân viên: {name} ({id_name})\n• Thời gian: {formatted_time}\n• Database Record ID: {record_oid}"
                
                thread_payload = {
                    "channel": channel_id,
                    "thread_ts": response_json.get("ts"),
                    "text": thread_message
                }
                
                thread_headers = {"Authorization": f"Bearer {slack_bot_token}", "Content-Type": "application/json"}
                thread_response = requests.post("https://slack.com/api/chat.postMessage", headers=thread_headers, json=thread_payload, timeout=30)
                if thread_response.ok and thread_response.json().get("ok"):
                    print(f"✅ Đã tạo thread thành công")
                    logging.info(f"Đã tạo thread thành công")
                else:
                    print(f"⚠️ Không thể tạo thread: {thread_response.json()}")
                    logging.warning(f"Không thể tạo thread: {thread_response.json()}")
            
            total_time = performance_monitor.end_timer('slack_upload')
            print(f"✅ Gửi {len(image_paths)} ảnh Slack thành công: {message} (API call: {api_call_time:.3f}s, Total: {total_time:.3f}s)")
            logging.info(f"Gửi {len(image_paths)} ảnh Slack thành công: {message} (API call: {api_call_time:.3f}s, Total: {total_time:.3f}s)")
            return True
        else:
            performance_monitor.end_timer('slack_upload')
            print(f"❌ Lỗi gửi tin nhắn Slack: {response.status_code} - {response_json}")
            logging.error(f"Lỗi gửi tin nhắn Slack: {response.status_code} - {response_json}")
            return False
            
    except Exception as e:
        performance_monitor.end_timer('slack_upload')
        print(f"❌ Lỗi gửi {len(image_paths)} ảnh lên Slack: {e}")
        logging.error(f"Lỗi gửi {len(image_paths)} ảnh lên Slack: {e}")
        raise
    finally:
        # Xóa tất cả ảnh tạm thời
        for image_path in image_paths:
            try:
                if os.path.exists(image_path):
                    os.remove(image_path)
                    print(f"🗑️ Đã xóa ảnh tạm thời: {image_path}")
                    logging.info(f"Đã xóa ảnh tạm thời: {image_path}")
            except Exception as e:
                print(f"⚠️ Lỗi xóa ảnh tạm thời {image_path}: {e}")
                logging.warning(f"Lỗi xóa ảnh tạm thời {image_path}: {e}") 

def upload_image_to_slack(image_path, channel_id, name, timestamp, id_name, slack_bot_token, mode):
    """Wrapper function để tương thích ngược - gọi send_images_to_slack với 1 ảnh"""
    return send_images_to_slack([image_path], channel_id, name, timestamp, id_name, slack_bot_token, mode) 