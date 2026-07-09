"""
Post parser module.
Extracts structured data from raw post text: recruiter info, email, role, JD.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# Comprehensive email regex
EMAIL_REGEX = re.compile(
    r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
)

# Common role patterns
ROLE_PATTERNS = [
    r"(?:role|position|title|job\s*title)\s*[:\-–]\s*(.+?)(?:\n|$)",
    r"(?:hiring|looking\s+for)\s+(?:a\s+)?(.+?)(?:\n|$|for)",
    r"^(.+?(?:developer|engineer|analyst|manager|architect|consultant|lead|specialist|admin|coordinator))\s*(?:\n|$|-|–|\|)",
]


class PostParser:
    """Parses raw LinkedIn post text into structured job posting data."""

    def parse(self, post: dict) -> dict:
        """
        Parse a raw post dict into structured data.
        Returns dict with recruiter_name, recruiter_email, role, job_description, etc.
        """
        text = post.get("text_content", "")
        author = post.get("author_name", "")

        parsed = {
            "recruiter_name": self._extract_recruiter_name(text, author),
            "recruiter_email": self._extract_email(text),
            "role": self._extract_role(text),
            "job_description": self._clean_job_description(text),
            "post_url": post.get("post_url", ""),
            "posted_time": post.get("posted_time", ""),
        }

        return parsed

    def _extract_email(self, text: str) -> str:
        """Extract the first email address explicitly written in the post."""
        emails = EMAIL_REGEX.findall(text)
        if not emails:
            return ""

        # Filter out common non-recruiter emails
        filtered = [
            email for email in emails
            if not any(skip in email.lower() for skip in [
                "noreply", "no-reply", "support@", "info@",
                "admin@", "unsubscribe", "example.com",
            ])
        ]

        return filtered[0] if filtered else (emails[0] if emails else "")

    def _extract_recruiter_name(self, text: str, author_name: str) -> str:
        """Extract recruiter name. Prefer the post author, fallback to text parsing."""
        if author_name:
            return author_name.strip()

        # Try to find name patterns in text
        name_patterns = [
            r"(?:contact|reach\s+out\s+to|email|send.*to)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            r"(?:regards|thanks|thank\s+you)\s*,?\s*\n?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        ]

        for pattern in name_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()

        return "Unknown"

    def _extract_role(self, text: str) -> str:
        """Extract the job role/title from the post text."""
        text_lower = text.lower()

        # Try structured patterns first
        for pattern in ROLE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                role = match.group(1).strip()
                # Clean up
                role = re.sub(r"[#*\-–|]", "", role).strip()
                if 5 < len(role) < 100:
                    return role

        # Fallback: look for known role keywords
        role_keywords = {
            "java developer": "Java Developer",
            "java engineer": "Java Engineer",
            "senior java": "Senior Java Developer",
            "business analyst": "Business Analyst",
            "project manager": "Project Manager",
            "data analyst": "Data Analyst",
            "data engineer": "Data Engineer",
            "python developer": "Python Developer",
            "full stack": "Full Stack Developer",
            "frontend": "Frontend Developer",
            "backend": "Backend Developer",
            ".net developer": ".NET Developer",
            "devops": "DevOps Engineer",
            "qa": "QA Engineer",
            "scrum master": "Scrum Master",
        }

        for keyword, role_name in role_keywords.items():
            if keyword in text_lower:
                return role_name

        return "Unknown Role"

    def _clean_job_description(self, text: str) -> str:
        """Clean up the raw post text to create a readable JD."""
        # Remove excessive whitespace
        cleaned = re.sub(r"\n{3,}", "\n\n", text)
        # Remove hashtags
        cleaned = re.sub(r"#\w+", "", cleaned)
        # Trim
        cleaned = cleaned.strip()

        # Limit length
        if len(cleaned) > 3000:
            cleaned = cleaned[:3000] + "..."

        return cleaned
