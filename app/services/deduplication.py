"""
Deduplication service.
Prevents duplicate posts and duplicate outreach.
"""

import hashlib
import logging
from typing import Optional

from app.database import Database

logger = logging.getLogger(__name__)


class DeduplicationService:
    """Handles deduplication of job posts and outreach emails."""

    def __init__(self, db: Database):
        self.db = db

    def is_duplicate_post(self, post_url: str) -> bool:
        """Check if a post URL already exists in the database."""
        if not post_url:
            return False
        return self.db.post_url_exists(post_url)

    def is_duplicate_outreach(self, job_post_id: int) -> bool:
        """Check if outreach was already sent for this post."""
        return self.db.has_outreach_for_post(job_post_id)

    def is_duplicate_email_for_role(self, email: str, role: str) -> bool:
        """Check if we already sent to this email for this role."""
        if not email or not role:
            return False
        return self.db.has_outreach_for_email(email, role)

    def get_content_hash(self, text: str) -> str:
        """Generate a content hash for fuzzy dedup."""
        # Normalize text
        normalized = text.lower().strip()
        normalized = " ".join(normalized.split())
        return hashlib.md5(normalized.encode()).hexdigest()

    def filter_new_posts(self, posts: list[dict]) -> list[dict]:
        """Filter out posts that are already in the database."""
        new_posts = []
        seen_urls = set()

        for post in posts:
            url = post.get("post_url", "")

            # Skip empty URLs
            if not url:
                logger.debug("Skipping post with no URL")
                continue

            # Skip if we've seen this URL in current batch
            if url in seen_urls:
                logger.debug("Skipping duplicate in batch: %s", url)
                continue

            # Skip if in database
            if self.is_duplicate_post(url):
                logger.debug("Skipping existing post: %s", url)
                continue

            seen_urls.add(url)
            new_posts.append(post)

        skipped = len(posts) - len(new_posts)
        if skipped > 0:
            logger.info("Filtered out %d duplicate posts", skipped)

        return new_posts
