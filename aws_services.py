import os
import time
import uuid
import logging
import cv2
import boto3
from botocore.exceptions import ClientError
from config import FACE_COLLECTION_ID, S3_BUCKET, S3_PREFIX_CHAMCONG, S3_PREFIX_KSL, PRESIGNED_URL_EXPIRY
from performance_monitor import performance_monitor
from face_cache import face_cache
# Removed import to prevent duplicate records
# from database_service import insert_thong_ke_san_luong

# Cấu hình AWS
session = boto3.Session()
rekognition = session.client('rekognition')
s3_client = session.client('s3')

def check_collection_exists():
    """Kiểm tra collection tồn tại"""
    try:
        rekognition.describe_collection(CollectionId=FACE_COLLECTION_ID)
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            logging.warning(f"Collection {FACE_COLLECTION_ID} không tồn tại")
            return False
        raise e

def upload_to_s3(image_path, bucket, prefix, name=None, mode=None, trello_id=None):
    """Tải ảnh lên S3 và tạo presigned URL, sau đó lưu vào SQL Server chỉ khi ở chế độ Cân sản lượng"""
    performance_monitor.start_timer('s3_upload')
    try:
        file_name = os.path.basename(image_path)
        s3_key = f"{prefix}{file_name}"
        s3_client.upload_file(image_path, bucket, s3_key)
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': bucket, 'Key': s3_key},
            ExpiresIn=PRESIGNED_URL_EXPIRY
        )
        duration = performance_monitor.end_timer('s3_upload')
        print(f"✅ Đã tải ảnh lên S3 và tạo presigned URL: {presigned_url} (mất {duration:.3f}s)")
        logging.info(f"Đã tải ảnh lên S3 và tạo presigned URL: {presigned_url} (mất {duration:.3f}s)")
        
        # Thông tin sẽ được lưu trong slack_service.py để tránh duplicate
        if mode == "Cân sản lượng" and name and name != "Unknown":
            print(f"📊 Chế độ Cân sản lượng - Thông tin sẽ được lưu trong slack_service.py")
            logging.info(f"Chế độ Cân sản lượng - Thông tin sẽ được lưu trong slack_service.py")
        elif mode == "Chấm công":
            print(f"📝 Chế độ Chấm công - Không lưu vào SQL Server")
            logging.info(f"Chế độ Chấm công - Không lưu vào SQL Server")
        
        return presigned_url
    except ClientError as e:
        performance_monitor.end_timer('s3_upload')
        print(f"❌ Lỗi tải ảnh lên S3 hoặc tạo presigned URL: {e}")
        logging.error(f"Lỗi tải ảnh lên S3 hoặc tạo presigned URL: {e}")
        return None

