import cv2
import numpy as np
import time
import uuid
import logging
from PIL import Image, ImageDraw, ImageFont
from config import (
    FONT_PATH, FONT_SIZE_NAME, FONT_SIZE_STATUS, 
    ORIGINAL_WIDTH, ORIGINAL_HEIGHT, FRAME_WIDTH, FRAME_HEIGHT,
    ZOOM_ENABLED, ZOOM_FACTOR, RED_BOX_TOP_LEFT, RED_BOX_BOTTOM_RIGHT
)

def capture_full_hd_image(cap, lock):
    """Chụp ảnh Full HD"""
    with lock:
        try:
            current_width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            current_height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            
            # Thiết lập độ phân giải Full HD
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, ORIGINAL_WIDTH)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, ORIGINAL_HEIGHT)
            time.sleep(0.2)  # Tăng thời gian chờ
            
            # Kiểm tra độ phân giải thực tế
            actual_width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            actual_height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            
            ret, frame = cap.read()
            if not ret or frame is None:
                logging.error("Không thể chụp khung hình Full HD")
                return None
            
            # Kiểm tra kích thước frame thực tế
            if frame.shape[1] != ORIGINAL_WIDTH or frame.shape[0] != ORIGINAL_HEIGHT:
                logging.warning(f"Camera không hỗ trợ Full HD. Thực tế: {frame.shape[1]}x{frame.shape[0]}, Mong muốn: {ORIGINAL_WIDTH}x{ORIGINAL_HEIGHT}")
            
            # Khôi phục độ phân giải ban đầu
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, current_width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, current_height)
            time.sleep(0.1)
            
            logging.debug(f"Đã chụp ảnh: shape={frame.shape}, Độ phân giải thực tế: {actual_width:.0f}x{actual_height:.0f}")
            return frame
        except Exception as e:
            logging.error(f"Lỗi chụp ảnh Full HD: {e}")
            return None
        finally:
            time.sleep(0.1)

def put_text_pil(frame, text, position, font_size=FONT_SIZE_NAME, text_color=(0, 255, 0)):
    """Vẽ văn bản với font TrueType"""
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

def is_face_in_red_box(face_location):
    """Kiểm tra khuôn mặt trong khung đỏ"""
    top, right, bottom, left = face_location
    box_left, box_top = RED_BOX_TOP_LEFT
    box_right, box_bottom = RED_BOX_BOTTOM_RIGHT
    face_center_x = (left + right) // 2
    face_center_y = (top + bottom) // 2
    return (box_left <= face_center_x <= box_right and
            box_top <= face_center_y <= box_bottom)

def apply_zoom(frame):
    """Áp dụng zoom cho frame nếu được bật"""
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
            return zoomed_frame
    return frame 