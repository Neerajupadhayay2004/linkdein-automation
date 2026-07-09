"""
Post filtering module.
Filters out invalid posts: non-C2C, non-USA, bench marketing, old posts, etc.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)


class PostFilter:
    """Filters LinkedIn posts based on configurable criteria."""

    def __init__(
        self,
        c2c_keywords: list[str],
        exclude_keywords: list[str],
        usa_keywords: list[str],
    ):
        self.c2c_keywords = [kw.lower() for kw in c2c_keywords]
        self.exclude_keywords = [kw.lower() for kw in exclude_keywords]
        self.usa_keywords = [kw.lower() for kw in usa_keywords]

    def filter_post(self, post: dict) -> tuple[bool, str]:
        """
        Apply all filters to a post.
        Returns (is_valid, reason) where reason explains rejection.
        """
        text = post.get("text_content", "").lower()

        if not text or len(text) < 50:
            return False, "Post text too short or empty"

        # Check if it's a C2C post
        if not self._is_c2c(text):
            return False, "Not a C2C job post"

        # Check for bench marketing / hotlist
        if self._is_bench_marketing(text):
            return False, "Bench marketing / hotlist post"

        # Check for USA location
        if not self._is_usa_job(text):
            return False, "Non-USA job location"

        # Check if post is too old (based on posted_time text)
        if not self._is_within_24h(post.get("posted_time", "")):
            return False, "Post older than 24 hours"

        # Check for relevance - must look like a job posting
        if not self._is_job_posting(text):
            return False, "Does not appear to be a job posting"

        return True, "Valid"

    def _is_c2c(self, text: str) -> bool:
        """Check if post mentions C2C employment type."""
        return any(kw in text for kw in self.c2c_keywords)

    def _is_bench_marketing(self, text: str) -> bool:
        """Check if post is bench marketing or hotlist spam."""
        bench_score = 0
        for kw in self.exclude_keywords:
            if kw in text:
                bench_score += 1

        # If 2+ bench keywords are found, it's likely bench marketing
        if bench_score >= 2:
            return True

        # Single strong indicators
        strong_indicators = ["hotlist", "bench sales", "profiles available", "consultants available"]
        return any(indicator in text for indicator in strong_indicators)

    def _is_usa_job(self, text: str) -> bool:
        """Check if the job is located in the USA."""
        return any(kw in text for kw in self.usa_keywords)

    def _is_within_24h(self, posted_time: str) -> bool:
        """Check if the post is within the last 24 hours based on time text."""
        if not posted_time:
            # If no time info, allow it (LinkedIn's date filter should handle this)
            return True

        time_lower = posted_time.lower().strip()

        # "Just now", "X minutes ago", "X hours ago" are all within 24h
        if any(t in time_lower for t in ["just now", "min", "hour", "hr", "now"]):
            return True

        # "1d" or "1 day" is borderline but acceptable
        day_match = re.search(r"(\d+)\s*d(?:ay)?", time_lower)
        if day_match:
            days = int(day_match.group(1))
            return days <= 1

        # "Xw" or "X weeks" etc. are too old
        if any(t in time_lower for t in ["week", "month", "year", "w ago", "mo ago"]):
            return False

        return True

    def _is_job_posting(self, text: str) -> bool:
        """Basic check if text looks like a job posting vs random content."""
        job_indicators = [
            "hiring", "job", "role", "position", "looking for",
            "requirement", "opening", "opportunity", "experience",
            "developer", "analyst", "manager", "engineer",
            "apply", "resume", "send", "contact", "email",
            "immediate", "urgent", "client",
        ]
        matches = sum(1 for kw in job_indicators if kw in text)
        return matches >= 3


def create_filter_from_config(config) -> PostFilter:
    """Factory function to create a PostFilter from Config."""
    return PostFilter(
        c2c_keywords=config.C2C_KEYWORDS,
        exclude_keywords=config.EXCLUDE_KEYWORDS,
        usa_keywords=config.USA_KEYWORDS,
    )
