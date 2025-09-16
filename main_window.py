import os
import sys
import signal
import subprocess
import platform
import logging
import uuid
import cv2
import time
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QWidget, QTextEdit, QMessageBox, QGridLayout
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap

from config import (
    DATASET_DIR, SHUTTER_SOUND, FRAME_WIDTH, FRAME_HEIGHT,
    SLACK_BOT_TOKEN, CHANNEL_ID, CHANNEL_ID_KSL, S3_BUCKET
)
from video_thread import VideoThread
from audio_service import play_audio, quit_audio
from utils import capture_full_hd_image
from performance_monitor import performance_monitor
from face_cache import face_cache
from database_service import test_connection

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # Bỏ cài đặt Always on top mặc định - để người dùng tự kích hoạt nếu cần
        # self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("Face Recognition GUI - Dual Camera")
        self.setGeometry(100, 100, 1600, 500)  # Kích thước cửa sổ cho layout ngang

        # Tạo các thư mục cần thiết
        from config import create_directories
        create_directories()

        if not all([SLACK_BOT_TOKEN, CHANNEL_ID, CHANNEL_ID_KSL, S3_BUCKET]):
            logging.warning("SLACK_BOT_TOKEN, CHANNEL_ID, CHANNEL_ID_KSL, hoặc S3_BUCKET không được cấu hình")

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)

        # Tạo layout cho video
        video_layout = QVBoxLayout()
        
        # Tạo label cho camera 1
        self.video_label_1 = QLabel(self)
        self.video_label_1.setFixedSize(FRAME_WIDTH, FRAME_HEIGHT)
        self.video_label_1.setStyleSheet("border: 2px solid blue;")
        self.video_label_1.setText("Camera 1")
        self.video_label_1.setAlignment(Qt.AlignCenter)
        
        # Tạo label cho camera 2
        self.video_label_2 = QLabel(self)
        self.video_label_2.setFixedSize(FRAME_WIDTH, FRAME_HEIGHT)
        self.video_label_2.setStyleSheet("border: 2px solid green;")
        self.video_label_2.setText("Camera 2")
        self.video_label_2.setAlignment(Qt.AlignCenter)
        
        # Thêm 2 camera vào layout ngang
        camera_layout = QHBoxLayout()
        camera_layout.addWidget(self.video_label_1)
        camera_layout.addWidget(self.video_label_2)
        video_layout.addLayout(camera_layout)
        
        main_layout.addLayout(video_layout)

        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)

        self.mode_button = QPushButton("Chuyển sang Cân sản lượng")
        self.mode_button.clicked.connect(self.toggle_mode)
        control_layout.addWidget(self.mode_button)

        self.capture_button = QPushButton("Chụp ảnh (Camera 1)")
        self.capture_button.clicked.connect(self.handle_capture)
        control_layout.addWidget(self.capture_button)

        self.capture_button_2 = QPushButton("Chụp ảnh (Camera 2)")
        self.capture_button_2.clicked.connect(self.handle_capture_2)
        control_layout.addWidget(self.capture_button_2)

        self.create_collection_button = QPushButton("Create Face Collection")
        self.create_collection_button.clicked.connect(self.create_face_collection)
        control_layout.addWidget(self.create_collection_button)

        self.open_dataset_button = QPushButton("Mở Dataset")
        self.open_dataset_button.clicked.connect(self.open_dataset)
        control_layout.addWidget(self.open_dataset_button)

        self.performance_button = QPushButton("Performance Stats")
        self.performance_button.clicked.connect(self.show_performance_stats)
        control_layout.addWidget(self.performance_button)

        self.test_db_button = QPushButton("Test SQL Server")
        self.test_db_button.clicked.connect(self.test_database_connection)
        control_layout.addWidget(self.test_db_button)

        self.open_web_button = QPushButton("Mở Web Tra cứu + Slack")
        self.open_web_button.clicked.connect(self.open_web_server)
        control_layout.addWidget(self.open_web_button)

        self.always_on_top_button = QPushButton("Always On Top: OFF")
        self.always_on_top = False
        self.always_on_top_button.clicked.connect(self.toggle_always_on_top)
        control_layout.addWidget(self.always_on_top_button)

        self.exit_button = QPushButton("Thoát")
        self.exit_button.clicked.connect(self.close)
        control_layout.addWidget(self.exit_button)

        self.status_log = QTextEdit()
        self.status_log.setReadOnly(True)
        control_layout.addWidget(self.status_log)

        main_layout.addWidget(control_panel)

        # Khởi tạo 2 video thread
        # Camera 0: Đầy đủ tính năng (face detection, zoom, red box)
        self.video_thread_1 = VideoThread(camera_index=0, enable_face_detection=True, enable_zoom=True, enable_red_box=True)
        self.video_thread_1.change_pixmap_signal.connect(self.update_image_1)
        self.video_thread_1.status_signal.connect(self.update_status)
        self.video_thread_1.capture_pressed_signal.connect(self.update_recognized_faces)
        self.video_thread_1.fps_signal.connect(self.update_fps_1)
        self.video_thread_1.start()

        # Camera 1: Chỉ hiển thị video, không face detection, không zoom, không red box
        # Hiển thị ở 640x360, chụp ảnh ở 1280x720
        try:
            self.video_thread_2 = VideoThread(
                camera_index=1, 
                enable_face_detection=False, 
                enable_zoom=False, 
                enable_red_box=False, 
                other_camera_cap=self.video_thread_1.cap,
                display_resolution=(640, 360),  # Độ phân giải hiển thị trên GUI
                capture_resolution=(1280, 720)   # Độ phân giải khi chụp ảnh
            )
            self.video_thread_2.change_pixmap_signal.connect(self.update_image_2)
            self.video_thread_2.status_signal.connect(self.update_status)
            self.video_thread_2.capture_pressed_signal.connect(self.update_recognized_faces)
            self.video_thread_2.fps_signal.connect(self.update_fps_2)
            self.video_thread_2.start()

            # Cập nhật tham chiếu camera cho video_thread_1 sau khi video_thread_2 đã được khởi tạo
            self.video_thread_1.other_camera_cap = self.video_thread_2.cap
            
            # Kiểm tra camera đã được khởi tạo thành công
            if self.video_thread_2.cap.isOpened():
                actual_width = self.video_thread_2.cap.get(cv2.CAP_PROP_FRAME_WIDTH)
                actual_height = self.video_thread_2.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
                self.status_log.append(f"Camera 1 - Hiển thị: {actual_width:.0f}x{actual_height:.0f}, Chụp: 1280x720")
            else:
                self.status_log.append("⚠️ Camera 1 không thể mở, chỉ sử dụng Camera 0")
                logging.warning("Camera 1 không thể mở, chỉ sử dụng Camera 0")
                
        except Exception as e:
            error_msg = f"❌ Không thể khởi tạo Camera 1: {e}"
            self.status_log.append(error_msg)
            logging.error(error_msg)
            print(error_msg)
            
            # Tạo video thread giả cho camera 1
            self.video_thread_2 = None
            self.video_label_2.setText("Camera 2\n(Không có)")
            self.video_label_2.setStyleSheet("border: 2px solid red; background-color: #f0f0f0;")

        self.current_recognized_faces = []
        
        # Biến lưu FPS cho từng camera
        self.fps_1 = 0.0
        self.fps_2 = 0.0

        signal.signal(signal.SIGINT, lambda s, f: self.close())

    def toggle_always_on_top(self):
        """Chuyển đổi trạng thái Always On Top"""
        self.always_on_top = not self.always_on_top
        if self.always_on_top:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
            self.always_on_top_button.setText("Always On Top: ON")
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
            self.always_on_top_button.setText("Always On Top: OFF")
        self.show()  # Quan trọng: cập nhật lại trạng thái cửa sổ

    def toggle_mode(self):
        """Chuyển đổi chế độ giữa Chấm công và Cân sản lượng"""
        current_mode = self.video_thread_1.mode
        new_mode = "Cân sản lượng" if current_mode == "Chấm công" else "Chấm công"
        
        # Cập nhật mode cho cả 2 camera
        self.video_thread_1.set_mode(new_mode)
        if self.video_thread_2:
            self.video_thread_2.set_mode(new_mode)
        
        self.mode_button.setText(f"Chuyển sang {'Cân sản lượng' if new_mode == 'Chấm công' else 'Chấm công'}")
        
        # Reset thông tin hình ảnh nhận diện gần nhất khi chuyển chế độ
        self.video_thread_1.reset_recognition_state()
        if self.video_thread_2:
            self.video_thread_2.reset_recognition_state()
        self.status_log.append(f"🔄 Đã reset trạng thái nhận diện khi chuyển sang chế độ: {new_mode}")

    def update_image_1(self, frame):
        """Cập nhật hình ảnh video cho camera 1"""
        qt_img = self.convert_cv_qt(frame, camera_index=1)
        self.video_label_1.setPixmap(qt_img)

    def update_image_2(self, frame):
        """Cập nhật hình ảnh video cho camera 2"""
        qt_img = self.convert_cv_qt(frame, camera_index=2)
        self.video_label_2.setPixmap(qt_img)

    def convert_cv_qt(self, frame, camera_index=1):
        """Chuyển đổi frame OpenCV sang QPixmap và thêm FPS"""
        # Thêm FPS vào frame
        fps = self.fps_1 if camera_index == 1 else self.fps_2
        if fps > 0:
            fps_text = f"FPS: {fps:.1f}"
            cv2.putText(frame, fps_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, c = rgb.shape
        bytes_per_line = c * w
        qt_image = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(qt_image).scaled(self.video_label_1.size(), Qt.KeepAspectRatio)

    def update_status(self, status):
        """Cập nhật trạng thái trong log"""
        self.status_log.append(status)
    
    def update_fps_1(self, fps):
        """Cập nhật FPS cho camera 1"""
        self.fps_1 = fps
    
    def update_fps_2(self, fps):
        """Cập nhật FPS cho camera 2"""
        self.fps_2 = fps

    def update_recognized_faces(self, recognized_faces):
        """Cập nhật danh sách khuôn mặt đã nhận diện"""
        self.current_recognized_faces = recognized_faces

    def handle_capture(self):
        """Xử lý sự kiện chụp ảnh từ camera 1"""
        default_dir = os.path.join(DATASET_DIR, "default")
        os.makedirs(default_dir, exist_ok=True)

        print("📸 Bắt đầu thao tác chụp ảnh từ Camera 1")
        logging.info("Bắt đầu thao tác chụp ảnh từ Camera 1")
        self.status_log.append("📸 Đang chụp ảnh từ Camera 1...")

        # Kiểm tra camera có hoạt động không
        if not self.video_thread_1.cap.isOpened():
            print("❌ Camera 1 không được mở")
            self.status_log.append("❌ Camera 1 không được mở")
            return

        try:
            # Chụp ảnh trực tiếp từ camera (không sử dụng executor để tránh treo)
            with self.video_thread_1.cap_lock:
                # Đọc frame hiện tại
                ret, frame = self.video_thread_1.cap.read()
                if not ret or frame is None:
                    print("❌ Không thể đọc frame từ Camera 1")
                    self.status_log.append("❌ Không thể đọc frame từ Camera 1")
                    return

                # Kiểm tra frame có hợp lệ không
                if frame.size == 0 or frame.shape[2] != 3:
                    print("❌ Frame từ Camera 1 không hợp lệ")
                    self.status_log.append("❌ Frame từ Camera 1 không hợp lệ")
                    return

                print(f"✅ Đọc frame thành công: {frame.shape}")
                self.status_log.append(f"✅ Đọc frame thành công: {frame.shape}")

                # Sử dụng frame hiện tại thay vì Full HD để tránh treo
                frame_to_save = frame

        except Exception as e:
            print(f"❌ Lỗi khi chụp ảnh từ Camera 1: {e}")
            self.status_log.append(f"❌ Lỗi khi chụp ảnh từ Camera 1: {e}")
            return

        # Lưu ảnh
        image_path = os.path.join(default_dir, f"camera1_{uuid.uuid4().hex}.jpg")
        print(f"📄 Chuẩn bị lưu ảnh tại: {image_path}")
        logging.info(f"Chuẩn bị lưu ảnh tại: {image_path}")

        try:
            success = cv2.imwrite(image_path, frame_to_save, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
            if success:
                file_size = os.path.getsize(image_path) / (1024 * 1024)
                print(f"✅ Đã lưu ảnh từ Camera 1: {image_path} ({file_size:.2f} MB)")
                self.status_log.append(f"✅ Đã lưu ảnh từ Camera 1: {image_path}")
                logging.info(f"Đã lưu ảnh từ Camera 1: {image_path} ({file_size:.2f} MB)")
                
                # Phát âm thanh
                if os.path.exists(SHUTTER_SOUND):
                    print(f"🔊 Phát âm thanh chụp ảnh: {SHUTTER_SOUND}")
                    play_audio(SHUTTER_SOUND)
                else:
                    print(f"⚠️ Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
                    self.status_log.append(f"⚠️ Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
                    logging.warning(f"Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
            else:
                print(f"❌ Không thể lưu ảnh: {image_path}")
                self.status_log.append(f"❌ Không thể lưu ảnh: {image_path}")
                logging.error(f"Không thể lưu ảnh: {image_path}")
                
        except Exception as e:
            print(f"❌ Lỗi khi lưu ảnh: {e}")
            self.status_log.append(f"❌ Lỗi khi lưu ảnh: {e}")
            logging.error(f"Lỗi khi lưu ảnh: {e}")

    def handle_capture_2(self):
        """Xử lý sự kiện chụp ảnh từ camera 2 với chế độ HD"""
        default_dir = os.path.join(DATASET_DIR, "default")
        os.makedirs(default_dir, exist_ok=True)

        print("📸 Bắt đầu thao tác chụp ảnh HD từ Camera 2")
        logging.info("Bắt đầu thao tác chụp ảnh HD từ Camera 2")
        self.status_log.append("📸 Đang chụp ảnh HD từ Camera 2...")

        # Kiểm tra camera có hoạt động không
        if not self.video_thread_2 or not self.video_thread_2.cap.isOpened():
            print("❌ Camera 2 không được mở")
            self.status_log.append("❌ Camera 2 không được mở")
            return

        try:
            # Sử dụng method capture_high_resolution_image để chụp ảnh ở độ phân giải cao
            frame = self.video_thread_2.capture_high_resolution_image()
            
            if frame is None:
                print("❌ Không thể chụp ảnh độ phân giải cao từ Camera 2")
                self.status_log.append("❌ Không thể chụp ảnh độ phân giải cao từ Camera 2")
                return

            print(f"✅ Chụp ảnh HD thành công: {frame.shape}")
            self.status_log.append(f"✅ Chụp ảnh HD thành công: {frame.shape}")

        except Exception as e:
            print(f"❌ Lỗi khi chụp ảnh từ Camera 2: {e}")
            self.status_log.append(f"❌ Lỗi khi chụp ảnh từ Camera 2: {e}")
            return

        # Lưu ảnh
        image_path = os.path.join(default_dir, f"camera2_fullhd_{uuid.uuid4().hex}.jpg")
        print(f"📄 Chuẩn bị lưu ảnh tại: {image_path}")
        logging.info(f"Chuẩn bị lưu ảnh tại: {image_path}")

        try:
            success = cv2.imwrite(image_path, frame, [int(cv2.IMWRITE_JPEG_QUALITY), 100])
            if success:
                file_size = os.path.getsize(image_path) / (1024 * 1024)
                print(f"✅ Đã lưu ảnh HD từ Camera 2: {image_path} ({file_size:.2f} MB)")
                self.status_log.append(f"✅ Đã lưu ảnh HD từ Camera 2: {image_path}")
                logging.info(f"Đã lưu ảnh HD từ Camera 2: {image_path} ({file_size:.2f} MB)")
                if os.path.exists(SHUTTER_SOUND):
                    print(f"🔊 Phát âm thanh chụp ảnh: {SHUTTER_SOUND}")
                    play_audio(SHUTTER_SOUND)
                else:
                    print(f"⚠️ Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
                    self.status_log.append(f"⚠️ Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
                    logging.warning(f"Không tìm thấy file âm thanh: {SHUTTER_SOUND}")
            else:
                print(f"❌ Không thể lưu ảnh: {image_path}")
                self.status_log.append(f"❌ Không thể lưu ảnh: {image_path}")
                logging.error(f"Không thể lưu ảnh: {image_path}")
        except Exception as e:
            print(f"❌ Lỗi khi lưu ảnh: {e}")
            self.status_log.append(f"❌ Lỗi khi lưu ảnh: {e}")
            logging.error(f"Lỗi khi lưu ảnh: {e}")

    def create_face_collection(self):
        """Tạo face collection"""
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
        """Mở thư mục dataset"""
        try:
            if platform.system() == "Windows":
                os.startfile(DATASET_DIR)
            elif platform.system() == "Darwin":
                subprocess.run(["open", DATASET_DIR], check=True)
            else:
                subprocess.run(["xdg-open", DATASET_DIR], check=True)
            self.status_log.append(f"Opened dataset folder: {DATASET_DIR}")
            logging.info(f"Opened dataset folder: {DATASET_DIR}")
        except Exception as e:
            self.status_log.append(f"Error opening dataset folder: {e}")
            logging.error(f"Error opening dataset folder: {e}")

    def show_performance_stats(self):
        """Hiển thị thống kê hiệu năng"""
        stats = performance_monitor.get_stats()
        cache_stats = face_cache.get_cache_stats()
        
        message = "📊 Performance Statistics:\n\n"
        
        if stats:
            for operation, data in stats.items():
                message += f"🔹 {operation}:\n"
                message += f"   - Average: {data['avg']:.3f}s\n"
                message += f"   - Min: {data['min']:.3f}s\n"
                message += f"   - Max: {data['max']:.3f}s\n"
                message += f"   - Count: {data['count']}\n\n"
        else:
            message += "No performance data available yet.\n\n"
        
        message += f"🎯 Cache Statistics:\n"
        message += f"   - Total cached faces: {cache_stats['total_cached']}\n"
        message += f"   - Cache duration: {cache_stats['cache_duration']}s\n"
        
        QMessageBox.information(self, "Performance Statistics", message)

    def test_database_connection(self):
        """Test kết nối SQL Server"""
        self.status_log.append("Đang test kết nối SQL Server...")
        try:
            if test_connection():
                self.status_log.append("✅ Kết nối SQL Server thành công")
                QMessageBox.information(self, "Kết nối SQL Server", "✅ Kết nối SQL Server thành công!")
            else:
                self.status_log.append("❌ Kết nối SQL Server thất bại")
                QMessageBox.warning(self, "Kết nối SQL Server", "❌ Kết nối SQL Server thất bại!\nVui lòng kiểm tra thông tin trong file .env")
        except Exception as e:
            self.status_log.append(f"❌ Lỗi test kết nối SQL Server: {e}")
            QMessageBox.critical(self, "Lỗi SQL Server", f"❌ Lỗi test kết nối SQL Server:\n{e}")

    def open_web_server(self):
        """Mở web tra cứu và Slack trong trình duyệt"""
        try:
            import webbrowser
            
            # Mở trang web tra cứu
            webbrowser.open('https://chamcong-ksl.bingoexv.com/')
            self.status_log.append("✅ Đã mở trang web tra cứu: https://chamcong-ksl.bingoexv.com/")
            print("✅ Đã mở trang web tra cứu: https://chamcong-ksl.bingoexv.com/")
            
            # Mở Slack channel
            webbrowser.open('https://app.slack.com/client/T08USM4RUHW/C092HBLTZC2')
            self.status_log.append("✅ Đã mở Slack channel: https://app.slack.com/client/T08USM4RUHW/C092HBLTZC2")
            print("✅ Đã mở Slack channel: https://app.slack.com/client/T08USM4RUHW/C092HBLTZC2")
            
        except Exception as e:
            self.status_log.append(f"❌ Lỗi mở web: {e}")
            print(f"❌ Lỗi mở web: {e}")

    def closeEvent(self, event):
        """Xử lý sự kiện đóng cửa sổ"""
        self.video_thread_1.stop()
        if self.video_thread_2:
            self.video_thread_2.stop()
        quit_audio()
        event.accept() 