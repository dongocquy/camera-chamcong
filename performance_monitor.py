import time
import logging
from collections import defaultdict
from threading import Lock

class PerformanceMonitor:
    def __init__(self):
        self.metrics = defaultdict(list)
        self.lock = Lock()
        self.start_times = {}
    
    def start_timer(self, operation_name):
        """Bắt đầu đo thời gian cho một operation"""
        self.start_times[operation_name] = time.time()
    
    def end_timer(self, operation_name):
        """Kết thúc đo thời gian và lưu kết quả"""
        if operation_name in self.start_times:
            duration = time.time() - self.start_times[operation_name]
            with self.lock:
                self.metrics[operation_name].append(duration)
            logging.debug(f"⏱️ {operation_name}: {duration:.3f}s")
            return duration
        return 0
    
    def get_average_time(self, operation_name):
        """Lấy thời gian trung bình của một operation"""
        with self.lock:
            if operation_name in self.metrics and self.metrics[operation_name]:
                return sum(self.metrics[operation_name]) / len(self.metrics[operation_name])
        return 0
    
    def get_stats(self):
        """Lấy thống kê tất cả operations"""
        stats = {}
        with self.lock:
            for operation, times in self.metrics.items():
                if times:
                    stats[operation] = {
                        'avg': sum(times) / len(times),
                        'min': min(times),
                        'max': max(times),
                        'count': len(times)
                    }
        return stats
    
    def reset(self):
        """Reset tất cả metrics"""
        with self.lock:
            self.metrics.clear()
            self.start_times.clear()

# Global instance
performance_monitor = PerformanceMonitor() 