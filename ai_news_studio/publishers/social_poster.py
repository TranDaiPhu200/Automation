import os
from pathlib import Path
import requests
from config import (
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    FB_PAGE_ID,
    FB_PAGE_ACCESS_TOKEN,
    TIKTOK_COOKIES_FILE,
    TIKTOK_HEADLESS,
    TIKTOK_ACCESS_TOKEN,
    logger
)

class SocialPublisher:
    @staticmethod
    def publish_to_tiktok(caption: str, video_path: Path):
        """
        Tự động đăng Video lên TikTok:
        - Ưu tiên 1: Nếu có file tiktok_cookies.txt -> Tự động upload trực tiếp lên TikTok Studio.
        - Ưu tiên 2: Nếu có TIKTOK_ACCESS_TOKEN -> Gọi TikTok Content Posting API v2 chính thức.
        """
        # Làm gọn caption phù hợp chuẩn TikTok (tối đa 2200 ký tự, gộp xuống dòng thành khoảng trắng)
        clean_description = " ".join(caption.splitlines()).strip()[:2000]

        # --- PHƯƠNG ÁN 1: Upload bằng Cookies trình duyệt (tiktok-uploader) ---
        if TIKTOK_COOKIES_FILE.exists():
            logger.info(f"[Publisher] Đang tự động đăng Video lên TikTok qua Cookies ({TIKTOK_COOKIES_FILE.name})...")
            try:
                from tiktok_uploader.upload import upload_video
                upload_video(
                    filename=str(video_path),
                    description=clean_description,
                    cookies=str(TIKTOK_COOKIES_FILE),
                    headless=TIKTOK_HEADLESS,
                    browser="chromium"
                )
                logger.info("[Publisher] 🎉 Đã đăng Video lên TikTok thành công!")
                return
            except Exception as e:
                logger.error(f"[Publisher Error] Lỗi khi đăng TikTok qua Cookies: {e}")

        # --- PHƯƠNG ÁN 2: Upload bằng TikTok Official Content Posting API v2 ---
        if TIKTOK_ACCESS_TOKEN:
            logger.info("[Publisher] Đang đăng Video lên TikTok qua Official Content Posting API...")
            try:
                video_size = video_path.stat().st_size
                init_url = "https://open.tiktokapis.com/v2/post/publish/video/init/"
                headers = {
                    "Authorization": f"Bearer {TIKTOK_ACCESS_TOKEN}",
                    "Content-Type": "application/json; charset=UTF-8"
                }
                payload = {
                    "post_info": {
                        "title": clean_description,
                        "privacy_level": "SELF_ONLY",  # Đổi thành PUBLIC_TO_EVERYONE nếu App đã qua Audit
                        "disable_duet": False,
                        "disable_comment": False,
                        "disable_stitch": False
                    },
                    "source_info": {
                        "source": "FILE_UPLOAD",
                        "video_size": video_size,
                        "chunk_size": video_size,
                        "total_chunk_count": 1
                    }
                }
                init_resp = requests.post(init_url, headers=headers, json=payload, timeout=60)
                init_data = init_resp.json()

                if init_resp.status_code != 200 or init_data.get("error", {}).get("code") != "ok":
                    logger.error(f"[Publisher Error] Khởi tạo TikTok API thất bại: {init_data}")
                    return

                upload_url = init_data["data"]["upload_url"]
                with open(video_path, "rb") as f:
                    video_bytes = f.read()

                put_headers = {
                    "Content-Range": f"bytes 0-{video_size - 1}/{video_size}",
                    "Content-Length": str(video_size),
                    "Content-Type": "video/mp4"
                }
                put_resp = requests.put(upload_url, headers=put_headers, data=video_bytes, timeout=300)
                if put_resp.status_code in (200, 201):
                    logger.info("[Publisher] 🎉 Đã tải Video lên TikTok API thành công!")
                else:
                    logger.error(f"[Publisher Error] Lỗi truyền file TikTok API: {put_resp.text}")
                return
            except Exception as e:
                logger.error(f"[Publisher Error] Ngoại lệ TikTok API: {e}")

        logger.warning(
            "[Publisher] Chưa tìm thấy file 'tiktok_cookies.txt' hoặc 'TIKTOK_ACCESS_TOKEN'. "
            "Bỏ qua bước đăng TikTok."
        )

    @staticmethod
    def publish_to_telegram(caption: str, podcast_path: Path, video_path: Path):
        if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID or "123456789" in TELEGRAM_BOT_TOKEN:
            logger.info("[Publisher] Chưa cấu hình Telegram thực tế. Bỏ qua bước đăng Telegram.")
            return

        logger.info("[Publisher] Đang đăng Podcast và Video lên Telegram...")
        base_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

        with open(podcast_path, "rb") as audio_file:
            requests.post(
                f"{base_url}/sendAudio",
                data={"chat_id": TELEGRAM_CHAT_ID, "caption": "🎧 Bản tin Podcast hôm nay"},
                files={"audio": audio_file},
                timeout=120
            )

        with open(video_path, "rb") as video_file:
            resp = requests.post(
                f"{base_url}/sendVideo",
                data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption[:1024]},
                files={"video": video_file},
                timeout=180
            )
            if resp.status_code == 200:
                logger.info("[Publisher] Đăng lên Telegram thành công!")
            else:
                logger.error(f"[Publisher Error] Lỗi Telegram: {resp.text}")

    @staticmethod
    def publish_to_facebook_page(caption: str, video_path: Path):
        if not FB_PAGE_ID or not FB_PAGE_ACCESS_TOKEN:
            return

        logger.info("[Publisher] Đang tải Video lên Facebook Fanpage...")
        url = f"https://graph-video.facebook.com/v20.0/{FB_PAGE_ID}/videos"
        with open(video_path, "rb") as video_file:
            resp = requests.post(
                url,
                data={"description": caption, "access_token": FB_PAGE_ACCESS_TOKEN},
                files={"source": video_file},
                timeout=300
            )
            if resp.status_code == 200:
                logger.info("[Publisher] Đăng Video lên Facebook Fanpage thành công!")
            else:
                logger.error(f"[Publisher Error] Lỗi Facebook: {resp.text}")