def recognize_face(rgb_frame, location, employee_mapping):
    """Nhận diện khuôn mặt sử dụng AWS Rekognition với cache (chỉ cho nhân viên)"""
    performance_monitor.start_timer('face_recognition')
    
    # Kiểm tra cache trước
    cached_result = face_cache.get_cached_result(rgb_frame, location)
    if cached_result:
        performance_monitor.end_timer('face_recognition')
        logging.info("✅ Sử dụng kết quả từ cache")
        return cached_result
    
    top, right, bottom, left = location
    try:
        if right - left < 50 or bottom - top < 50:
            print("⚠️ Khuôn mặt quá nhỏ để nhận diện")
            logging.warning("Khuôn mặt quá nhỏ để nhận diện.")
            result = (location, "Unknown", "Unknown", time.time())
            performance_monitor.end_timer('face_recognition')
            return result

        if not check_collection_exists():
            print(f"🔍 Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
            logging.info(f"Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
            result = (location, "Unknown", "Unknown", time.time())
            performance_monitor.end_timer('face_recognition')
            return result

        face_img = rgb_frame[top:bottom, left:right]
        
        # Kiểm tra chất lượng ảnh khuôn mặt
        if face_img.size == 0 or face_img.shape[0] < 20 or face_img.shape[1] < 20:
            print("⚠️ Ảnh khuôn mặt quá nhỏ hoặc không hợp lệ")
            logging.warning("Ảnh khuôn mặt quá nhỏ hoặc không hợp lệ")
            result = (location, "Unknown", "Unknown", time.time())
            performance_monitor.end_timer('face_recognition')
            return result
        
        # Kiểm tra độ tương phản của ảnh
        gray_face = cv2.cvtColor(face_img, cv2.COLOR_RGB2GRAY)
        contrast = gray_face.std()
        if contrast < 10:  # Độ tương phản quá thấp
            print(f"⚠️ Ảnh khuôn mặt có độ tương phản thấp ({contrast:.1f}), coi là Unknown")
            logging.warning(f"Ảnh khuôn mặt có độ tương phản thấp ({contrast:.1f}), coi là Unknown")
            result = (location, "Unknown", "Unknown", time.time())
            performance_monitor.end_timer('face_recognition')
            return result
        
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
                    display_name = "Unknown"
                else:
                    # Xử lý nhận diện nhân viên
                    normalized_id = str(int(external_id.lstrip("0")))
                    id_name = external_id
                    display_name = employee_mapping.get(normalized_id, "Unknown")
                    print(f"✅ Nhận diện nhân viên: {display_name} (ID: {id_name}), Độ tương đồng: {confidence}%")
                    logging.info(f"Nhận diện nhân viên: {display_name} (ID: {id_name}), Độ tương đồng: {confidence}%")
            else:
                print(f"⚠️ Độ tương đồng thấp ({confidence}%), coi là Unknown")
                logging.warning(f"Độ tương đồng thấp ({confidence}%), coi là Unknown")

        if os.path.exists(image_path):
            os.remove(image_path)
        
        result = (location, id_name, display_name, timestamp)
        
        # Lưu vào cache nếu nhận diện thành công
        if id_name != "Unknown":
            face_cache.cache_result(rgb_frame, location, result)
        
        duration = performance_monitor.end_timer('face_recognition')
        logging.info(f"⏱️ Nhận diện khuôn mặt mất {duration:.3f}s")
        
        return result
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'ResourceNotFoundException':
            print(f"🔍 Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
            logging.info(f"Collection {FACE_COLLECTION_ID} không tồn tại, coi là Unknown")
        elif error_code == 'InvalidParameterException' and 'no faces in the image' in str(e).lower():
            print(f"⚠️ Không phát hiện khuôn mặt trong ảnh, coi là Unknown")
            logging.warning(f"Không phát hiện khuôn mặt trong ảnh, coi là Unknown")
            
            # Lưu ảnh debug để kiểm tra
            try:
                debug_dir = "debug_frames"
                os.makedirs(debug_dir, exist_ok=True)
                debug_path = os.path.join(debug_dir, f"no_face_detected_{uuid.uuid4().hex}.jpg")
                cv2.imwrite(debug_path, face_img, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
                print(f"📸 Đã lưu ảnh debug: {debug_path}")
                logging.info(f"Đã lưu ảnh debug: {debug_path}")
            except Exception as debug_e:
                print(f"⚠️ Không thể lưu ảnh debug: {debug_e}")
                logging.warning(f"Không thể lưu ảnh debug: {debug_e}")
        else:
            print(f"❌ Lỗi nhận diện khuôn mặt: {e}")
            logging.error(f"Lỗi nhận diện khuôn mặt: {e}")
        if os.path.exists(image_path):
            os.remove(image_path)
        result = (location, "Unknown", "Unknown", time.time())
        performance_monitor.end_timer('face_recognition')
        return result
    except Exception as e:
        print(f"❌ Lỗi nhận diện khuôn mặt: {e}")
        logging.error(f"Lỗi nhận diện khuôn mặt: {e}")
        if os.path.exists(image_path):
            os.remove(image_path)
        result = (location, "Unknown", "Unknown", time.time())
        performance_monitor.end_timer('face_recognition')
        return result 