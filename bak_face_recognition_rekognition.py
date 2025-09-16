import sys
import cv2
import numpy as np
import os
import time
import mediapipe as mp
import logging
from threading import Thread, Lock
from concurrent.futures import ThreadPoolExecutor
import uuid
from PIL import Image, ImageDraw, ImageFont
from decouple import config
import json
import requests
import pygame.mixer
from gtts import gTTS
from multiprocessing import Event
import signal
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QTextEdit
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QImage, QPixmap
import subprocess
import platform
import boto3
from botocore.exceptions import ClientError
import tenacity

# Xác định BASE_PATH
if getattr(sys, 'frozen', False):
    BASE_PATH = os.path.dirname(sys.executable)
else:
    BASE_PATH = os.path.dirname(os.path.abspath(__file__))

# Cấu hình AWS
session = boto3.Session()
rekognition = session.client('rekognition')
s3_client = session.client('s3')
FACE_COLLECTION_ID = "face-collection-1"
S3_BUCKET = config("S3_BUCKET", default="your-s3-bucket-name")
S3_PREFIX_CHAMCONG = "chamcong/"  # Thư mục S3 cho Chấm công
S3_PREFIX_KSL = "ksl/"  # Thư mục S3 cho Cân sản lượng
PRESIGNED_URL_EXPIRY = 259200  # Thời gian hết hạn của presigned URL (72 giờ)

# Khởi tạo pygame.mixer
pygame.mixer.init()

# Thiết lập logging
logging.basicConfig(filename="face_capture.log", level=logging.DEBUG,
                    format="%(asctime)s - %(levelname)s - %(message)s")

# Đọc biến từ .env
CAMERA_INDEX = 0 #config("CAMERA_INDEX", default=0, cast=int)
SLACK_BOT_TOKEN = config("SLACK_BOT_TOKEN", default="")
CHANNEL_ID = config("CHANNEL_ID", default="")
CHANNEL_ID_KSL = config("CHANNEL_ID_KSL", default="")
EMPLOYEE_MAPPING = json.loads(config("EMPLOYEE_MAPPING", default='{}'))

# In và ghi log trạng thái biến môi trường
print(f"📌 CAMERA_INDEX: {CAMERA_INDEX}")
print(f"📌 SLACK_BOT_TOKEN: {'Đã cấu hình' if SLACK_BOT_TOKEN else 'Chưa cấu hình'}")
print(f"📌 CHANNEL_ID: {CHANNEL_ID if CHANNEL_ID else 'Chưa cấu hình'}")
print(f"📌 CHANNEL_ID_KSL: {CHANNEL_ID_KSL if CHANNEL_ID_KSL else 'Chưa cấu hình'}")
print(f"📌 S3_BUCKET: {S3_BUCKET if S3_BUCKET else 'Chưa cấu hình'}")
logging.info(f"CAMERA_INDEX: {CAMERA_INDEX}")
logging.info(f"SLACK_BOT_TOKEN: {'Đã cấu hình' if SLACK_BOT_TOKEN else 'Chưa cấu hình'}")
logging.info(f"CHANNEL_ID: {CHANNEL_ID if CHANNEL_ID else 'Chưa cấu hình'}")
logging.info(f"CHANNEL_ID_KSL: {CHANNEL_ID_KSL if CHANNEL_ID_KSL else 'Chưa cấu hình'}")
logging.info(f"S3_BUCKET: {S3_BUCKET if S3_BUCKET else 'Chưa cấu hình'}")

# ==== CONFIG ====
AUDIO_DIR = os.path.join(BASE_PATH, "audio")
AUDIO_KSL_DIR = os.path.join(BASE_PATH, "audio_ksl")
DATASET_DIR = os.path.join(BASE_PATH, "dataset")
FONT_PATH = "C:/Windows/Fonts/arial.ttf"
SHUTTER_SOUND = os.path.join(BASE_PATH, "audio", "shutter.mp3")
FRAME_WIDTH = 640
FRAME_HEIGHT = 360
ORIGINAL_WIDTH = 1920
ORIGINAL_HEIGHT = 1080
RECOGNITION_INTERVAL = 5
RECOGNITION_FREQUENCY = 50
ZOOM_ENABLED = False
ZOOM_FACTOR = 2.0
DEBUG_NO_FACE = True
FPS_LIMIT = 5
DEBUG_FRAME_DIR = "debug_frames"
MAX_DEBUG_FRAMES = 10
FONT_SIZE_NAME = 12
FONT_SIZE_STATUS = 18
MAX_RECOGNITION_THREADS = 4
MAX_RETRIES = 5
DEBUG_FRAME_INTERVAL = 30
RED_BOX_SIZE = (150, 150)
RED_BOX_TOP_LEFT = ((FRAME_WIDTH - RED_BOX_SIZE[0]) // 2, 40)
RED_BOX_BOTTOM_RIGHT = (RED_BOX_TOP_LEFT[0] + RED_BOX_SIZE[0], RED_BOX_TOP_LEFT[1] + RED_BOX_SIZE[1])
RECOGNIZED_FACE_TIMEOUT = 1
MAX_DEFAULT_IMAGES = 5

# Hàm kiểm tra collection tồn tại
def check_collection_exists():
    try:
        rekognition.describe_collection(CollectionId=FACE_COLLECTION_ID)
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            logging.warning(f"Collection {FACE_COLLECTION_ID} không tồn tại")
            return False
        raise e

# Hàm chụp ảnh Full HD
def capture_full_hd_image(cap, lock):
    with lock:
        try:
            current_width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            current_height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, ORIGINAL_WIDTH)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, ORIGINAL_HEIGHT)
            time.sleep(0.1)
            ret, frame = cap.read()
            if not ret or frame is None:
                logging.error("Không thể chụp khung hình Full HD")
                return None
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, current_width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, current_height)
            logging.debug(f"Đã chụp ảnh Full HD: shape={frame.shape}")
            return frame
        except Exception as e:
            logging.error(f"Lỗi chụp ảnh Full HD: {e}")
            return None
        finally:
            time.sleep(0.1)

