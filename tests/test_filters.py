"""
Tests for the post filter module.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.linkedin.filters import PostFilter


@pytest.fixture
def post_filter():
    """Create a PostFilter with default config."""
    return PostFilter(
        c2c_keywords=["c2c", "corp to corp", "corp-to-corp"],
        exclude_keywords=[
            "bench", "hotlist", "available consultant",
            "bench sales", "profiles available", "consultants available",
        ],
        usa_keywords=[
            "usa", "remote", "texas", "california", "new york",
            "dallas", "houston", "us", "onsite",
        ],
    )


class TestPostFilter:
    """Tests for PostFilter class."""

    def test_valid_c2c_post(self, post_filter):
        """A valid C2C job post should pass all filters."""
        post = {
            "text_content": (
                "Hiring Java Developer for our client in Dallas, Texas. "
                "C2C only. 5+ years experience required with Spring Boot. "
                "Send resume to apply. This is a contract role."
            ),
            "posted_time": "2h ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is True
        assert reason == "Valid"

    def test_non_c2c_post(self, post_filter):
        """A post without C2C keywords should be filtered."""
        post = {
            "text_content": (
                "Hiring Java Developer for our client in Dallas, Texas. "
                "Full-time position. 5+ years experience required. "
                "Send resume to apply. This is a permanent role."
            ),
            "posted_time": "1h ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is False
        assert "C2C" in reason

    def test_bench_marketing_post(self, post_filter):
        """Bench marketing posts should be filtered."""
        post = {
            "text_content": (
                "We have multiple consultants available on bench. "
                "Hotlist: Java Developer 10 years, Python 8 years. "
                "C2C available. Contact for profiles available."
            ),
            "posted_time": "1h ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is False
        assert "bench" in reason.lower() or "hotlist" in reason.lower()

    def test_non_usa_post(self, post_filter):
        """Non-USA jobs should be filtered."""
        post = {
            "text_content": (
                "Hiring Java Developer in Bangalore, India. "
                "C2C contract role. 5+ years experience with Java and Spring. "
                "Send resume to apply immediately."
            ),
            "posted_time": "3h ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is False
        assert "USA" in reason

    def test_old_post(self, post_filter):
        """Posts older than 24 hours should be filtered."""
        post = {
            "text_content": (
                "Hiring Java Developer in Dallas, Texas. C2C only. "
                "5+ years experience required. Apply now."
            ),
            "posted_time": "3w ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is False
        assert "24 hours" in reason

    def test_post_with_no_time(self, post_filter):
        """Posts without time info should be allowed (LinkedIn filter handles it)."""
        post = {
            "text_content": (
                "Hiring Java Developer in Houston, Texas. C2C role. "
                "5+ years of Java experience needed. Contact us to apply."
            ),
            "posted_time": "",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is True

    def test_short_post_filtered(self, post_filter):
        """Very short posts should be filtered."""
        post = {
            "text_content": "Hiring C2C USA",
            "posted_time": "1h ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is False

    def test_corp_to_corp_keyword(self, post_filter):
        """'Corp to Corp' should be recognized as C2C."""
        post = {
            "text_content": (
                "Hiring Data Analyst in California, USA. Corp to Corp basis. "
                "Must have 3+ years experience with SQL and Tableau. "
                "Send resume and apply for this exciting opportunity."
            ),
            "posted_time": "5h ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is True

    def test_1d_post_allowed(self, post_filter):
        """Posts marked '1d' should be allowed (within 24h)."""
        post = {
            "text_content": (
                "Hiring Project Manager in US. C2C. "
                "10 years experience with Agile and Scrum methodology required. "
                "Send resume to recruiter@email.com."
            ),
            "posted_time": "1d",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is True

    def test_2d_post_filtered(self, post_filter):
        """Posts marked '2d' should be filtered (>24h)."""
        post = {
            "text_content": (
                "Hiring Business Analyst in Dallas, USA. C2C available. "
                "Looking for 5+ years of requirements gathering experience. "
                "Apply immediately for this role."
            ),
            "posted_time": "2d",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is False

    def test_remote_counts_as_usa(self, post_filter):
        """'Remote' should be considered USA-accessible."""
        post = {
            "text_content": (
                "Remote Java Developer needed. C2C contract. "
                "Must have experience with Java, Spring Boot, and microservices. "
                "Apply with resume and availability."
            ),
            "posted_time": "3h ago",
        }
        is_valid, reason = post_filter.filter_post(post)
        assert is_valid is True
