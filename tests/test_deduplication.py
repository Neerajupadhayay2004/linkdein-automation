"""
Tests for the deduplication service.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.database import Database
from app.services.deduplication import DeduplicationService


@pytest.fixture
def dedup_service(tmp_path):
    """Create a deduplication service with temp database."""
    db = Database(tmp_path / "test_dedup.db")
    service = DeduplicationService(db)
    yield service
    db.close()


class TestDeduplicationService:
    """Tests for DeduplicationService class."""

    def test_new_post_not_duplicate(self, dedup_service):
        """New URL should not be detected as duplicate."""
        assert dedup_service.is_duplicate_post("https://example.com/new") is False

    def test_existing_post_is_duplicate(self, dedup_service):
        """Existing URL should be detected as duplicate."""
        dedup_service.db.insert_job_post(
            "https://example.com/existing",
            "A", "a@a.com", "R", "D", "1h", "q",
        )
        assert dedup_service.is_duplicate_post("https://example.com/existing") is True

    def test_filter_new_posts(self, dedup_service):
        """Should filter out existing posts from a batch."""
        # Insert one existing post
        dedup_service.db.insert_job_post(
            "url1", "A", "a@a.com", "R", "D", "1h", "q",
        )
        posts = [
            {"post_url": "url1", "text": "existing"},
            {"post_url": "url2", "text": "new1"},
            {"post_url": "url3", "text": "new2"},
        ]
        new_posts = dedup_service.filter_new_posts(posts)
        assert len(new_posts) == 2

    def test_filter_duplicates_in_batch(self, dedup_service):
        """Should filter duplicates within the same batch."""
        posts = [
            {"post_url": "url1", "text": "first"},
            {"post_url": "url1", "text": "duplicate"},
            {"post_url": "url2", "text": "different"},
        ]
        new_posts = dedup_service.filter_new_posts(posts)
        assert len(new_posts) == 2

    def test_filter_empty_urls(self, dedup_service):
        """Should skip posts with empty URLs."""
        posts = [
            {"post_url": "", "text": "no url"},
            {"post_url": "url1", "text": "has url"},
        ]
        new_posts = dedup_service.filter_new_posts(posts)
        assert len(new_posts) == 1

    def test_content_hash(self, dedup_service):
        """Content hashes should be consistent and case-insensitive."""
        hash1 = dedup_service.get_content_hash("Hello World")
        hash2 = dedup_service.get_content_hash("hello world")
        hash3 = dedup_service.get_content_hash("Hello  World")  # extra space
        assert hash1 == hash2
        assert hash1 == hash3

    def test_duplicate_outreach_detection(self, dedup_service):
        """Should detect duplicate outreach."""
        post_id = dedup_service.db.insert_job_post(
            "url1", "A", "a@a.com", "Java Dev", "D", "1h", "q",
        )
        assert dedup_service.is_duplicate_outreach(post_id) is False

        outreach_id = dedup_service.db.insert_outreach(
            post_id, "a@a.com", "S", "B", "/path",
        )
        dedup_service.db.mark_outreach_sent(outreach_id)
        assert dedup_service.is_duplicate_outreach(post_id) is True
