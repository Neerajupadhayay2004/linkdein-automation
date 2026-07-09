"""
Tests for the database module.
"""

import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.database import Database


@pytest.fixture
def db(tmp_path):
    """Create a temporary database for testing."""
    db_path = tmp_path / "test.db"
    database = Database(db_path)
    yield database
    database.close()


class TestDatabase:
    """Tests for Database class."""

    def test_create_database(self, db):
        """Database should initialize without errors."""
        assert db.conn is not None

    def test_insert_job_post(self, db):
        """Should insert a job post and return an ID."""
        post_id = db.insert_job_post(
            post_url="https://linkedin.com/feed/update/123",
            recruiter_name="Jane Doe",
            recruiter_email="jane@example.com",
            role="Java Developer",
            job_description="Looking for Java dev with 5 years experience",
            posted_time="2h ago",
            search_query="java_developer",
        )
        assert post_id is not None
        assert post_id > 0

    def test_duplicate_post_url_returns_none(self, db):
        """Inserting a duplicate post URL should return None."""
        url = "https://linkedin.com/feed/update/456"
        first = db.insert_job_post(url, "A", "a@a.com", "Role", "Desc", "1h", "q")
        second = db.insert_job_post(url, "B", "b@b.com", "Role2", "Desc2", "2h", "q2")
        assert first is not None
        assert second is None

    def test_get_all_valid_posts(self, db):
        """Should return all valid posts."""
        db.insert_job_post("url1", "A", "a@a.com", "Role1", "Desc1", "1h", "q1")
        db.insert_job_post("url2", "B", "b@b.com", "Role2", "Desc2", "2h", "q2")
        posts = db.get_all_valid_posts()
        assert len(posts) == 2

    def test_get_posts_by_query(self, db):
        """Should filter posts by search query."""
        db.insert_job_post("url1", "A", "a@a.com", "Java Dev", "D", "1h", "java_developer")
        db.insert_job_post("url2", "B", "b@b.com", "BA", "D", "2h", "business_analyst")
        java_posts = db.get_posts_by_query("java_developer")
        assert len(java_posts) == 1
        assert java_posts[0]["role"] == "Java Dev"

    def test_post_url_exists(self, db):
        """Should detect existing post URLs."""
        db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        assert db.post_url_exists("url1") is True
        assert db.post_url_exists("url2") is False

    def test_mark_post_invalid(self, db):
        """Should mark a post as invalid."""
        post_id = db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        db.mark_post_invalid(post_id, "Not C2C")
        posts = db.get_all_valid_posts()
        assert len(posts) == 0

    def test_insert_outreach(self, db):
        """Should insert an outreach record."""
        post_id = db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        outreach_id = db.insert_outreach(
            job_post_id=post_id,
            recipient_email="a@a.com",
            email_subject="App for R",
            email_body="Dear A...",
            customized_resume_path="/path/to/resume.docx",
        )
        assert outreach_id > 0

    def test_mark_outreach_sent(self, db):
        """Should mark outreach as sent."""
        post_id = db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        outreach_id = db.insert_outreach(post_id, "a@a.com", "S", "B", "/path")
        db.mark_outreach_sent(outreach_id)
        assert db.has_outreach_for_post(post_id) is True

    def test_has_outreach_for_email(self, db):
        """Should detect duplicate outreach by email+role."""
        post_id = db.insert_job_post("url1", "A", "a@a.com", "Java Dev", "D", "1h", "q")
        outreach_id = db.insert_outreach(post_id, "a@a.com", "S", "B", "/path")
        db.mark_outreach_sent(outreach_id)
        assert db.has_outreach_for_email("a@a.com", "Java Dev") is True
        assert db.has_outreach_for_email("b@b.com", "Java Dev") is False

    def test_daily_send_count(self, db):
        """Should track daily send count."""
        assert db.get_today_send_count() == 0
        db.increment_send_count()
        assert db.get_today_send_count() == 1
        db.increment_send_count()
        assert db.get_today_send_count() == 2

    def test_can_send_today(self, db):
        """Should enforce daily send limit."""
        assert db.can_send_today(2) is True
        db.increment_send_count()
        db.increment_send_count()
        assert db.can_send_today(2) is False

    def test_get_stats(self, db):
        """Should return valid statistics."""
        db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        stats = db.get_stats()
        assert stats["total_posts"] == 1
        assert stats["valid_posts"] == 1
        assert stats["emails_sent"] == 0

    def test_export_to_csv(self, db, tmp_path):
        """Should export posts to CSV file."""
        db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        csv_path = tmp_path / "export.csv"
        count = db.export_to_csv(csv_path)
        assert count == 1
        assert csv_path.exists()

    def test_export_empty_csv(self, db, tmp_path):
        """Should handle empty database gracefully."""
        csv_path = tmp_path / "empty.csv"
        count = db.export_to_csv(csv_path)
        assert count == 0

    def test_get_posts_without_outreach(self, db):
        """Should return posts that haven't been contacted."""
        post_id1 = db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        post_id2 = db.insert_job_post("url2", "B", "b@b.com", "R", "D", "1h", "q")
        # Mark one as outreached
        outreach_id = db.insert_outreach(post_id1, "a@a.com", "S", "B", "/path")
        pending = db.get_posts_without_outreach()
        assert len(pending) == 1
        assert pending[0]["id"] == post_id2

    def test_context_manager(self, tmp_path):
        """Should work as a context manager."""
        db_path = tmp_path / "ctx_test.db"
        with Database(db_path) as db:
            db.insert_job_post("url1", "A", "a@a.com", "R", "D", "1h", "q")
        # Connection should be closed after context