# Hàm tải ảnh lên S3 và tạo presigned URL
def upload_to_s3(image_path, bucket, prefix):
    try:
        file_name = os.path.basename(image_path)
        s3_key = f"{prefix}{file_name}"
        s3_client.upload_file(image_path, bucket, s3_key)
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket, 'Key': s3_key},
            ExpiresIn=PRESIGNED_URL_EXPIRY
        )
        print(f"✅ Đã tải ảnh lên S3 và tạo presigned URL: {presigned_url}")
        logging.info(f"Đã tải ảnh lên S3 và tạo presigned URL: {presigned_url}")
        return presigned_url
    except ClientError as e:
        print(f"❌ Lỗi tải ảnh lên S3 hoặc tạo presigned URL: {e}")
        logging.error(f"Lỗi tải ảnh lên S3 hoặc tạo presigned URL: {e}")
        return None

# Hàm gửi ảnh và tin nhắn lên Slack với retry
@tenacity.retry(stop=tenacity.stop_after_attempt(3), wait=tenacity.wait_exponential(multiplier=1, min=4, max=10),
                retry=tenacity.retry_if_exception_type((requests.exceptions.RequestException, TimeoutError)))
def upload_image_to_slack(image_path, channel_id, name, timestamp, id_name, slack_bot_token, mode):
    print(f"🚀 Bắt đầu gửi ảnh lên Slack: {image_path}")
    logging.info(f"Bắt đầu gửi ảnh lên Slack: {image_path}")
    try:
        if not slack_bot_token or not channel_id:
            print(f"⚠️ SLACK_BOT_TOKEN hoặc {'CHANNEL_ID' if mode == 'Chấm công' else 'CHANNEL_ID_KSL'} không được cấu hình")
            logging.warning(f"SLACK_BOT_TOKEN hoặc {'CHANNEL_ID' if mode == 'Chấm công' else 'CHANNEL_ID_KSL'} không được cấu hình")
            return False
        if not os.path.exists(image_path):
            print(f"❌ Tệp ảnh không tồn tại: {image_path}")
            logging.error(f"Tệp ảnh không tồn tại: {image_path}")
            return False

        # Chọn S3 prefix dựa trên chế độ
        s3_prefix = S3_PREFIX_CHAMCONG if mode == "Chấm công" else S3_PREFIX_KSL

        # Tải ảnh lên S3 và lấy presigned URL
        s3_url = upload_to_s3(image_path, S3_BUCKET, s3_prefix)
        if not s3_url:
            print(f"❌ Không thể tải ảnh lên S3 hoặc tạo presigned URL: {image_path}")
            logging.error(f"Không thể tải ảnh lên S3 hoặc tạo presigned URL: {image_path}")
            return False

        formatted_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))
        message = f"{name} ({id_name}) đã {'chấm công' if mode == 'Chấm công' else 'cân sản phẩm'} thành công vào lúc {formatted_time}\nẢnh: {s3_url}"
        print(f"📝 Tin nhắn Slack: {message}")
        logging.info(f"Tin nhắn Slack: {message}")

        # Gửi tin nhắn với presigned URL lên Slack
        headers = {"Authorization": f"Bearer {slack_bot_token}", "Content-Type": "application/json"}
        payload = {
            "channel": channel_id,
            "text": message
        }
        response = requests.post("https://slack.com/api/chat.postMessage", headers=headers, json=payload, timeout=30)
        response_json = response.json()
        if response.ok and response_json.get("ok"):
            print(f"✅ Gửi tin nhắn Slack thành công: {message}")
            logging.info(f"Gửi tin nhắn Slack thành công: {message}")
            return True
        else:
            print(f"❌ Lỗi gửi tin nhắn Slack: {response.status_code} - {response_json}")
            logging.error(f"Lỗi gửi tin nhắn Slack: {response.status_code} - {response_json}")
            return False
    except Exception as e:
        print(f"❌ Lỗi gửi ảnh lên Slack: {e}")
        logging.error(f"Lỗi gửi ảnh lên Slack: {e}")
        raise
    finally:
        try:
            if os.path.exists(image_path):
                os.remove(image_path)
                print(f"🗑️ Đã xóa ảnh tạm thời: {image_path}")
                logging.info(f"Đã xóa ảnh tạm thời: {image_path}")
        except Exception as e:
            print(f"⚠️ Lỗi xóa ảnh tạm thời {image_path}: {e}")
            logging.warning(f"Lỗi xóa ảnh tạm thời {image_path}: {e}")

