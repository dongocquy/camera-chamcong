import time
import hashlib
import cv2
import numpy as np
from threading import Lock
from config import RECOGNIZED_FACE_TIMEOUT
import logging

class FaceCache:
    def __init__(self, cache_duration=10):
        """
        Cache nhận diện khuôn mặt
        cache_duration: Thời gian cache (giây)
        """
        self.cache = {}
        self.cache_duration = cache_duration
        self.lock = Lock()
    
    def _get_face_hash(self, face_img):
        """Tạo hash cho ảnh khuôn mặt"""
        # Resize về kích thước cố định để hash ổn định
        face_resized = cv2.resize(face_img, (64, 64))
        # Chuyển sang grayscale để giảm ảnh hưởng của ánh sáng
        face_gray = cv2.cvtColor(face_resized, cv2.COLOR_RGB2GRAY)
        # Tạo hash
        return hashlib.md5(face_gray.tobytes()).hexdigest()
    
    def get_cached_result(self, rgb_frame, location):
        """Lấy kết quả từ cache nếu có"""
        top, right, bottom, left = location
        face_img = rgb_frame[top:bottom, left:right]
        face_hash = self._get_face_hash(face_img)
        
        with self.lock:
            if face_hash in self.cache:
                cached_data = self.cache[face_hash]
                if time.time() - cached_data['timestamp'] < self.cache_duration:
                    return cached_data['result']
                else:
                    # Xóa cache hết hạn
                    del self.cache[face_hash]
        return None
    
    def cache_result(self, rgb_frame, location, result):
        """Lưu kết quả vào cache"""
        top, right, bottom, left = location
        face_img = rgb_frame[top:bottom, left:right]
        face_hash = self._get_face_hash(face_img)
        
        with self.lock:
            self.cache[face_hash] = {
                'result': result,
                'timestamp': time.time()
            }
    
    def cleanup_expired(self):
        """Dọn dẹp cache hết hạn"""
        current_time = time.time()
        with self.lock:
            expired_keys = [
                key for key, data in self.cache.items()
                if current_time - data['timestamp'] > self.cache_duration
            ]
            for key in expired_keys:
                del self.cache[key]
    
    def get_cache_stats(self):
        """Lấy thống kê cache"""
        with self.lock:
            return {
                'total_cached': len(self.cache),
                'cache_duration': self.cache_duration
            }

    def clear_cache(self):
        """Xóa toàn bộ cache"""
        with self.lock:
            self.cache.clear()
            logging.info("🔄 Đã xóa toàn bộ face cache")
            print("🔄 Đã xóa toàn bộ face cache")

# Global instance
face_cache = FaceCache() 