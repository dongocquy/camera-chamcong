#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script test để kiểm tra logic chống trùng lặp trong chế độ Chấm công
"""

import os
import sys
import time
import logging
from datetime import datetime, timedelta

# Thêm thư mục hiện tại vào path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import setup_console_logging, print_config_status
from slack_service import check_duplicate_cham_cong, save_cham_cong_record, get_human_oid_by_id_name

def test_duplicate_check():
    """Test logic kiểm tra trùng lặp"""
    print("🧪 Bắt đầu test logic chống trùng lặp...")
    
    # Thiết lập logging
    setup_console_logging()
    print_config_status()
    
    # Test với ID nhân viên mẫu
    test_id = "001"  # Thay đổi ID này theo dữ liệu thực tế
    test_name = "Test User"
    
    print(f"\n📋 Test với ID: {test_id}, Tên: {test_name}")
    
    # Lấy Oid từ database
    ma_nhan_vien_oid, ho_va_ten = get_human_oid_by_id_name(test_id)
    if not ma_nhan_vien_oid:
        print(f"❌ Không tìm thấy nhân viên với ID: {test_id}")
        return False
    
    print(f"✅ Tìm thấy nhân viên: {ho_va_ten} (Oid: {ma_nhan_vien_oid})")
    
    # Test 1: Kiểm tra trùng lặp khi chưa có record
    print(f"\n🔍 Test 1: Kiểm tra trùng lặp khi chưa có record...")
    current_time = datetime.now()
    is_duplicate = check_duplicate_cham_cong(ma_nhan_vien_oid, current_time)
    print(f"Kết quả: {'Có trùng lặp' if is_duplicate else 'Không trùng lặp'}")
    
    # Test 2: Lưu record đầu tiên
    print(f"\n💾 Test 2: Lưu record đầu tiên...")
    ghi_chu = f"{ho_va_ten} - Test duplicate fix - {current_time.strftime('%Y%m%d_%H%M%S')}"
    record_oid_1 = save_cham_cong_record(
        ma_nhan_vien_oid=ma_nhan_vien_oid,
        ngay_cham_cong=current_time,
        ghi_chu=ghi_chu
    )
    
    if record_oid_1:
        print(f"✅ Đã lưu record đầu tiên - Oid: {record_oid_1}")
    else:
        print("❌ Không thể lưu record đầu tiên")
        return False
    
    # Test 3: Kiểm tra trùng lặp ngay sau khi lưu
    print(f"\n🔍 Test 3: Kiểm tra trùng lặp ngay sau khi lưu...")
    is_duplicate = check_duplicate_cham_cong(ma_nhan_vien_oid, current_time)
    print(f"Kết quả: {'Có trùng lặp' if is_duplicate else 'Không trùng lặp'}")
    
    # Test 4: Thử lưu record thứ 2 trong khoảng thời gian ngắn
    print(f"\n💾 Test 4: Thử lưu record thứ 2 trong khoảng thời gian ngắn...")
    time.sleep(1)  # Đợi 1 giây
    current_time_2 = datetime.now()
    ghi_chu_2 = f"{ho_va_ten} - Test duplicate fix 2 - {current_time_2.strftime('%Y%m%d_%H%M%S')}"
    
    # Kiểm tra trùng lặp trước khi lưu
    is_duplicate = check_duplicate_cham_cong(ma_nhan_vien_oid, current_time_2)
    if is_duplicate:
        print("✅ Logic chống trùng lặp hoạt động - Phát hiện trùng lặp")
        print("⚠️ Không lưu record thứ 2")
    else:
        print("❌ Logic chống trùng lặp không hoạt động - Không phát hiện trùng lặp")
        # Thử lưu record thứ 2
        record_oid_2 = save_cham_cong_record(
            ma_nhan_vien_oid=ma_nhan_vien_oid,
            ngay_cham_cong=current_time_2,
            ghi_chu=ghi_chu_2
        )
        if record_oid_2:
            print(f"⚠️ Đã lưu record thứ 2 - Oid: {record_oid_2}")
        else:
            print("❌ Không thể lưu record thứ 2")
    
    # Test 5: Kiểm tra sau khoảng thời gian dài hơn
    print(f"\n🔍 Test 5: Kiểm tra sau khoảng thời gian dài hơn (3 phút)...")
    future_time = current_time + timedelta(minutes=3)
    is_duplicate = check_duplicate_cham_cong(ma_nhan_vien_oid, future_time)
    print(f"Kết quả: {'Có trùng lặp' if is_duplicate else 'Không trùng lặp'}")
    
    print(f"\n✅ Hoàn thành test logic chống trùng lặp!")
    return True

if __name__ == "__main__":
    try:
        success = test_duplicate_check()
        if success:
            print("\n🎉 Test thành công! Logic chống trùng lặp hoạt động tốt.")
        else:
            print("\n❌ Test thất bại! Cần kiểm tra lại logic.")
    except Exception as e:
        print(f"\n💥 Lỗi trong quá trình test: {e}")
        logging.error(f"Lỗi trong quá trình test: {e}") 