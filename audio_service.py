import os
import logging
import time
import pygame.mixer
from gtts import gTTS

# Khởi tạo pygame.mixer
pygame.mixer.init()

def play_audio(audio_file):
    """Phát âm thanh"""
    try:
        pygame.mixer.Sound(audio_file).play()
        logging.info(f"Phát âm thanh: {audio_file}")
    except Exception as e:
        print(f"❌ Lỗi phát âm thanh: {e}")
        logging.error(f"Lỗi phát âm thanh: {e}")

def generate_and_play_audio_chamcong(id_name, display_name, audio_dir):
    """Tạo và phát âm thanh cho chế độ Chấm công"""
    audio_file = os.path.join(audio_dir, f"{id_name}.mp3")
    if os.path.exists(audio_file):
        print(f"🔊 Phát âm thanh chấm công hiện có: {audio_file}")
        play_audio(audio_file)
    else:
        try:
            print(f"🔊 Tạo file âm thanh chấm công cho {display_name} tại {audio_file}")
            text_to_speak = f"Xin chào {display_name}"
            tts = gTTS(text=text_to_speak, lang='vi')
            tts.save(audio_file)
            logging.info(f"Đã tạo file âm thanh chấm công: {audio_file}")
            print(f"✅ Đã tạo file âm thanh chấm công: {audio_file}")
            play_audio(audio_file)
        except Exception as e:
            print(f"❌ Lỗi tạo file âm thanh chấm công bằng gTTS: {e}")
            logging.error(f"Lỗi tạo file âm thanh chấm công bằng gTTS: {e}")

def generate_and_play_audio_ksl(id_name, display_name, audio_dir):
    """Tạo và phát âm thanh cho chế độ Cân sản lượng"""
    audio_file = os.path.join(audio_dir, f"{id_name}.mp3")
    if os.path.exists(audio_file):
        print(f"🔊 Phát âm thanh CSL hiện có: {audio_file}")
        play_audio(audio_file)
    else:
        try:
            print(f"🔊 Tạo file âm thanh CSL cho {display_name} tại {audio_file}")
            text_to_speak = f"{display_name} đã cân sản lượng thành công. Xin cảm ơn!"
            tts = gTTS(text=text_to_speak, lang='vi')
            tts.save(audio_file)
            logging.info(f"Đã tạo file âm thanh CSL: {audio_file}")
            print(f"✅ Đã tạo file âm thanh CSL: {audio_file}")
            play_audio(audio_file)
        except Exception as e:
            print(f"❌ Lỗi tạo file âm thanh CSL bằng gTTS: {e}")
            logging.error(f"Lỗi tạo file âm thanh CSL bằng gTTS: {e}")

def generate_and_play_audio(id_name, display_name, audio_dir, mode):
    """Tạo và phát âm thanh dựa trên chế độ"""
    if mode == "Chấm công":
        generate_and_play_audio_chamcong(id_name, display_name, audio_dir)
    elif mode == "Cân sản lượng":
        generate_and_play_audio_ksl(id_name, display_name, audio_dir)
    else:
        print(f"⚠️ Chế độ không xác định: {mode}")
        logging.warning(f"Chế độ không xác định: {mode}")

def play_startup_greeting():
    """Phát lời chào khi khởi động hệ thống"""
    try:
        print("🔊 Tạo lời chào khởi động...")
        text_to_speak = "Ứng dụng Chấm công đã được kích hoạt"
        
        # Tạo file âm thanh tạm thời cho lời chào
        temp_audio_file = "startup_greeting.mp3"
        
        # Tạo file âm thanh bằng gTTS
        tts = gTTS(text=text_to_speak, lang='vi')
        tts.save(temp_audio_file)
        
        # Phát âm thanh
        play_audio(temp_audio_file)
        
        # Xóa file tạm thời sau khi phát xong
        import threading
        def cleanup_temp_file():
            time.sleep(3)  # Đợi 3 giây để âm thanh phát xong
            try:
                if os.path.exists(temp_audio_file):
                    os.remove(temp_audio_file)
                    print(f"🗑️ Đã xóa file âm thanh tạm thời: {temp_audio_file}")
            except Exception as e:
                print(f"⚠️ Không thể xóa file tạm thời: {e}")
        
        # Chạy cleanup trong thread riêng
        cleanup_thread = threading.Thread(target=cleanup_temp_file)
        cleanup_thread.daemon = True
        cleanup_thread.start()
        
        logging.info("Đã phát lời chào khởi động")
        print("✅ Đã phát lời chào khởi động")
        
    except Exception as e:
        print(f"❌ Lỗi phát lời chào khởi động: {e}")
        logging.error(f"Lỗi phát lời chào khởi động: {e}")

def quit_audio():
    """Thoát pygame.mixer"""
    pygame.mixer.quit() 