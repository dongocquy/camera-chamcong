"""
Module quản lý việc xóa ảnh debug cũ trong thư mục debug_frames/
"""

import os
import time
import logging
from datetime import datetime, timedelta
from config import DEBUG_FRAME_DIR, debug_log

def cleanup_old_debug_frames(days_old=2):
    """
    Xóa các ảnh debug cũ hơn số ngày được chỉ định
    
    Args:
        days_old (int): Số ngày cũ để xóa (mặc định 2 ngày)
    
    Returns:
        tuple: (số file đã xóa, tổng dung lượng đã giải phóng)
    """
    if not os.path.exists(DEBUG_FRAME_DIR):
        debug_log(f"Thư mục {DEBUG_FRAME_DIR} không tồn tại")
        return 0, 0
    
    try:
        # Tính thời gian cutoff (2 ngày trước)
        cutoff_time = time.time() - (days_old * 24 * 60 * 60)
        cutoff_datetime = datetime.fromtimestamp(cutoff_time)
        
        debug_log(f"🧹 Bắt đầu cleanup ảnh debug cũ hơn {days_old} ngày (trước {cutoff_datetime.strftime('%Y-%m-%d %H:%M:%S')})")
        
        deleted_count = 0
        freed_space = 0
        
        # Lấy danh sách tất cả file trong thư mục debug_frames
        files = os.listdir(DEBUG_FRAME_DIR)
        
        for filename in files:
            file_path = os.path.join(DEBUG_FRAME_DIR, filename)
            
            # Chỉ xử lý file (không phải thư mục)
            if os.path.isfile(file_path):
                try:
                    # Lấy thời gian tạo file
                    file_creation_time = os.path.getctime(file_path)
                    file_size = os.path.getsize(file_path)
                    
                    # Kiểm tra nếu file cũ hơn cutoff_time
                    if file_creation_time < cutoff_time:
                        # Xóa file
                        os.remove(file_path)
                        deleted_count += 1
                        freed_space += file_size
                        
                        debug_log(f"🗑️ Đã xóa file cũ: {filename} ({file_size / 1024:.2f} KB)")
                        
                except Exception as e:
                    debug_log(f"⚠️ Lỗi khi xử lý file {filename}: {e}")
                    logging.warning(f"Lỗi khi xử lý file {filename}: {e}")
        
        # Log kết quả
        freed_space_mb = freed_space / (1024 * 1024)
        debug_log(f"✅ Hoàn thành cleanup: đã xóa {deleted_count} file, giải phóng {freed_space_mb:.2f} MB")
        
        if deleted_count > 0:
            logging.info(f"Cleanup debug frames: đã xóa {deleted_count} file cũ, giải phóng {freed_space_mb:.2f} MB")
        
        return deleted_count, freed_space
        
    except Exception as e:
        debug_log(f"❌ Lỗi trong quá trình cleanup: {e}")
        logging.error(f"Lỗi trong quá trình cleanup debug frames: {e}")
        return 0, 0

def get_debug_frames_info():
    """
    Lấy thông tin về thư mục debug_frames
    
    Returns:
        dict: Thông tin về số file, tổng dung lượng, file cũ nhất và mới nhất
    """
    if not os.path.exists(DEBUG_FRAME_DIR):
        return {
            'total_files': 0,
            'total_size_mb': 0,
            'oldest_file': None,
            'newest_file': None,
            'files_older_than_2_days': 0
        }
    
    try:
        files = os.listdir(DEBUG_FRAME_DIR)
        file_info = []
        cutoff_time = time.time() - (2 * 24 * 60 * 60)  # 2 ngày trước
        
        for filename in files:
            file_path = os.path.join(DEBUG_FRAME_DIR, filename)
            if os.path.isfile(file_path):
                file_creation_time = os.path.getctime(file_path)
                file_size = os.path.getsize(file_path)
                file_info.append({
                    'name': filename,
                    'creation_time': file_creation_time,
                    'size': file_size,
                    'is_old': file_creation_time < cutoff_time
                })
        
        if not file_info:
            return {
                'total_files': 0,
                'total_size_mb': 0,
                'oldest_file': None,
                'newest_file': None,
                'files_older_than_2_days': 0
            }
        
        # Sắp xếp theo thời gian tạo
        file_info.sort(key=lambda x: x['creation_time'])
        
        total_size = sum(f['size'] for f in file_info)
        old_files_count = sum(1 for f in file_info if f['is_old'])
        
        return {
            'total_files': len(file_info),
            'total_size_mb': total_size / (1024 * 1024),
            'oldest_file': file_info[0]['name'] if file_info else None,
            'newest_file': file_info[-1]['name'] if file_info else None,
            'files_older_than_2_days': old_files_count
        }
        
    except Exception as e:
        debug_log(f"❌ Lỗi khi lấy thông tin debug frames: {e}")
        logging.error(f"Lỗi khi lấy thông tin debug frames: {e}")
        return {
            'total_files': 0,
            'total_size_mb': 0,
            'oldest_file': None,
            'newest_file': None,
            'files_older_than_2_days': 0
        }

def schedule_cleanup():
    """
    Chạy cleanup theo lịch trình (có thể được gọi định kỳ)
    """
    try:
        info_before = get_debug_frames_info()
        debug_log(f"📊 Trước cleanup: {info_before['total_files']} file, {info_before['total_size_mb']:.2f} MB, {info_before['files_older_than_2_days']} file cũ")
        
        deleted_count, freed_space = cleanup_old_debug_frames()
        
        info_after = get_debug_frames_info()
        debug_log(f"📊 Sau cleanup: {info_after['total_files']} file, {info_after['total_size_mb']:.2f} MB")
        
        return {
            'deleted_count': deleted_count,
            'freed_space_mb': freed_space / (1024 * 1024),
            'files_before': info_before['total_files'],
            'files_after': info_after['total_files']
        }
        
    except Exception as e:
        debug_log(f"❌ Lỗi trong schedule_cleanup: {e}")
        logging.error(f"Lỗi trong schedule_cleanup: {e}")
        return None

if __name__ == "__main__":
    # Test chức năng cleanup
    print("🧪 Test chức năng cleanup debug frames...")
    
    # Hiển thị thông tin trước khi cleanup
    info = get_debug_frames_info()
    print(f"📊 Thông tin debug_frames:")
    print(f"   - Tổng số file: {info['total_files']}")
    print(f"   - Tổng dung lượng: {info['total_size_mb']:.2f} MB")
    print(f"   - File cũ hơn 2 ngày: {info['files_older_than_2_days']}")
    print(f"   - File cũ nhất: {info['oldest_file']}")
    print(f"   - File mới nhất: {info['newest_file']}")
    
    # Chạy cleanup
    result = schedule_cleanup()
    if result:
        print(f"✅ Cleanup hoàn thành:")
        print(f"   - Đã xóa: {result['deleted_count']} file")
        print(f"   - Giải phóng: {result['freed_space_mb']:.2f} MB")
        print(f"   - File trước: {result['files_before']}")
        print(f"   - File sau: {result['files_after']}")
    else:
        print("❌ Cleanup thất bại")
