import os
import boto3
from pathlib import Path
import logging
import pygame.mixer
from gtts import gTTS  # Thêm gTTS để tạo âm thanh

# Thiết lập logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Cấu hình AWS (sử dụng cấu hình mặc định từ AWS CLI)
session = boto3.Session()
rekognition = session.client('rekognition')

# Cấu hình thông tin cục bộ
FACE_COLLECTION_ID = "face-collection-1"  # Tên collection
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_PATH, "dataset")
AUDIO_DIR = os.path.join(BASE_PATH, "audio")

# Khởi tạo pygame.mixer
pygame.mixer.init()

def create_face_collection():
    """Tạo Face Collection nếu chưa tồn tại."""
    try:
        response = rekognition.describe_collection(CollectionId=FACE_COLLECTION_ID)
        logging.info(f"Face Collection {FACE_COLLECTION_ID} đã tồn tại.")
        return True
    except rekognition.exceptions.ResourceNotFoundException:
        try:
            response = rekognition.create_collection(CollectionId=FACE_COLLECTION_ID)
            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                logging.info(f"Đã tạo Face Collection: {FACE_COLLECTION_ID}")
                return True
        except Exception as e:
            logging.error(f"Lỗi khi tạo Face Collection: {e}")
            return False
    except Exception as e:
        logging.error(f"Lỗi khi kiểm tra Face Collection: {e}")
        return False

def get_existing_face_ids():
    """Lấy danh sách các ExternalImageId đã tồn tại trong Face Collection."""
    existing_ids = set()
    try:
        response = rekognition.list_faces(CollectionId=FACE_COLLECTION_ID, MaxResults=1000)
        for face in response['Faces']:
            existing_ids.add(face['ExternalImageId'])
        next_token = response.get('NextToken')
        while next_token:
            response = rekognition.list_faces(CollectionId=FACE_COLLECTION_ID, MaxResults=1000, NextToken=next_token)
            for face in response['Faces']:
                existing_ids.add(face['ExternalImageId'])
            next_token = response.get('NextToken')
        logging.info(f"Đã lấy {len(existing_ids)} ID hiện có trong collection")
        return existing_ids
    except Exception as e:
        logging.error(f"Lỗi khi lấy danh sách ID từ Face Collection: {e}")
        return set()

def play_sound_for_id(employee_id):
    """Tạo và phát âm thanh cho ID đã tồn tại."""
    sound_file = os.path.join(AUDIO_DIR, f"da_ton_tai_id_{employee_id}.mp3")
    if not os.path.exists(sound_file):
        logging.info(f"Tệp {sound_file} không tồn tại, tạo mới bằng gTTS...")
        os.makedirs(AUDIO_DIR, exist_ok=True)
        tts_text = f"Đã tồn tại dữ liệu của id số {employee_id}"
        tts = gTTS(text=tts_text, lang='vi')  # Tạo âm thanh tiếng Việt
        tts.save(sound_file)
        logging.info(f"Đã tạo âm thanh tại {sound_file}")
    pygame.mixer.Sound(sound_file).play()
    logging.info(f"Phát âm thanh 'Đã tồn tại dữ liệu của id số {employee_id}' từ {sound_file}")

def ask_user_confirmation(employee_id):
    """Hỏi người dùng có muốn xử lý ID đã tồn tại hay không."""
    while True:
        response = input(f"ID {employee_id} đã tồn tại trong collection. Bạn có muốn xử lý lại không? (Y/N): ").strip().upper()
        if response in ['Y', 'YES']:
            logging.info(f"Người dùng chọn xử lý lại ID {employee_id}")
            return True
        elif response in ['N', 'NO']:
            logging.info(f"Người dùng chọn bỏ qua ID {employee_id}")
            return False
        else:
            print("Vui lòng nhập Y (đồng ý) hoặc N (bỏ qua)")

def index_faces_from_dataset():
    """Đọc các thư mục id trong dataset và thêm khuôn mặt vào Face Collection nếu ID chưa tồn tại, bỏ qua thư mục default."""
    if not os.path.exists(DATASET_DIR):
        logging.error(f"Thư mục dataset không tồn tại: {DATASET_DIR}")
        return False

    total_images = 0
    indexed_faces = 0
    existing_ids = get_existing_face_ids()

    # Duyệt qua các thư mục con trong dataset
    for employee_id_dir in os.listdir(DATASET_DIR):
        employee_id_path = os.path.join(DATASET_DIR, employee_id_dir)
        if os.path.isdir(employee_id_path) and employee_id_dir != "default":  # Bỏ qua thư mục default
            employee_id = employee_id_dir  # Sử dụng tên thư mục làm ID
            if employee_id not in existing_ids:
                logging.info(f"ID {employee_id} chưa tồn tại, thêm vào collection")
                for filename in os.listdir(employee_id_path):
                    if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                        image_path = os.path.join(employee_id_path, filename)
                        try:
                            with open(image_path, 'rb') as image_file:
                                response = rekognition.index_faces(
                                    CollectionId=FACE_COLLECTION_ID,
                                    Image={'Bytes': image_file.read()},
                                    ExternalImageId=employee_id  # Gắn ID nhân viên làm ExternalImageId
                                )
                            if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                                indexed_faces += len(response['FaceRecords'])
                                total_images += 1
                                logging.info(f"Đã thêm ảnh {filename} của nhân viên {employee_id} vào collection")
                        except Exception as e:
                            logging.error(f"Lỗi khi thêm ảnh {image_path}: {e}")
            else:
                logging.info(f"ID {employee_id} đã tồn tại, phát âm thanh và hỏi người dùng...")
                # Phát âm thanh thông báo
                play_sound_for_id(employee_id)
                
                # Hỏi người dùng có muốn xử lý lại không
                if ask_user_confirmation(employee_id):
                    # Người dùng chọn xử lý lại
                    logging.info(f"Bắt đầu xử lý lại ID {employee_id}")
                    for filename in os.listdir(employee_id_path):
                        if filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                            image_path = os.path.join(employee_id_path, filename)
                            try:
                                with open(image_path, 'rb') as image_file:
                                    response = rekognition.index_faces(
                                        CollectionId=FACE_COLLECTION_ID,
                                        Image={'Bytes': image_file.read()},
                                        ExternalImageId=employee_id
                                    )
                                if response['ResponseMetadata']['HTTPStatusCode'] == 200:
                                    indexed_faces += len(response['FaceRecords'])
                                    total_images += 1
                                    logging.info(f"Đã thêm lại ảnh {filename} của nhân viên {employee_id} vào collection")
                            except Exception as e:
                                logging.error(f"Lỗi khi thêm lại ảnh {image_path}: {e}")
                else:
                    # Người dùng chọn bỏ qua
                    logging.info(f"Bỏ qua ID {employee_id} theo yêu cầu của người dùng")
                    continue

    logging.info(f"Đã xử lý {total_images} ảnh, thêm thành công {indexed_faces} khuôn mặt vào collection")
    return True

def main():
    logging.info(f"Bắt đầu tạo và cập nhật Face Collection: {FACE_COLLECTION_ID}")
    if create_face_collection():
        if index_faces_from_dataset():
            logging.info("Hoàn tất tạo và cập nhật Face Collection.")
        else:
            logging.error("Lỗi khi thêm khuôn mặt vào Face Collection.")
    else:
        logging.error("Quá trình tạo Face Collection thất bại.")

if __name__ == "__main__":
    main()