import sqlite3
from config import DB_PATH

class DatabaseManager:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.create_table()

    def create_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS processed_articles (
                    link TEXT PRIMARY KEY,
                    title TEXT,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def is_processed(self, link: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("SELECT 1 FROM processed_articles WHERE link = ?", (link,))
        return cursor.fetchone() is not None

    def mark_as_processed(self, link: str, title: str):
        with self.conn:
            self.conn.execute(
                "INSERT OR IGNORE INTO processed_articles (link, title) VALUES (?, ?)",
                (link, title)
            )

    def close(self):
        self.conn.close()