# Hàm vẽ văn bản với font TrueType
def put_text_pil(frame, text, position, font_size=FONT_SIZE_NAME, text_color=(0, 255, 0)):
    try:
        frame_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(frame_pil)
        font = ImageFont.truetype(FONT_PATH, font_size)
        draw.text(position, text, font=font, fill=text_color)
        frame[:] = cv2.cvtColor(np.array(frame_pil), cv2.COLOR_RGB2BGR)
    except Exception as e:
        print(f"⚠️ Lỗi vẽ văn bản với PIL: {e}")
        logging.warning(f"Lỗi vẽ văn bản với PIL: {e}")
        cv2.putText(frame, text, position, cv2.FONT_HERSHEY_SIMPLEX,
                    font_size / 30, text_color, 2)

# Hàm phát âm thanh
def play_audio(audio_file):
    try:
        pygame.mixer.Sound(audio_file).play()
        logging.info(f"Phát âm thanh: {audio_file}")
    except Exception as e:
        print(f"❌ Lỗi phát âm thanh: {e}")
        logging.error(f"Lỗi phát âm thanh: {e}")

# Hàm tạo và phát âm thanh bằng gTTS nếu file không tồn tại
def generate_and_play_audio(id_name, display_name, audio_dir):
    audio_file = os.path.join(audio_dir, f"{id_name}.mp3")
    if os.path.exists(audio_file):
        print(f"🔊 Phát âm thanh hiện có: {audio_file}")
        play_audio(audio_file)
    else:
        try:
            print(f"🔊 Tạo file âm thanh cho {display_name} tại {audio_file}")
            text_to_speak = f"{display_name} đã cân sản lượng thành công. Xin cảm ơn!"
            tts = gTTS(text=text_to_speak, lang='vi')
            tts.save(audio_file)
            logging.info(f"Đã tạo file âm thanh: {audio_file}")
            print(f"✅ Đã tạo file âm thanh: {audio_file}")
            play_audio(audio_file)
        except Exception as e:
            print(f"❌ Lỗi tạo file âm thanh bằng gTTS: {e}")
            logging.error(f"Lỗi tạo file âm thanh bằng gTTS: {e}")

