"""
SQLite database module for storing job posts, outreach tracking, and deduplication.
"""

import sqlite3
import logging
from datetime import datetime, date
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class Database:
    """SQLite database for recruitment data persistence."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self):
        """Initialize database connection and create tables."""
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()
        logger.info("Database initialized at %s", self.db_path)

    def _create_tables(self):
        """Create all required tables if they don't exist."""
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS job_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_url TEXT UNIQUE NOT NULL,
                recruiter_name TEXT,
                recruiter_email TEXT,
                role TEXT NOT NULL,
                job_description TEXT,
                posted_time TEXT,
                search_query TEXT,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_valid INTEGER DEFAULT 1,
                filter_reason TEXT
            );

            CREATE TABLE IF NOT EXISTS outreach (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_post_id INTEGER NOT NULL,
                recipient_email TEXT NOT NULL,
                email_subject TEXT,
                email_body TEXT,
                customized_resume_path TEXT,
                status TEXT DEFAULT 'pending',
                sent_at TIMESTAMP,
                approved_by_user INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_post_id) REFERENCES job_posts(id)
            );

            CREATE TABLE IF NOT EXISTS daily_send_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                send_date DATE NOT NULL,
                send_count INTEGER DEFAULT 0,
                UNIQUE(send_date)
            );

            CREATE INDEX IF NOT EXISTS idx_post_url ON job_posts(post_url);
            CREATE INDEX IF NOT EXISTS idx_outreach_post ON outreach(job_post_id);
            CREATE INDEX IF NOT EXISTS idx_outreach_email ON outreach(recipient_email);
            CREATE INDEX IF NOT EXISTS idx_send_date ON daily_send_log(send_date);
        """)
        self.conn.commit()

    # === Job Posts ===

    def insert_job_post(
        self,
        post_url: str,
        recruiter_name: str,
        recruiter_email: str,
        role: str,
        job_description: str,
        posted_time: str,
        search_query: str,
    ) -> Optional[int]:
        """Insert a job post. Returns row id or None if duplicate."""
        try:
            cursor = self.conn.execute(
                """INSERT INTO job_posts
                   (post_url, recruiter_name, recruiter_email, role,
                    job_description, posted_time, search_query)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (post_url, recruiter_name, recruiter_email, role,
                 job_description, posted_time, search_query),
            )
            self.conn.commit()
            logger.info("Inserted job post: %s", post_url)
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            logger.debug("Duplicate post skipped: %s", post_url)
            return None

    def get_all_valid_posts(self) -> list[dict]:
        """Get all valid job posts."""
        cursor = self.conn.execute(
            "SELECT * FROM job_posts WHERE is_valid = 1 ORDER BY scraped_at DESC"
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_posts_by_query(self, search_query: str) -> list[dict]:
        """Get valid posts for a specific search query."""
        cursor = self.conn.execute(
            "SELECT * FROM job_posts WHERE search_query = ? AND is_valid = 1 ORDER BY scraped_at DESC",
            (search_query,),
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_post_by_id(self, post_id: int) -> Optional[dict]:
        """Get a single post by ID."""
        cursor = self.conn.execute(
            "SELECT * FROM job_posts WHERE id = ?", (post_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def post_url_exists(self, post_url: str) -> bool:
        """Check if a post URL already exists."""
        cursor = self.conn.execute(
            "SELECT 1 FROM job_posts WHERE post_url = ?", (post_url,)
        )
        return cursor.fetchone() is not None

    def mark_post_invalid(self, post_id: int, reason: str):
        """Mark a post as invalid with a reason."""
        self.conn.execute(
            "UPDATE job_posts SET is_valid = 0, filter_reason = ? WHERE id = ?",
            (reason, post_id),
        )
        self.conn.commit()

    def get_posts_without_outreach(self) -> list[dict]:
        """Get valid posts that haven't been outreached yet."""
        cursor = self.conn.execute(
            """SELECT jp.* FROM job_posts jp
               LEFT JOIN outreach o ON jp.id = o.job_post_id
               WHERE jp.is_valid = 1 AND jp.recruiter_email IS NOT NULL
               AND jp.recruiter_email != '' AND o.id IS NULL
               ORDER BY jp.scraped_at DESC"""
        )
        return [dict(row) for row in cursor.fetchall()]

    # === Outreach ===

    def insert_outreach(
        self,
        job_post_id: int,
        recipient_email: str,
        email_subject: str,
        email_body: str,
        customized_resume_path: str,
    ) -> int:
        """Record an outreach attempt."""
        cursor = self.conn.execute(
            """INSERT INTO outreach
               (job_post_id, recipient_email, email_subject, email_body,
                customized_resume_path)
               VALUES (?, ?, ?, ?, ?)""",
            (job_post_id, recipient_email, email_subject, email_body,
             customized_resume_path),
        )
        self.conn.commit()
        return cursor.lastrowid

    def mark_outreach_sent(self, outreach_id: int):
        """Mark an outreach as sent."""
        self.conn.execute(
            "UPDATE outreach SET status = 'sent', sent_at = ?, approved_by_user = 1 WHERE id = ?",
            (datetime.now().isoformat(), outreach_id),
        )
        self.conn.commit()

    def mark_outreach_approved(self, outreach_id: int):
        """Mark an outreach as approved by user."""
        self.conn.execute(
            "UPDATE outreach SET approved_by_user = 1 WHERE id = ?",
            (outreach_id,),
        )
        self.conn.commit()

    def mark_outreach_rejected(self, outreach_id: int):
        """Mark an outreach as rejected."""
        self.conn.execute(
            "UPDATE outreach SET status = 'rejected' WHERE id = ?",
            (outreach_id,),
        )
        self.conn.commit()

    def has_outreach_for_post(self, job_post_id: int) -> bool:
        """Check if outreach was already done for a post."""
        cursor = self.conn.execute(
            "SELECT 1 FROM outreach WHERE job_post_id = ? AND status = 'sent'",
            (job_post_id,),
        )
        return cursor.fetchone() is not None

    def has_outreach_for_email(self, recipient_email: str, role: str) -> bool:
        """Check if we already sent outreach to this email for this role."""
        cursor = self.conn.execute(
            """SELECT 1 FROM outreach o
               JOIN job_posts jp ON o.job_post_id = jp.id
               WHERE o.recipient_email = ? AND jp.role = ? AND o.status = 'sent'""",
            (recipient_email, role),
        )
        return cursor.fetchone() is not None

    # === Daily Send Tracking ===

    def get_today_send_count(self) -> int:
        """Get today's send count."""
        today = date.today().isoformat()
        cursor = self.conn.execute(
            "SELECT send_count FROM daily_send_log WHERE send_date = ?",
            (today,),
        )
        row = cursor.fetchone()
        return row["send_count"] if row else 0

    def increment_send_count(self):
        """Increment today's send count."""
        today = date.today().isoformat()
        self.conn.execute(
            """INSERT INTO daily_send_log (send_date, send_count)
               VALUES (?, 1)
               ON CONFLICT(send_date) DO UPDATE SET send_count = send_count + 1""",
            (today,),
        )
        self.conn.commit()

    def can_send_today(self, daily_limit: int) -> bool:
        """Check if we're under the daily send limit."""
        return self.get_today_send_count() < daily_limit

    # === Stats ===

    def get_stats(self) -> dict:
        """Get overall statistics."""
        stats = {}
        cursor = self.conn.execute("SELECT COUNT(*) as total FROM job_posts")
        stats["total_posts"] = cursor.fetchone()["total"]

        cursor = self.conn.execute(
            "SELECT COUNT(*) as valid FROM job_posts WHERE is_valid = 1"
        )
        stats["valid_posts"] = cursor.fetchone()["valid"]

        cursor = self.conn.execute(
            "SELECT COUNT(*) as sent FROM outreach WHERE status = 'sent'"
        )
        stats["emails_sent"] = cursor.fetchone()["sent"]

        stats["today_sent"] = self.get_today_send_count()

        cursor = self.conn.execute(
            """SELECT search_query, COUNT(*) as count FROM job_posts
               WHERE is_valid = 1 GROUP BY search_query"""
        )
        stats["by_query"] = {row["search_query"]: row["count"] for row in cursor.fetchall()}

        return stats

    # === Export ===

    def export_to_csv(self, filepath: str | Path) -> int:
        """Export valid job posts to CSV. Returns count of rows exported."""
        import csv

        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        posts = self.get_all_valid_posts()

        if not posts:
            logger.warning("No valid posts to export")
            return 0

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=posts[0].keys())
            writer.writeheader()
            writer.writerows(posts)

        logger.info("Exported %d posts to %s", len(posts), filepath)
        return len(posts)

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
