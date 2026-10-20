import sys
import time
from datetime import datetime
import schedule
from config import RUN_TIME
from database.db_manager import DatabaseManager
from tools.news_scraper import fetch_unprocessed_news
from agents.editorial_agents import EditorialCrew
from generators.podcast_maker import generate_podcast_audio
from generators.video_maker import generate_news_video
from publishers.social_poster import SocialPublisher

def run_daily_pipeline():
    print("=" * 60)
    print(f"[Automation] Bắt đầu chu trình sản xuất bản tin lúc {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    try:
        # Bước 1: Thu thập tin tức mới chưa từng xử lý
        raw_articles = fetch_unprocessed_news(limit_per_feed=10)
        if len(raw_articles) < 5:
            print(f"[Automation] Hiện chỉ có {len(raw_articles)} tin mới (cần tối thiểu 5 tin). Tạm dừng chờ chu kỳ sau.")
            return

        # Bước 2: Chạy hệ thống Agentic AI để chọn 5 tin và biên tập kịch bản
        crew = EditorialCrew()
        top_5_articles, production_package = crew.run_agentic_workflow(raw_articles)

        # Bước 3: Sản xuất Audio Podcast (.mp3)
        podcast_path, segment_audios = generate_podcast_audio(production_package, run_id)

        # Bước 4: Sản xuất Video (.mp4)
        video_path = generate_news_video(production_package, segment_audios, run_id)

        # Bước 5: Đăng tải lên mạng xã hội (TikTok, Telegram, Facebook)
        SocialPublisher.publish_to_tiktok(
            caption=production_package.social_caption,
            video_path=video_path
        )
        SocialPublisher.publish_to_telegram(
            caption=production_package.social_caption,
            podcast_path=podcast_path,
            video_path=video_path
        )
        SocialPublisher.publish_to_facebook_page(
            caption=production_package.social_caption,
            video_path=video_path
        )

        # Bước 6: Đánh dấu 5 tin đã đăng vào SQLite để không bao giờ lặp lại
        db = DatabaseManager()
        for article in top_5_articles:
            db.mark_as_processed(article.link, article.title)
        db.close()

        print(f"[Automation] Hoàn tất xuất sắc chu trình! Sản phẩm lưu tại thư mục outputs/")

    except Exception as e:
        print(f"[Automation Error] Xảy ra lỗi trong quá trình chạy: {e}")

if __name__ == "__main__":
    # Hỗ trợ chạy thử nghiệm ngay lập tức bằng lệnh: python main.py --now
    if "--now" in sys.argv:
        run_daily_pipeline()
    else:
        print(f"[Scheduler] Hệ thống Automation đã kích hoạt. Sẽ tự động chạy hàng ngày vào lúc {RUN_TIME}...")
        schedule.every().day.at(RUN_TIME).do(run_daily_pipeline)
        while True:
            schedule.run_pending()
            time.sleep(30)