import os
import cv2
import numpy as np
import time
import uuid
import logging
from threading import Thread, Lock
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Event
from PyQt5.QtCore import QThread, pyqtSignal

from config import (
    CAMERA_INDEX, FRAME_WIDTH, FRAME_HEIGHT, RECOGNITION_FREQUENCY,
    RECOGNITION_INTERVAL, RECOGNIZED_FACE_TIMEOUT, MAX_RECOGNITION_THREADS,
    MAX_RETRIES, DEBUG_FRAME_INTERVAL, DEBUG_FRAME_DIR, MAX_DEBUG_FRAMES,
    CHANNEL_ID, CHANNEL_ID_KSL, SLACK_BOT_TOKEN, EMPLOYEE_MAPPING,
    AUDIO_DIR, AUDIO_KSL_DIR, DEBUG_NO_FACE, RED_BOX_TOP_LEFT, RED_BOX_BOTTOM_RIGHT,
    ORIGINAL_WIDTH, ORIGINAL_HEIGHT, SHUTTER_SOUND, debug_log, CLEANUP_INTERVAL
)
from aws_services import recognize_face
from slack_service import upload_image_to_slack
from audio_service import generate_and_play_audio
from utils import capture_full_hd_image, is_face_in_red_box, apply_zoom, put_text_pil
from cleanup_debug_frames import schedule_cleanup

