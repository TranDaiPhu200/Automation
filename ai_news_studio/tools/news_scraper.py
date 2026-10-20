import feedparser
from bs4 import BeautifulSoup
from typing import List, Dict
from config import RSS_FEEDS
from database.db_manager import DatabaseManager

def clean_html(raw_html: str) -> str:
    soup = BeautifulSoup(raw_html, "html.parser")
    return soup.get_text(separator=" ", strip=True)

def fetch_unprocessed_news(limit_per_feed: int = 10) -> List[Dict]:
    db = DatabaseManager()
    articles = []

    for feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:limit_per_feed]:
                link = entry.get("link", "")
                title = entry.get("title", "")
                summary = clean_html(entry.get("summary", entry.get("description", "")))

                if link and not db.is_processed(link):
                    articles.append({
                        "title": title,
                        "link": link,
                        "summary": summary
                    })
        except Exception as e:
            print(f"[Scraper Warning] Lỗi khi đọc RSS {feed_url}: {e}")

    db.close()
    return articles