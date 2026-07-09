"""
Tests for the post parser module.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.linkedin.parser import PostParser


@pytest.fixture
def parser():
    return PostParser()


class TestPostParser:
    """Tests for PostParser class."""

    def test_extract_email(self, parser):
        """Should extract email from post text."""
        post = {
            "text_content": "Send resume to recruiter@company.com for this role.",
            "author_name": "Test User",
            "post_url": "https://linkedin.com/feed/update/123",
            "posted_time": "2h ago",
        }
        result = parser.parse(post)
        assert result["recruiter_email"] == "recruiter@company.com"

    def test_extract_multiple_emails_first_valid(self, parser):
        """Should extract the first valid email."""
        post = {
            "text_content": "Contact info@company.com or john@recruitment.com",
            "author_name": "",
            "post_url": "",
            "posted_time": "",
        }
        result = parser.parse(post)
        # Should skip info@ and return the second one
        assert result["recruiter_email"] == "john@recruitment.com"

    def test_no_email(self, parser):
        """Should handle posts without email gracefully."""
        post = {
            "text_content": "Hiring Java Developer. DM for details.",
            "author_name": "Recruiter",
            "post_url": "",
            "posted_time": "",
        }
        result = parser.parse(post)
        assert result["recruiter_email"] == ""

    def test_extract_author_name(self, parser):
        """Should use author name as recruiter name."""
        post = {
            "text_content": "Hiring now...",
            "author_name": "Sarah Johnson",
            "post_url": "",
            "posted_time": "",
        }
        result = parser.parse(post)
        assert result["recruiter_name"] == "Sarah Johnson"

    def test_extract_role_from_title_pattern(self, parser):
        """Should extract role from 'Role: ...' pattern."""
        post = {
            "text_content": "Role: Senior Java Developer\nLocation: Dallas, TX\nC2C",
            "author_name": "",
            "post_url": "",
            "posted_time": "",
        }
        result = parser.parse(post)
        assert "java" in result["role"].lower() or "developer" in result["role"].lower()

    def test_extract_role_keyword_fallback(self, parser):
        """Should detect role from known keywords."""
        post = {
            "text_content": "We need a business analyst with SQL experience. C2C Dallas.",
            "author_name": "",
            "post_url": "",
            "posted_time": "",
        }
        result = parser.parse(post)
        assert "business analyst" in result["role"].lower()

    def test_clean_job_description(self, parser):
        """Should clean up post text for JD."""
        post = {
            "text_content": "Hiring!\n\n\n\nJava Dev needed.\n\n\n\n#hiring #java #c2c",
            "author_name": "",
            "post_url": "",
            "posted_time": "",
        }
        result = parser.parse(post)
        assert "###" not in result["job_description"]
        assert result["job_description"].count("\n\n\n") == 0

    def test_preserves_post_url(self, parser):
        """Should preserve the post URL."""
        url = "https://linkedin.com/feed/update/urn:li:activity:123456"
        post = {
            "text_content": "Some content here",
            "author_name": "",
            "post_url": url,
            "posted_time": "",
        }
        result = parser.parse(post)
        assert result["post_url"] == url

    def test_preserves_posted_time(self, parser):
        """Should preserve the posted time."""
        post = {
            "text_content": "Content",
            "author_name": "",
            "post_url": "",
            "posted_time": "3h ago",
        }
        result = parser.parse(post)
        assert result["posted_time"] == "3h ago"

    def test_filter_noreply_email(self, parser):
        """Should filter out noreply emails."""
        post = {
            "text_content": "Contact noreply@company.com or real@recruiter.com",
            "author_name": "",
            "post_url": "",
            "posted_time": "",
        }
        result = parser.parse(post)
        assert result["recruiter_email"] == "real@recruiter.com"