class VideoThread(QThread):
    change_pixmap_signal = pyqtSignal(np.ndarray)
    status_signal = pyqtSignal(str)
    capture_pressed_signal = pyqtSignal(list)
    fps_signal = pyqtSignal(float)  # Signal để gửi FPS

    def __init__(self, camera_index=0, enable_face_detection=True, enable_zoom=True, enable_red_box=True, other_camera_cap=None, display_resolution=None, capture_resolution=None):
        super().__init__()
        
        # Import mediapipe trong __init__ để tránh lỗi DLL
        import mediapipe as mp
        
        self.running = True
        self.stop_event = Event()
        self.camera_index = camera_index
        self.enable_face_detection = enable_face_detection
        self.enable_zoom = enable_zoom
        self.enable_red_box = enable_red_box
        self.other_camera_cap = other_camera_cap  # Tham chiếu đến camera khác
        
        # Cấu hình độ phân giải
        self.display_resolution = display_resolution or (FRAME_WIDTH, FRAME_HEIGHT)
        self.capture_resolution = capture_resolution or (ORIGINAL_WIDTH, ORIGINAL_HEIGHT)
        
        try:
            self.cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                # Thử lại với backend khác
                self.cap = cv2.VideoCapture(camera_index)
                if not self.cap.isOpened():
                    error_msg = f"Không thể mở webcam tại chỉ số {camera_index}"
                    self.status_signal.emit(error_msg)
                    logging.error(error_msg)
                    raise RuntimeError(error_msg)
        except Exception as e:
            error_msg = f"Lỗi khởi tạo camera {camera_index}: {e}"
            self.status_signal.emit(error_msg)
            logging.error(error_msg)
            raise RuntimeError(error_msg)

        # Thiết lập độ phân giải hiển thị
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.display_resolution[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.display_resolution[1])
        
        # Đợi một chút để camera khởi tạo
        time.sleep(0.5)

        actual_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        actual_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        logging.info(f"Camera {camera_index} - Độ phân giải hiển thị: {actual_width}x{actual_height}")
        self.status_signal.emit(f"Camera {camera_index} - Độ phân giải hiển thị: {actual_width}x{actual_height}")
        
        # Test đọc frame đầu tiên
        ret, test_frame = self.cap.read()
        if not ret or test_frame is None:
            self.status_signal.emit(f"⚠️ Camera {camera_index} có thể có vấn đề khi đọc frame")
            logging.warning(f"Camera {camera_index} có thể có vấn đề khi đọc frame")
        else:
            self.status_signal.emit(f"✅ Camera {camera_index} hoạt động bình thường")
            logging.info(f"Camera {camera_index} hoạt động bình thường")

        # Chỉ khởi tạo MediaPipe nếu cần face detection
        if self.enable_face_detection:
            self.face_detection = mp.solutions.face_detection.FaceDetection(min_detection_confidence=0.2)
        else:
            self.face_detection = None
            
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
        
        # Thêm lock để đồng bộ hóa send_slack_image
        self.slack_lock = Lock()
        self.last_slack_time = {}  # Thời gian gửi Slack cuối cùng cho mỗi ID
        self.processing_slack_ids = set()  # Set các ID đang được xử lý
        self.slack_sent_ids = set()  # Set các ID đã gửi Slack trong phiên hiện tại

    def set_mode(self, mode):
        self.mode = mode
        self.status_signal.emit(f"Chuyển sang chế độ: {mode}")
        logging.info(f"Chuyển sang chế độ: {mode}")

    def reset_recognition_state(self):
        """Reset thông tin hình ảnh nhận diện gần nhất khi chuyển chế độ"""
        self.last_slack_id = None
        self.recognized_faces = []
        self.face_locations = []
        self.last_played = {}
        self.last_slack_time = {}  # Reset thời gian gửi Slack
        self.processing_slack_ids.clear()  # Xóa tất cả ID đang xử lý
        self.slack_sent_ids.clear()  # Reset danh sách ID đã gửi Slack
        
        # Reset face cache
        from face_cache import face_cache
        face_cache.clear_cache()
        
        self.status_signal.emit(f"🔄 Đã reset trạng thái nhận diện cho chế độ: {self.mode}")
        logging.info(f"🔄 Đã reset trạng thái nhận diện cho chế độ: {self.mode}")
        print(f"🔄 Đã reset trạng thái nhận diện cho chế độ: {self.mode}")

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
                    debug_log(f"Lưu khung hình debug: {debug_path}")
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

            # Áp dụng zoom chỉ khi được bật
            if self.enable_zoom:
                frame = apply_zoom(frame)

            # Thêm index camera vào góc cao bên phải
            cv2.putText(frame, f"Cam {self.camera_index}", (frame.shape[1] - 120, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

            # Chỉ xử lý face detection nếu được bật
            if self.enable_face_detection and self.face_detection:
                try:
                    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    start_time = time.time()
                    results = self.face_detection.process(rgb_frame)
                    logging.debug(f"Mediapipe xử lý mất {time.time() - start_time:.3f} giây")

                    self.face_locations = []
                    if results.detections:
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
                    else:
                        logging.debug("Không thấy khuôn mặt.")
                        if DEBUG_NO_FACE and (time.time() - self.no_face_debug_time > DEBUG_FRAME_INTERVAL):
                            debug_path = os.path.join(DEBUG_FRAME_DIR, f"no_face_{uuid.uuid4().hex}.jpg")
                            cv2.imwrite(debug_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
                            self.no_face_debug_time = time.time()
                except Exception as e:
                    self.status_signal.emit(f"Lỗi Mediapipe: {e}")
                    logging.error(f"Lỗi Mediapipe: {e}")

            # Vẽ ô vuông đỏ chỉ khi được bật
            if self.enable_red_box:
                cv2.rectangle(frame, RED_BOX_TOP_LEFT, RED_BOX_BOTTOM_RIGHT, (0, 0, 255), 2)

            self.recognition_counter += 1
            if self.recognition_counter % RECOGNITION_FREQUENCY == 0 and self.face_locations and self.enable_face_detection:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                if rgb_frame.min() < 0 or rgb_frame.max() > 255:
                    rgb_frame = np.clip(rgb_frame, 0, 255).astype(np.uint8)

                futures = [
                    self.executor.submit(recognize_face, rgb_frame, loc, EMPLOYEE_MAPPING)
                    for loc in self.face_locations
                ]
                new_recognized_faces = []
                for future in futures:
                    (top, right, bottom, left), id_name, display_name, timestamp = future.result()
                    new_recognized_faces.append((top, right, bottom, left, id_name, display_name, timestamp))
                    
                    # Cải thiện logic kiểm tra để tránh duplicate
                    if id_name != "Unknown" and not id_name.startswith("unknown_") and id_name not in self.slack_sent_ids:
                        current_time = time.time()
                        last_time = self.last_slack_time.get(id_name, 0)
                        
                        # Kiểm tra thời gian tối thiểu giữa các lần gửi
                        if current_time - last_time >= RECOGNITION_INTERVAL:
                            # Kiểm tra xem ID này có đang được xử lý không
                            if id_name not in self.processing_slack_ids:
                                logging.debug(f"Kiểm tra id_name {id_name} vs last_slack_id {self.last_slack_id}")
                                
                                # Sử dụng lock để đồng bộ hóa
                                with self.slack_lock:
                                    # Kiểm tra lại sau khi acquire lock
                                    if id_name not in self.processing_slack_ids:
                                        # Đánh dấu ID này đang được xử lý NGAY LẬP TỨC
                                        self.processing_slack_ids.add(id_name)
                                        self.last_slack_id = id_name
                                        self.last_slack_time[id_name] = current_time
                                        
                                        # Thêm ID vào set đã gửi để tránh duplicate
                                        self.slack_sent_ids.add(id_name)
                                        
                                        slack_thread = Thread(
                                            target=self.send_slack_image,
                                            args=(display_name, id_name),
                                            daemon=True
                                        )
                                        slack_thread.start()
                                        logging.info(f"Bắt đầu gửi Slack cho ID: {id_name}")
                                    else:
                                        logging.debug(f"ID {id_name} đã được đánh dấu xử lý, bỏ qua")
                            else:
                                logging.debug(f"ID {id_name} đang được xử lý, bỏ qua")
                        else:
                            logging.debug(f"Chưa đủ thời gian để gửi lại cho ID {id_name} (cần {RECOGNITION_INTERVAL - (current_time - last_time):.1f}s nữa)")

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
                
                # Hiển thị thông tin nhân viên
                if id_name and not id_name.startswith("unknown_"):
                    # Hiển thị nhân viên với màu xanh lá
                    put_text_pil(frame, f"👤 {display_name}", (left, top - 40), font_size=12, text_color=(0, 255, 0))
                    put_text_pil(frame, f"ID: {id_name}", (left, top - 20), font_size=10, text_color=(0, 255, 0))
                else:
                    # Hiển thị Unknown
                    put_text_pil(frame, f"❓ {display_name}", (left, top - 20), font_size=12, text_color=(0, 0, 255))

            if self.cap.isOpened() and self.face_detection:
                text_ready = "Chế độ Chấm công" if self.mode == "Chấm công" else "Chế độ Cân sản lượng"
                text_ready_position_x = (FRAME_WIDTH - len(text_ready) * 6) // 2
                text_ready_position_y = RED_BOX_BOTTOM_RIGHT[1] + 20
                put_text_pil(frame, text_ready, (text_ready_position_x, text_ready_position_y), font_size=18, text_color=(0, 255, 0))

                # Hiển thị thông tin nhân viên
                if self.recognized_faces:
                    face_info = self.recognized_faces[0]
                    display_name = face_info[5]
                    text_status = f"👤 Nhân viên: {display_name}"
                    text_color = (255, 255, 255)  # Màu trắng cho nhân viên
                else:
                    text_status = "Không phát hiện gương mặt"
                    text_color = (255, 255, 255)
                
                text_status_position_x = (FRAME_WIDTH - len(text_status) * 6) // 2
                text_status_position_y = text_ready_position_y + 20
                put_text_pil(frame, text_status, (text_status_position_x, text_status_position_y), font_size=18, text_color=text_color)

            self.change_pixmap_signal.emit(frame)

            self.frame_count += 1
            if time.time() - self.start_time > 1:
                fps = self.frame_count / (time.time() - self.start_time)
                self.fps_signal.emit(fps)  # Gửi FPS qua signal riêng
                self.frame_count = 0
                self.start_time = time.time()

            if time.time() - loop_start_time > 1:
                debug_path = os.path.join(DEBUG_FRAME_DIR, f"hang_frame_{uuid.uuid4().hex}.jpg")
                cv2.imwrite(debug_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
                self.status_signal.emit(f"Lưu khung hình debug khi treo: {debug_path}")
                debug_log(f"Lưu khung hình debug khi treo: {debug_path}")

            # Chạy cleanup debug frames định kỳ
            if not hasattr(self, 'last_cleanup_time'):
                self.last_cleanup_time = time.time()
            
            if time.time() - self.last_cleanup_time > CLEANUP_INTERVAL:
                try:
                    cleanup_result = schedule_cleanup()
                    if cleanup_result and cleanup_result['deleted_count'] > 0:
                        self.status_signal.emit(f"🧹 Đã xóa {cleanup_result['deleted_count']} ảnh debug cũ, giải phóng {cleanup_result['freed_space_mb']:.2f} MB")
                    self.last_cleanup_time = time.time()
                except Exception as e:
                    debug_log(f"❌ Lỗi cleanup debug frames: {e}")
                    logging.error(f"Lỗi cleanup debug frames: {e}")

            self.msleep(1)

    def send_slack_image(self, display_name, id_name):
        """Gửi ảnh Slack và phát âm thanh với cải thiện đồng bộ hóa"""
        try:
            # Log bắt đầu xử lý
            logging.info(f"🚀 Bắt đầu xử lý send_slack_image cho ID: {id_name}")
            
            # Phát âm thanh - chỉ phát khi không phải Unknown
            if id_name != "Unknown" and not id_name.startswith("unknown_") and (id_name not in self.last_played or time.time() - self.last_played.get(id_name, 0) > RECOGNITION_INTERVAL):
                self.last_played[id_name] = time.time()
                audio_dir = AUDIO_DIR if self.mode == "Chấm công" else AUDIO_KSL_DIR
                generate_and_play_audio(id_name, display_name, audio_dir, self.mode)

            # Chụp ảnh độ phân giải cao từ camera hiện tại
            print(f"📸 Chụp ảnh độ phân giải cao cho ID: {id_name}")
            frame_full_hd = self.capture_high_resolution_image()
            if frame_full_hd is None:
                self.status_signal.emit(f"Không thể chụp ảnh {self.mode} độ phân giải cao cho ID: {id_name}")
                logging.error(f"Không thể chụp ảnh {self.mode} độ phân giải cao cho ID: {id_name}")
                return False

            # Lưu ảnh camera hiện tại
            timestamp_str = str(int(time.time()))
            image_path = os.path.join(DEBUG_FRAME_DIR, f"{'attendance' if self.mode == 'Chấm công' else 'ksl'}_{id_name}_{timestamp_str}.jpg")
            success = cv2.imwrite(image_path, frame_full_hd, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
            if not success or not os.path.exists(image_path):
                self.status_signal.emit(f"Không thể lưu ảnh: {image_path}")
                logging.error(f"Không thể lưu ảnh: {image_path}")
                return False

            file_size = os.path.getsize(image_path) / (1024 * 1024)
            self.status_signal.emit(f"Đã lưu ảnh {self.mode} chất lượng cao: {image_path} ({file_size:.2f} MB)")
            logging.info(f"Đã lưu ảnh: {image_path} ({file_size:.2f} MB) cho ID: {id_name}")

            # Chụp ảnh từ camera khác nếu có và ở chế độ Cân sản lượng
            other_camera_path = None
            if self.other_camera_cap and self.other_camera_cap.isOpened() and self.mode == "Cân sản lượng":
                try:
                    print(f"📸 Chụp ảnh camera phụ cho ID: {id_name}")
                    
                    # Chụp ảnh độ phân giải cao từ camera phụ
                    try:
                        other_frame = self.capture_high_resolution_from_other_camera()
                        if other_frame is not None and other_frame.size > 0:
                            # Kiểm tra frame không đen
                            if other_frame.mean() > 10:  # Kiểm tra độ sáng trung bình
                                other_camera_path = os.path.join(DEBUG_FRAME_DIR, f"{'attendance' if self.mode == 'Chấm công' else 'ksl'}_other_{id_name}_{timestamp_str}.jpg")
                                success_other = cv2.imwrite(other_camera_path, other_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
                                if success_other and os.path.exists(other_camera_path):
                                    other_file_size = os.path.getsize(other_camera_path) / (1024 * 1024)
                                    self.status_signal.emit(f"Đã lưu ảnh camera phụ độ phân giải cao: {other_camera_path} ({other_file_size:.2f} MB, {other_frame.shape[1]}x{other_frame.shape[0]})")
                                    logging.info(f"Đã lưu ảnh camera phụ độ phân giải cao: {other_camera_path} ({other_file_size:.2f} MB, {other_frame.shape[1]}x{other_frame.shape[0]}) cho ID: {id_name}")
                                else:
                                    other_camera_path = None
                                    self.status_signal.emit(f"Không thể lưu ảnh camera phụ")
                                    logging.warning(f"Không thể lưu ảnh camera phụ cho ID: {id_name}")
                            else:
                                self.status_signal.emit(f"Frame camera phụ quá tối (độ sáng: {other_frame.mean():.1f})")
                                logging.warning(f"Frame camera phụ quá tối cho ID: {id_name}")
                                other_camera_path = None
                        else:
                            self.status_signal.emit(f"Không thể chụp ảnh độ phân giải cao từ camera phụ")
                            logging.warning(f"Không thể chụp ảnh độ phân giải cao từ camera phụ cho ID: {id_name}")
                            other_camera_path = None
                        
                    except Exception as e:
                        self.status_signal.emit(f"Lỗi khi đọc frame camera phụ: {e}")
                        logging.error(f"Lỗi khi đọc frame camera phụ cho ID {id_name}: {e}")
                        other_camera_path = None
                        
                except Exception as e:
                    self.status_signal.emit(f"Lỗi khi chụp ảnh camera phụ: {e}")
                    logging.error(f"Lỗi khi chụp ảnh camera phụ cho ID {id_name}: {e}")

            # Gửi ảnh lên Slack
            channel_id = CHANNEL_ID if self.mode == "Chấm công" else CHANNEL_ID_KSL
            self.status_signal.emit(f"Chuẩn bị gửi Slack cho ID: {id_name}, Tên: {display_name}")
            logging.debug(f"Chuẩn bị gửi Slack: {display_name}")
            
            # Gửi ảnh lên Slack sử dụng hàm thống nhất
            from slack_service import send_images_to_slack
            
            image_paths = [image_path]
            if other_camera_path:
                image_paths.append(other_camera_path)
                self.status_signal.emit(f"Chuẩn bị gửi {len(image_paths)} ảnh lên Slack cho ID: {id_name}")
            else:
                self.status_signal.emit(f"Chuẩn bị gửi 1 ảnh lên Slack cho ID: {id_name}")
            
            success = send_images_to_slack(image_paths, channel_id, display_name, time.time(), id_name, SLACK_BOT_TOKEN, self.mode)
            if success:
                self.status_signal.emit(f"Đã gửi {len(image_paths)} ảnh lên Slack cho ID: {id_name}")
                logging.info(f"Đã gửi {len(image_paths)} ảnh lên Slack cho ID: {id_name}")
            else:
                self.status_signal.emit(f"Gửi {len(image_paths)} ảnh lên Slack thất bại cho ID: {id_name}")
                logging.warning(f"Gửi {len(image_paths)} ảnh lên Slack thất bại cho ID: {id_name}")
            
            # Log kết quả
            if success:
                logging.info(f"✅ Hoàn thành send_slack_image cho ID: {id_name}")
            else:
                logging.error(f"❌ Thất bại send_slack_image cho ID: {id_name}")
            
            return success
            
        except Exception as e:
            print(f"❌ Lỗi trong send_slack_image: {e}")
            logging.error(f"Lỗi trong send_slack_image: {e}")
            self.status_signal.emit(f"Lỗi xử lý Slack cho ID: {id_name}: {e}")
            return False
        finally:
            # Luôn xóa ID khỏi processing set
            if id_name in self.processing_slack_ids:
                self.processing_slack_ids.remove(id_name)
                logging.debug(f"Đã xóa ID {id_name} khỏi processing set")

    # Các hàm send_dual_images_to_slack và send_additional_image_to_slack đã được thay thế bằng send_images_to_slack thống nhất trong slack_service.py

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

    def capture_high_resolution_image(self):
        """Chụp ảnh ở độ phân giải cao"""
        with self.cap_lock:
            try:
                # Lưu độ phân giải hiện tại
                current_width = self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
                current_height = self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
                
                # Thiết lập độ phân giải chụp ảnh
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.capture_resolution[0])
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.capture_resolution[1])
                
                # Thiết lập auto exposure để cải thiện chất lượng ảnh
                self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.75)  # Auto exposure
                
                # Đợi camera cập nhật độ phân giải và điều chỉnh các thông số
                time.sleep(0.5)
                
                # Đọc và bỏ qua một số frame đầu để camera ổn định
                for _ in range(3):
                    self.cap.read()
                    time.sleep(0.1)
                
                # Phát âm thanh shutter trước khi chụp
                if os.path.exists(SHUTTER_SOUND):
                    try:
                        from audio_service import play_audio
                        play_audio(SHUTTER_SOUND)
                        logging.info(f"Phát âm thanh shutter: {SHUTTER_SOUND}")
                    except Exception as e:
                        logging.warning(f"Không thể phát âm thanh shutter: {e}")
                
                # Chụp ảnh chính
                ret, frame = self.cap.read()
                
                # Khôi phục độ phân giải hiển thị
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.display_resolution[0])
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.display_resolution[1])
                time.sleep(0.2)
                
                if ret and frame is not None:
                    actual_width = frame.shape[1]
                    actual_height = frame.shape[0]
                    
                    # Kiểm tra chất lượng ảnh
                    brightness = frame.mean()
                    if brightness > 200:  # Ảnh quá sáng
                        logging.warning(f"Camera {self.camera_index} - Ảnh quá sáng (độ sáng: {brightness:.1f}), thử điều chỉnh")
                        # Thử chụp lại với thời gian chờ lâu hơn
                        time.sleep(0.3)
                        ret, frame = self.cap.read()
                        if ret and frame is not None:
                            brightness = frame.mean()
                            logging.info(f"Camera {self.camera_index} - Độ sáng sau điều chỉnh: {brightness:.1f}")
                    
                    logging.info(f"Camera {self.camera_index} - Chụp ảnh độ phân giải cao: {actual_width}x{actual_height}, độ sáng: {brightness:.1f}")
                    return frame
                else:
                    logging.error(f"Camera {self.camera_index} - Không thể chụp ảnh độ phân giải cao")
                    return None
                    
            except Exception as e:
                logging.error(f"Camera {self.camera_index} - Lỗi khi chụp ảnh độ phân giải cao: {e}")
                # Khôi phục độ phân giải hiển thị trong trường hợp lỗi
                try:
                    self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.display_resolution[0])
                    self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.display_resolution[1])
                except:
                    pass
                return None

    def capture_high_resolution_from_other_camera(self):
        """Chụp ảnh độ phân giải cao từ camera phụ"""
        if self.other_camera_cap is None:
            logging.error("Camera phụ không được khởi tạo")
            return None
            
        try:
            # Lưu độ phân giải hiện tại của camera phụ
            current_width = self.other_camera_cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            current_height = self.other_camera_cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            
            # Thiết lập độ phân giải cao cho camera phụ (1280x720)
            self.other_camera_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            self.other_camera_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            
            # Thiết lập auto exposure để cải thiện chất lượng ảnh
            self.other_camera_cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.75)  # Auto exposure
            
            # Đợi camera cập nhật độ phân giải và điều chỉnh các thông số
            time.sleep(0.5)
            
            # Đọc và bỏ qua một số frame đầu để camera ổn định
            for _ in range(3):
                self.other_camera_cap.read()
                time.sleep(0.1)
            
            # Phát âm thanh shutter trước khi chụp camera phụ
            if os.path.exists(SHUTTER_SOUND):
                try:
                    from audio_service import play_audio
                    play_audio(SHUTTER_SOUND)
                    logging.info(f"Phát âm thanh shutter camera phụ: {SHUTTER_SOUND}")
                except Exception as e:
                    logging.warning(f"Không thể phát âm thanh shutter camera phụ: {e}")
            
            # Chụp ảnh chính
            ret, frame = self.other_camera_cap.read()
            
            # Khôi phục độ phân giải hiển thị (640x360)
            self.other_camera_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.other_camera_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
            time.sleep(0.2)
            
            if ret and frame is not None:
                actual_width = frame.shape[1]
                actual_height = frame.shape[0]
                
                # Kiểm tra chất lượng ảnh
                brightness = frame.mean()
                if brightness > 200:  # Ảnh quá sáng
                    logging.warning(f"Camera phụ - Ảnh quá sáng (độ sáng: {brightness:.1f}), thử điều chỉnh")
                    # Thử chụp lại với thời gian chờ lâu hơn
                    time.sleep(0.3)
                    ret, frame = self.other_camera_cap.read()
                    if ret and frame is not None:
                        brightness = frame.mean()
                        logging.info(f"Camera phụ - Độ sáng sau điều chỉnh: {brightness:.1f}")
                
                logging.info(f"Camera phụ - Chụp ảnh độ phân giải cao: {actual_width}x{actual_height}, độ sáng: {brightness:.1f}")
                return frame
            else:
                logging.error("Camera phụ - Không thể chụp ảnh độ phân giải cao")
                return None
                
        except Exception as e:
            logging.error(f"Camera phụ - Lỗi khi chụp ảnh độ phân giải cao: {e}")
            # Khôi phục độ phân giải hiển thị trong trường hợp lỗi
            try:
                self.other_camera_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.other_camera_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
            except:
                pass
            return None 