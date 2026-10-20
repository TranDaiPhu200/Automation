import os
import sys
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)
DB_PATH = BASE_DIR / "database" / "news_history.db"
DB_PATH.parent.mkdir(exist_ok=True)

# 1. Đồng bộ 100% biến môi trường từ file env.js của bạn
AI_API_KEY = os.getenv("AI_API_KEY") or os.getenv("GEMINI_API_KEY")
AI_MODEL_NAME = os.getenv("AI_MODEL_NAME", "gemini-2.5-flash")
FALLBACK_MODEL_NAME = "gemini-2.5-flash"

try:
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
except ValueError:
    MAX_RETRIES = 3

LOG_LEVEL_STR = os.getenv("LOG_LEVEL", "info").upper()
LOG_LEVEL = getattr(logging, LOG_LEVEL_STR, logging.INFO)

# Thiết lập Logger chuẩn cho toàn dự án
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(BASE_DIR / "automation.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("AINewsStudio")

# 2. Cấu hình Mạng xã hội
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_PAGE_ACCESS_TOKEN = os.getenv("FB_PAGE_ACCESS_TOKEN")

# Bổ sung vào config.py
TIKTOK_COOKIES_FILE = BASE_DIR / os.getenv("TIKTOK_COOKIES_FILE", "tiktok_cookies.txt")
TIKTOK_HEADLESS = os.getenv("TIKTOK_HEADLESS", "true").lower() == "true"
TIKTOK_ACCESS_TOKEN = os.getenv("TIKTOK_ACCESS_TOKEN", "").strip()

# 3. Nguồn tin RSS (Phương án A - Nhanh, miễn phí, không bị chặn)
RSS_FEEDS = [
    "https://vnexpress.net/rss/so-hoa.rss",
    "https://vnexpress.net/rss/kinh-doanh.rss",
    "https://tuoitre.vn/rss/cong-nghe.rss",
    "https://cafef.vn/tai-chinh-quoc-te.rss"
]

# 4. Tiêu chí lọc 5 tin tức yêu thích
USER_PREFERENCES = """
Ưu tiên các tin tức về: Trí tuệ nhân tạo (AI), Công nghệ mới, Tự động hóa, 
Khởi nghiệp, và các biến động lớn về kinh tế/tài chính số.
Loại bỏ các bài viết mang tính quảng cáo, khuyến mãi nhỏ lẻ.
"""

# 5. Giọng đọc Podcast (Edge-TTS miễn phí) & Giờ chạy hàng ngày
VOICE_HOST_1 = "vi-VN-HoaiMyNeural"   # Nữ miền Nam
VOICE_HOST_2 = "vi-VN-NamMinhNeural"  # Nam miền Bắc
RUN_TIME = "07:30"

# Ép chuẩn UTF-8 cho toàn bộ môi trường Windows
os.environ["PYTHONIOENCODING"] = "utf-8"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)
DB_PATH = BASE_DIR / "database" / "news_history.db"
DB_PATH.parent.mkdir(exist_ok=True)

# Đọc và làm sạch khoảng trắng của API Key
AI_API_KEY = (os.getenv("AI_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()

if not AI_API_KEY or not AI_API_KEY.isascii() or "Dán_API_Key" in AI_API_KEY:
    raise ValueError(
        f"AI_API_KEY trong file .env không hợp lệ (đang nhận: '{AI_API_KEY[:15]}...'). "
        "Vui lòng mở file .env, dán API Key thật của Google (không chứa tiếng Việt có dấu) và bấm Ctrl+S!"
    )