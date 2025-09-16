import os
import sys
import json
import logging
from decouple import config

# Xác định BASE_PATH
if getattr(sys, 'frozen', False):
    BASE_PATH = os.path.dirname(sys.executable)
else:
    BASE_PATH = os.path.dirname(os.path.abspath(__file__))

# Cấu hình AWS
FACE_COLLECTION_ID = "face-collection-1"
S3_BUCKET = config("S3_BUCKET", default="your-s3-bucket-name")
S3_PREFIX_CHAMCONG = "chamcong/"  # Thư mục S3 cho Chấm công
S3_PREFIX_KSL = "ksl/"  # Thư mục S3 cho Khoán sản lượng
PRESIGNED_URL_EXPIRY = 259200  # Thời gian hết hạn của presigned URL (72 giờ)

# Đọc biến từ .env
CAMERA_INDEX = 0  # config("CAMERA_INDEX", default=0, cast=int)
SLACK_BOT_TOKEN = config("SLACK_BOT_TOKEN", default="")
CHANNEL_ID = config("CHANNEL_ID", default="")
CHANNEL_ID_KSL = config("CHANNEL_ID_KSL", default="")
EMPLOYEE_MAPPING = json.loads(str(config("EMPLOYEE_MAPPING", default='{}')))

# Cấu hình MSSQL Database
MSSQL_HOST = config("MSSQL_HOST", default="localhost")
MSSQL_USER = config("MSSQL_USER", default="sa")
MSSQL_PASS = config("MSSQL_PASS", default="")
MSSQL_DATA = config("MSSQL_DATA", default="BingoEXV_new3")

# ==== CONFIG ====
AUDIO_DIR = "audio"
AUDIO_KSL_DIR = "audio_ksl"
DATASET_DIR = "dataset"
FONT_PATH = "C:/Windows/Fonts/arial.ttf"
SHUTTER_SOUND = os.path.join("audio", "shutter.mp3")
FRAME_WIDTH = 640
FRAME_HEIGHT = 360
ORIGINAL_WIDTH = 1920
ORIGINAL_HEIGHT = 1080
RECOGNITION_INTERVAL = 5
RECOGNITION_FREQUENCY = 50
ZOOM_ENABLED = True
ZOOM_FACTOR = 1.5
DEBUG_NO_FACE = True
FPS_LIMIT = 5
DEBUG_FRAME_DIR = "debug_frames"
MAX_DEBUG_FRAMES = 10
FONT_SIZE_NAME = 12
FONT_SIZE_STATUS = 18
MAX_RECOGNITION_THREADS = 4
MAX_RETRIES = 5
DEBUG_FRAME_INTERVAL = 30
CLEANUP_INTERVAL = 3600  # Chạy cleanup mỗi 1 giờ (3600 giây)
RED_BOX_SIZE = (150, 150)
RED_BOX_TOP_LEFT = ((FRAME_WIDTH - RED_BOX_SIZE[0]) // 2, 40)
RED_BOX_BOTTOM_RIGHT = (RED_BOX_TOP_LEFT[0] + RED_BOX_SIZE[0], RED_BOX_TOP_LEFT[1] + RED_BOX_SIZE[1])
RECOGNIZED_FACE_TIMEOUT = 1
MAX_DEFAULT_IMAGES = 5

# Thêm logging configuration cho console
import logging

# Cấu hình để tắt console logging cho debug frames
CONSOLE_DEBUG_ENABLED = False  # Tắt console logging cho debug frames

def setup_console_logging():
    """Thiết lập logging cho console khi chạy exe"""
    # Tạo thư mục logs nếu chưa có
    logs_dir = "logs"
    os.makedirs(logs_dir, exist_ok=True)
    
    # Cấu hình logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(logs_dir, "face_capture.log"), encoding='utf-8'),
            logging.StreamHandler(sys.stdout)  # Ghi log ra console
        ]
    )

def print_config_status():
    """In và ghi log trạng thái biến môi trường"""
    print(f"[INFO] CAMERA_INDEX: {CAMERA_INDEX}")
    print(f"[INFO] SLACK_BOT_TOKEN: {'Đã cấu hình' if SLACK_BOT_TOKEN else 'Chưa cấu hình'}")
    print(f"[INFO] CHANNEL_ID: {CHANNEL_ID if CHANNEL_ID else 'Chưa cấu hình'}")
    print(f"[INFO] CHANNEL_ID_KSL: {CHANNEL_ID_KSL if CHANNEL_ID_KSL else 'Chưa cấu hình'}")
    print(f"[INFO] S3_BUCKET: {S3_BUCKET if S3_BUCKET else 'Chưa cấu hình'}")
    print(f"[INFO] MSSQL_HOST: {MSSQL_HOST}")
    print(f"[INFO] MSSQL_USER: {MSSQL_USER}")
    print(f"[INFO] MSSQL_DATA: {MSSQL_DATA}")
    print(f"[INFO] MSSQL_PASS: {'Đã cấu hình' if MSSQL_PASS else 'Chưa cấu hình'}")
    
    logging.info(f"CAMERA_INDEX: {CAMERA_INDEX}")
    logging.info(f"SLACK_BOT_TOKEN: {'Đã cấu hình' if SLACK_BOT_TOKEN else 'Chưa cấu hình'}")
    logging.info(f"CHANNEL_ID: {CHANNEL_ID if CHANNEL_ID else 'Chưa cấu hình'}")
    logging.info(f"CHANNEL_ID_KSL: {CHANNEL_ID_KSL if CHANNEL_ID_KSL else 'Chưa cấu hình'}")
    logging.info(f"S3_BUCKET: {S3_BUCKET if S3_BUCKET else 'Chưa cấu hình'}")
    logging.info(f"MSSQL_HOST: {MSSQL_HOST}")
    logging.info(f"MSSQL_USER: {MSSQL_USER}")
    logging.info(f"MSSQL_DATA: {MSSQL_DATA}")
    logging.info(f"MSSQL_PASS: {'Đã cấu hình' if MSSQL_PASS else 'Chưa cấu hình'}")

def create_directories():
    """Tạo các thư mục cần thiết"""
    directories = [
        DEBUG_FRAME_DIR,
        DATASET_DIR,
        os.path.join(DATASET_DIR, "default"),
        AUDIO_DIR,
        AUDIO_KSL_DIR
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        logging.info(f"Tạo thư mục: {directory}")

def debug_log(message):
    """Ghi log debug chỉ khi CONSOLE_DEBUG_ENABLED = True"""
    if CONSOLE_DEBUG_ENABLED:
        logging.info(message) 