"""SQLite dedup + daily-count helpers."""
import os
import sqlite3
from datetime import datetime, timezone
from contextlib import contextmanager

DB_PATH = os.getenv("DB_PATH", "db/bids.db")


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()
        
def init_db():
    with conn() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS processed_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id TEXT,
            platform TEXT,
            comment TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(post_id, platform)
        )
        """)

def already_processed(post_id: str, platform: str) -> bool:
    with conn() as c:
        row = c.execute(
            "SELECT 1 FROM processed_posts WHERE post_id=? AND platform=? LIMIT 1",
            (post_id, platform),
        ).fetchone()
        return row is not None


def mark_processed(post_id: str, platform: str, comment: str) -> None:
    with conn() as c:
        c.execute(
            "INSERT OR IGNORE INTO processed_posts (post_id, platform, comment) "
            "VALUES (?, ?, ?)",
            (post_id, platform, comment),
        )


def count_today(platform: str) -> int:
    today = datetime.now(timezone.utc).date().isoformat()
    with conn() as c:
        row = c.execute(
            "SELECT COUNT(*) AS n FROM processed_posts "
            "WHERE platform=? AND date(timestamp)=date(?)",
            (platform, today),
        ).fetchone()
        return row["n"] if row else 0