# Hàm gửi ảnh Slack và phát âm thanh trên luồng riêng
def send_slack_image(cap, cap_lock, image_dir, channel_id, display_name, id_name, last_played, recognition_interval, audio_dir, slack_bot_token, mode, status_signal):
    try:
        # Phát âm thanh
        if id_name not in last_played or time.time() - last_played.get(id_name, 0) > recognition_interval:
            last_played[id_name] = time.time()
            generate_and_play_audio(id_name, display_name, audio_dir)

        # Chụp ảnh Full HD
        print(f"📸 Chụp ảnh Full HD cho ID: {id_name}")
        frame_full_hd = capture_full_hd_image(cap, cap_lock)
        if frame_full_hd is None:
            status_signal.emit(f"Không thể chụp ảnh {mode} Full HD cho ID: {id_name}")
            logging.error(f"Không thể chụp ảnh {mode} Full HD cho ID: {id_name}")
            return False

        # Lưu ảnh tạm thời
        image_path = os.path.join(image_dir, f"{'attendance' if mode == 'Chấm công' else 'csl'}_{id_name}_{uuid.uuid4().hex}.jpg")
        success = cv2.imwrite(image_path, frame_full_hd, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
        if not success or not os.path.exists(image_path):
            status_signal.emit(f"Không thể lưu ảnh: {image_path}")
            logging.error(f"Không thể lưu ảnh: {image_path}")
            return False

        file_size = os.path.getsize(image_path) / (1024 * 1024)
        status_signal.emit(f"Đã lưu ảnh {mode} chất lượng cao: {image_path} ({file_size:.2f} MB)")
        logging.info(f"Đã lưu ảnh: {image_path} ({file_size:.2f} MB) cho ID: {id_name}")

        

        # Gửi ảnh lên Slack (sẽ tải lên S3 với presigned URL)
        status_signal.emit(f"Chuẩn bị gửi Slack cho ID: {id_name}, Tên: {display_name}")
        logging.debug(f"Chuẩn bị gửi Slack: {display_name}")
        success = upload_image_to_slack(image_path, channel_id, display_name, time.time(), id_name, slack_bot_token, mode)
        return success
    except Exception as e:
        print(f"❌ Lỗi trong send_slack_image: {e}")
        logging.error(f"Lỗi trong send_slack_image: {e}")
        status_signal.emit(f"Lỗi xử lý Slack cho ID: {id_name}: {e}")
        return False

# Hàm kiểm tra khuôn mặt trong khung đỏ
def is_face_in_red_box(face_location):
    top, right, bottom, left = face_location
    box_left, box_top = RED_BOX_TOP_LEFT
    box_right, box_bottom = RED_BOX_BOTTOM_RIGHT
    face_center_x = (left + right) // 2
    face_center_y = (top + bottom) // 2
    return (box_left <= face_center_x <= box_right and
            box_top <= face_center_y <= box_bottom)

# Hàm nhận diện khuôn mặt
def recognize_face(rgb_frame, location):
    top, right, bottom, left = location
    try:
        if right - left < 50 or bottom - top < 50:
            print("⚠️ Khuôn mặt quá nhỏ để nhận diện")
            logging.warning("Khuôn mặt quá nhỏ để nhận diện.")
            return location, "Unknown", "Unknown", time.time()

        if not check_collection_exists():
            print(f"🔍 Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
            logging.info(f"Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
            return location, "Unknown", "Unknown", time.time()

        face_img = rgb_frame[top:bottom, left:right]
        face_img = cv2.cvtColor(face_img, cv2.COLOR_RGB2BGR)
        image_path = f"temp_face_{uuid.uuid4().hex}.jpg"
        cv2.imwrite(image_path, face_img)

        with open(image_path, 'rb') as image_file:
            response = rekognition.search_faces_by_image(
                CollectionId=FACE_COLLECTION_ID,
                Image={'Bytes': image_file.read()},
                MaxFaces=1,
                FaceMatchThreshold=90
            )

        id_name = "Unknown"
        display_name = "Unknown"
        timestamp = time.time()

        if 'FaceMatches' in response and response['FaceMatches']:
            face_match = response['FaceMatches'][0]
            external_id = face_match['Face']['ExternalImageId']
            confidence = face_match['Similarity']
            if confidence >= 90:
                if external_id.startswith("unknown_"):
                    id_name = external_id
                else:
                    normalized_id = str(int(external_id.lstrip("0")))
                    id_name = external_id
                    display_name = EMPLOYEE_MAPPING.get(normalized_id, "Unknown")
                print(f"✅ Nhận diện ID: {id_name}, Tên: {display_name}, Độ tương đồng: {confidence}%, Vị trí: {location}")
                logging.info(f"Nhận diện ID: {id_name}, Tên: {display_name}, Độ tương đồng: {confidence}%, Vị trí: {location}")
            else:
                print(f"⚠️ Độ tương đồng thấp ({confidence}%), coi là Unknown")
                logging.warning(f"Độ tương đồng thấp ({confidence}%), coi là Unknown")

        if os.path.exists(image_path):
            os.remove(image_path)
        return location, id_name, display_name, timestamp
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"🔍 Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
            logging.info(f"Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
        else:
            print(f"❌ Lỗi nhận diện khuôn mặt: {e}")
            logging.error(f"Lỗi nhận diện khuôn mặt: {e}")
        if os.path.exists(image_path):
            os.remove(image_path)
        return location, "Unknown", "Unknown", time.time()
    except Exception as e:
        print(f"❌ Lỗi nhận diện khuôn mặt: {e}")
        logging.error(f"Lỗi nhận diện khuôn mặt: {e}")
        if os.path.exists(image_path):
            os.remove(image_path)
        return location, "Unknown", "Unknown", time.time()

# Luồng xử lý video
class VideoThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray)
    status_signal = pyqtSignal(str)
    capture_pressed_signal = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        
        self.running = True
        self.stop_event = Event()
        self.cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.status_signal.emit(f"Không thể mở webcam tại chỉ số {CAMERA_INDEX}")
            raise RuntimeError("Không thể mở webcam")

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

        actual_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        actual_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        logging.info(f"Độ phân giải webcam: {actual_width}x{actual_height}")
        self.status_signal.emit(f"Độ phân giải webcam: {actual_width}x{actual_height}")

        self.face_detection = mp.solutions.face_detection.FaceDetection(min_detection_confidence=0.2)
        self.face_locations = []
        self.recognized_faces = []
        self.last_slack_id = None
        self.last_played = {}
        self.recognition_counter = 0
        self.frame_count = 0
        self.start_time = time.time()
        self.retry_count = 0
        self.last_frame_hash = None
        self.frame_hash_count = 0
        self.last_debug_save_time = 0
        self.no_face_debug_time = 0
        self.executor = ThreadPoolExecutor(max_workers=MAX_RECOGNITION_THREADS)
        self.mode = "Chấm công"
        self.cap_lock = Lock()

    def set_mode(self, mode):
        self.mode = mode
        self.status_signal.emit(f"Chuyển sang chế độ: {mode}")
        logging.info(f"Chuyển sang chế độ: {mode}")

    def run(self):
        while self.running and not self.stop_event.is_set():
            loop_start_time = time.time()
            with self.cap_lock:
                try:
                    ret, frame = self.cap.read()
                    if not ret or frame is None:
                        self.status_signal.emit("Không đọc được khung hình từ webcam")
                        logging.warning("Không đọc được khung hình từ webcam")
                        self.retry_count += 1
                        if self.retry_count >= MAX_RETRIES:
                            self.status_signal.emit("Quá số lần thử lại, thoát chương trình")
                            logging.error("Quá số lần thử lại")
                            raise RuntimeError("Không thể đọc khung hình từ webcam")
                        time.sleep(0.01)
                        frame = np.zeros((FRAME_HEIGHT, FRAME_WIDTH, 3), dtype=np.uint8)
                        cv2.putText(frame, "Không nhận được khung hình", (50, 50),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 3)
                        self.change_pixmap_signal.emit(frame)
                        continue
                except Exception as e:
                    self.status_signal.emit(f"Lỗi đọc khung hình: {e}")
                    logging.error(f"Lỗi đọc khung hình: {e}")
                    self.retry_count += 1
                    continue

            if frame.size == 0 or frame.shape[2] != 3:
                self.status_signal.emit(f"Khung hình không hợp lệ: shape={frame.shape}, size={frame.size}")
                logging.error(f"Khung hình không hợp lệ: shape={frame.shape}, size={frame.size}")
                continue
            logging.debug(f"Khung hình hiển thị: shape={frame.shape}, dtype={frame.dtype}")
            self.retry_count = 0

            frame_hash = hash(frame.tobytes())
            if frame_hash == self.last_frame_hash:
                self.frame_hash_count += 1
                if self.frame_hash_count > 10 and (time.time() - self.last_debug_save_time > DEBUG_FRAME_INTERVAL):
                    self.status_signal.emit("Khung hình không thay đổi, có thể webcam bị kẹt")
                    logging.warning("Khung hình không thay đổi")
                    debug_path = os.path.join(DEBUG_FRAME_DIR, f"static_frame_{uuid.uuid4().hex}.jpg")
                    cv2.imwrite(debug_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
                    self.status_signal.emit(f"Lưu khung hình debug: {debug_path}")
                    logging.info(f"Lưu khung hình debug: {debug_path}")
                    self.last_debug_save_time = time.time()
                    debug_files = sorted(os.listdir(DEBUG_FRAME_DIR), key=lambda x: os.path.getctime(os.path.join(DEBUG_FRAME_DIR, x)))
                    if len(debug_files) > MAX_DEBUG_FRAMES:
                        os.remove(os.path.join(DEBUG_FRAME_DIR, debug_files[0]))
                    self.retry_count = 0
                continue
            else:
                self.frame_hash_count = 0
            self.last_frame_hash = frame_hash

            if not frame.flags.writeable:
                frame = frame.copy()

            if frame.dtype != np.uint8 or frame.ndim != 3 or frame.shape[2] != 3:
                self.status_signal.emit(f"Khung hình không hợp lệ: dtype={frame.dtype}, shape={frame.shape}")
                logging.warning(f"Khung hình không hợp lệ: dtype={frame.dtype}, shape={frame.shape}")
                continue

            if ZOOM_ENABLED:
                center_x, center_y = FRAME_WIDTH // 2, FRAME_HEIGHT // 2
                crop_width = int(FRAME_WIDTH / ZOOM_FACTOR)
                crop_height = int(FRAME_HEIGHT / ZOOM_FACTOR)
                x1 = max(0, center_x - crop_width // 2)
                x2 = min(FRAME_WIDTH, center_x + crop_width // 2)
                y1 = max(0, center_y - crop_height // 2)
                y2 = min(FRAME_HEIGHT, center_y + crop_height // 2)
                if x2 > x1 and y2 > y1:
                    cropped_frame = frame[y1:y2, x1:x2]
                    zoomed_frame = cv2.resize(cropped_frame, (FRAME_WIDTH, FRAME_HEIGHT), interpolation=cv2.INTER_LINEAR)
                    frame = zoomed_frame

            try:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                start_time = time.time()
                results = self.face_detection.process(rgb_frame)
                logging.debug(f"Mediapipe xử lý mất {time.time() - start_time:.3f} giây")

                self.face_locations = []
                if results.detections:
                    logging.info(f"Phát hiện {len(results.detections)} khuôn mặt trong khung hình")
                    for detection in results.detections:
                        bbox = detection.location_data.relative_bounding_box
                        h, w, _ = frame.shape
                        left = int(bbox.xmin * w)
                        top = int(bbox.ymin * h)
                        right = int((bbox.xmin + bbox.width) * w)
                        bottom = int((bbox.ymin + bbox.height) * h)
                        left = max(0, min(left, FRAME_WIDTH - 1))
                        top = max(0, min(top, FRAME_HEIGHT - 1))
                        right = max(0, min(right, FRAME_WIDTH - 1))
                        bottom = max(0, min(bottom, FRAME_HEIGHT - 1))
                        face_location = (top, right, bottom, left)
                        if is_face_in_red_box(face_location) and right - left > 50 and bottom - top > 50:
                            self.face_locations.append(face_location)
                            logging.info(f"Khuôn mặt trong khung đỏ: {face_location}")
                else:
                    logging.debug("Không thấy khuôn mặt.")
                    if DEBUG_NO_FACE and (time.time() - self.no_face_debug_time > DEBUG_FRAME_INTERVAL):
                        debug_path = os.path.join(DEBUG_FRAME_DIR, f"no_face_{uuid.uuid4().hex}.jpg")
                        cv2.imwrite(debug_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
                        self.status_signal.emit(f"Lưu khung hình debug không phát hiện: {debug_path}")
                        logging.info(f"Lưu khung hình debug: {debug_path}")
                        self.no_face_debug_time = time.time()
            except Exception as e:
                self.status_signal.emit(f"Lỗi Mediapipe: {e}")
                logging.error(f"Lỗi Mediapipe: {e}")

            cv2.rectangle(frame, RED_BOX_TOP_LEFT, RED_BOX_BOTTOM_RIGHT, (0, 0, 255), 2)

            self.recognition_counter += 1
            if self.recognition_counter % RECOGNITION_FREQUENCY == 0 and self.face_locations:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                if rgb_frame.min() < 0 or rgb_frame.max() > 255:
                    rgb_frame = np.clip(rgb_frame, 0, 255).astype(np.uint8)

                futures = [
                    self.executor.submit(recognize_face, rgb_frame, loc)
                    for loc in self.face_locations
                ]
                new_recognized_faces = []
                for future in futures:
                    (top, right, bottom, left), id_name, display_name, timestamp = future.result()
                    new_recognized_faces.append((top, right, bottom, left, id_name, display_name, timestamp))
                    if id_name != "Unknown" and id_name != self.last_slack_id:
                        logging.debug(f"Kiểm tra id_name {id_name} vs last_slack_id {self.last_slack_id}")
                        slack_thread = Thread(
                            target=send_slack_image,
                            args=(self.cap, self.cap_lock, DEBUG_FRAME_DIR, CHANNEL_ID if self.mode == "Chấm công" else CHANNEL_ID_KSL,
                                  display_name, id_name, self.last_played, RECOGNITION_INTERVAL,
                                  AUDIO_DIR if self.mode == "Chấm công" else AUDIO_KSL_DIR, SLACK_BOT_TOKEN, self.mode, self.status_signal),
                            daemon=True
                        )
                        slack_thread.start()
                        self.last_slack_id = id_name
                        logging.info(f"Cập nhật last_slack_id: {self.last_slack_id}")

                current_time = time.time()
                self.recognized_faces = [
                    face for face in self.recognized_faces
                    if current_time - face[6] < RECOGNIZED_FACE_TIMEOUT
                ]
                for new_face in new_recognized_faces:
                    top, right, bottom, left, id_name, display_name, timestamp = new_face
                    matched = False
                    for i, (t, r, b, l, _, _, _) in enumerate(self.recognized_faces):
                        if abs(top - t) < 50 and abs(right - r) < 50 and abs(bottom - b) < 50 and abs(left - l) < 50:
                            self.recognized_faces[i] = new_face
                            matched = True
                            break
                    if not matched:
                        self.recognized_faces.append(new_face)
                self.status_signal.emit(f"Số khuôn mặt nhận diện: {len(self.recognized_faces)}")
                logging.debug(f"Số khuôn mặt nhận diện: {len(self.recognized_faces)}")
                self.capture_pressed_signal.emit(self.recognized_faces)
            else:
                if not self.face_locations:
                    self.recognized_faces = []
                    logging.debug("Không phát hiện gương mặt, xóa recognized_faces")

            for (top, right, bottom, left, id_name, display_name, timestamp) in self.recognized_faces:
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                put_text_pil(frame, display_name, (left, top - 20), font_size=FONT_SIZE_NAME, text_color=(0, 255, 0))

            if self.cap.isOpened() and self.face_detection:
                text_ready = "Chế độ Chấm công" if self.mode == "Chấm công" else "Chế độ Cân sản lượng"
                text_ready_position_x = (FRAME_WIDTH - len(text_ready) * 6) // 2
                text_ready_position_y = RED_BOX_BOTTOM_RIGHT[1] + 20
                put_text_pil(frame, text_ready, (text_ready_position_x, text_ready_position_y), font_size=FONT_SIZE_STATUS, text_color=(0, 255, 0))

                text_status = f"Đã phát hiện gương mặt {self.recognized_faces[0][5]}" if self.recognized_faces else "Không phát hiện gương mặt"
                text_status_position_x = (FRAME_WIDTH - len(text_status) * 6) // 2
                text_status_position_y = text_ready_position_y + 20
                put_text_pil(frame, text_status, (text_status_position_x, text_status_position_y), font_size=FONT_SIZE_STATUS, text_color=(255, 255, 0))

            self.change_pixmap_signal.emit(frame)

            self.frame_count += 1
            if time.time() - self.start_time > 1:
                fps = self.frame_count / (time.time() - self.start_time)
                self.status_signal.emit(f"FPS: {fps:.2f}")
                self.frame_count = 0
                self.start_time = time.time()

            if time.time() - loop_start_time > 1:
                debug_path = os.path.join(DEBUG_FRAME_DIR, f"hang_frame_{uuid.uuid4().hex}.jpg")
                cv2.imwrite(debug_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
                self.status_signal.emit(f"Lưu khung hình debug khi treo: {debug_path}")
                logging.info(f"Lưu khung hình debug: {debug_path}")

            self.msleep(1)

    def stop(self):
        self.running = False
        self.stop_event.set()
        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
        if self.face_detection:
            try:
                self.face_detection.close()
            except ValueError:
                logging.warning("Không thể đóng face_detection do đã bị giải phóng")
        self.executor.shutdown(wait=True)
        self.quit()
        self.wait()

# Cửa sổ chính
class MainWindow(QMainWindow):
    # Thêm hàm:
    def toggle_always_on_top(self):
        self.always_on_top = not self.always_on_top
        if self.always_on_top:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
            self.always_on_top_button.setText("Always On Top: ON")
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
            self.always_on_top_button.setText("Always On Top: OFF")
        self.show()  # Quan trọng: cập nhật lại trạng thái cửa sổ
    def __init__(self):
        super().__init__()
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Face Recognition GUI")
        self.setGeometry(100, 100, 900, 400)

        os.makedirs(DEBUG_FRAME_DIR, exist_ok=True)
        logging.info(f"Tạo thư mục debug: {DEBUG_FRAME_DIR}")
        os.makedirs(DATASET_DIR, exist_ok=True)
        logging.info(f"Tạo thư mục dataset: {DATASET_DIR}")
        os.makedirs(os.path.join(DATASET_DIR, "default"), exist_ok=True)
        logging.info(f"Tạo thư mục: {os.path.join(DATASET_DIR, 'default')}")
        os.makedirs(AUDIO_DIR, exist_ok=True)
        logging.info(f"Tạo thư mục âm thanh: {AUDIO_DIR}")
        os.makedirs(AUDIO_KSL_DIR, exist_ok=True)
        logging.info(f"Tạo thư mục âm thanh KSL: {AUDIO_KSL_DIR}")

        if not all([SLACK_BOT_TOKEN, CHANNEL_ID, CHANNEL_ID_KSL, S3_BUCKET]):
            logging.warning("SLACK_BOT_TOKEN, CHANNEL_ID, CHANNEL_ID_KSL, hoặc S3_BUCKET không được cấu hình")

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)

        self.video_label = QLabel(self)
        self.video_label.setFixedSize(FRAME_WIDTH, FRAME_HEIGHT)
        main_layout.addWidget(self.video_label)

        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)

        self.mode_button = QPushButton("Chuyển sang Cân sản lượng")
        self.mode_button.clicked.connect(self.toggle_mode)
        control_layout.addWidget(self.mode_button)

        self.capture_button = QPushButton("Chụp ảnh")
        self.capture_button.clicked.connect(self.handle_capture)
        control_layout.addWidget(self.capture_button)

        self.reload_button = QPushButton("Reload")
        self.reload_button.clicked.connect(self.reload_program)
        control_layout.addWidget(self.reload_button)

        self.create_collection_button = QPushButton("Create Face Collection")
        self.create_collection_button.clicked.connect(self.create_face_collection)
        control_layout.addWidget(self.create_collection_button)

        self.open_dataset_button = QPushButton("Mở Dataset")
        self.open_dataset_button.clicked.connect(self.open_dataset)
        control_layout.addWidget(self.open_dataset_button)

        self.always_on_top_button = QPushButton("Always On Top: ON")
        self.always_on_top = True
        self.always_on_top_button.clicked.connect(self.toggle_always_on_top)
        control_layout.addWidget(self.always_on_top_button)

        self.exit_button = QPushButton("Thoát")
        self.exit_button.clicked.connect(self.close)
        control_layout.addWidget(self.exit_button)

        self.status_log = QTextEdit()
        self.status_log.setReadOnly(True)
        control_layout.addWidget(self.status_log)

        main_layout.addWidget(control_panel)

        self.video_thread = VideoThread()
        self.video_thread.change_pixmap_signal.connect(self.update_image)
        self.video_thread.status_signal.connect(self.update_status)
        self.video_thread.capture_pressed_signal.connect(self.update_recognized_faces)
        self.video_thread.start()

        self.current_recognized_faces = []

        signal.signal(signal.SIGINT, lambda s, f: self.close())

    def toggle_mode(self):
        current_mode = self.video_thread.mode
        new_mode = "Cân sản lượng" if current_mode == "Chấm công" else "Chấm công"
        self.video_thread.set_mode(new_mode)
        self.mode_button.setText(f"Chuyển sang {'Cân sản lượng' if new_mode == 'Chấm công' else 'Chấm công'}")

    def update_image(self, frame):
        qt_img = self.convert_cv_qt(frame)
        self.video_label.setPixmap(qt_img)

    def convert_cv_qt(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, c = rgb.shape
        bytes_per_line = c * w
        qt_image = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(qt_image).scaled(self.video_label.size(), Qt.KeepAspectRatio)

    def update_status(self, status):
        self.status_log.append(status)

    def update_recognized_faces(self, recognized_faces):
        self.current_recognized_faces = recognized_faces

    def handle_capture(self):
        default_dir = os.path.join(DATASET_DIR, "default")
        os.makedirs(default_dir, exist_ok=True)

        print("📸 Bắt đầu thao tác chụp ảnh Full HD")
        logging.info("Bắt đầu thao tác chụp ảnh Full HD")

        future = self.video_thread.executor.submit(capture_full_hd_image, self.video_thread.cap, self.video_thread.cap_lock)
        frame_full_hd = future.result()

        if frame_full_hd is None:
            print("❌ Không thể chụp ảnh Full HD")
            self.status_log.append("Không thể chụp ảnh Full HD")
            logging.error("Không thể chụp ảnh Full HD")
            return

        image_path = os.path.join(default_dir, f"fullhd_{uuid.uuid4().hex}.jpg")
        print(f"📄 Chuẩn bị lưu ảnh tại: {image_path}")
        logging.info(f"Chuẩn bị lưu ảnh tại: {image_path}")

        success = cv2.imwrite(image_path, frame_full_hd, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
        if success:
            file_size = os.path.getsize(image_path) / (1024 * 1024)
            print(f"✅ Đã lưu ảnh Full HD: {image_path} ({file_size:.2f} MB)")
            self.status_log.append(f"Đã lưu ảnh Full HD vào: {image_path}")
            logging.info(f"Đã lưu ảnh Full HD: {image_path} ({file_size:.2f} MB)")
            if os.path.exists(SHUTTER_SOUND):
                print(f"🔊 Phát âm thanh chụp ảnh: {SHUTTER_SOUND}")
                play_audio(SHUTTER_SOUND)
            else:
                print(f"⚠️ Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
                self.status_log.append(f"⚠️ Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
                logging.warning(f"Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
        else:
            print(f"❌ Không thể lưu ảnh: {image_path}")
            self.status_log.append(f"Không thể lưu ảnh: {image_path}")
            logging.error(f"Không thể lưu ảnh: {image_path}")

    def reload_program(self):
        self.status_log.append("Đang reload chương trình...")
        self.video_thread.stop()
        self.video_thread = VideoThread()
        self.video_thread.change_pixmap_signal.connect(self.update_image)
        self.video_thread.status_signal.connect(self.update_status)
        self.video_thread.capture_pressed_signal.connect(self.update_recognized_faces)
        self.video_thread.start()
        self.status_log.append("Reload completed")

    def create_face_collection(self):
        self.status_log.append("Creating or updating Face Collection...")
        try:
            subprocess.run(["python", "create_face_collection.py"], check=True)
            self.status_log.append("Face Collection created/updated successfully.")
            if os.path.exists(SHUTTER_SOUND):
                play_audio(SHUTTER_SOUND)
            else:
                self.status_log.append(f"⚠️ Audio file {SHUTTER_SOUND} not found")
        except subprocess.CalledProcessError as e:
            self.status_log.append(f"Failed to create Face Collection: {e}")
        except Exception as e:
            self.status_log.append(f"Error calling create_face_collection.py: {e}")

    def open_dataset(self):
        dataset_parent = os.path.dirname(DATASET_DIR)
        try:
            if platform.system() == "Windows":
                os.startfile(dataset_parent)
            elif platform.system() == "Darwin":
                subprocess.run(["open", dataset_parent], check=True)
            else:
                subprocess.run(["xdg-open", dataset_parent], check=True)
            self.status_log.append(f"Opened folder: {dataset_parent}")
            logging.info(f"Opened folder: {dataset_parent}")
        except Exception as e:
            self.status_log.append(f"Error opening dataset folder: {e}")
            logging.error(f"Error opening dataset folder: {e}")

    def closeEvent(self, event):
        self.video_thread.stop()
        pygame.mixer.quit()
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())