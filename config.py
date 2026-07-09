"""
Configuration module for AI Recruitment & Outreach Automation System.
Loads settings from .env file and provides typed access.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Project root
PROJECT_ROOT = Path(__file__).parent
load_dotenv(PROJECT_ROOT / ".env")


class Config:
    """Central configuration loaded from environment variables."""

    # LinkedIn
    LINKEDIN_SESSION_FILE: str = os.getenv("LINKEDIN_SESSION_FILE", "session.json")

    # Gemini AI
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # Gmail SMTP
    GMAIL_ADDRESS: str = os.getenv("GMAIL_ADDRESS", "")
    GMAIL_APP_PASSWORD: str = os.getenv("GMAIL_APP_PASSWORD", "")

    # Test Mode
    TEST_MODE: bool = os.getenv("TEST_MODE", "true").lower() == "true"
    TEST_RECIPIENT_EMAIL: str = os.getenv("TEST_RECIPIENT_EMAIL", "")

    # Limits
    DAILY_SEND_LIMIT: int = int(os.getenv("DAILY_SEND_LIMIT", "25"))
    EMAIL_DELAY_SECONDS: int = int(os.getenv("EMAIL_DELAY_SECONDS", "30"))

    # Resume
    RESUME_PATH: str = os.getenv("RESUME_PATH", "resumes/demo_resume.docx")

    # Database
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/recruitment.db")

    # Search Queries
    SEARCH_QUERIES: dict = {
        "java_developer": "Java Developer C2C",
        "business_analyst": "Business Analyst C2C",
        "project_manager": "Project Manager C2C",
        "data_analyst": "Data Analyst C2C",
    }

    # Filter keywords for excluding bench marketing/hotlist posts
    EXCLUDE_KEYWORDS: list = [
        "bench",
        "hotlist",
        "available consultant",
        "available candidates",
        "bench sales",
        "available on bench",
        "immediate joiners",
        "profiles available",
        "consultants available",
        "looking for project",
        "need project",
        "available resources",
        "bench strength",
    ]

    # Required keywords for valid C2C posts
    C2C_KEYWORDS: list = [
        "c2c",
        "corp to corp",
        "corp-to-corp",
        "corp 2 corp",
    ]

    # USA location keywords
    USA_KEYWORDS: list = [
        "usa",
        "united states",
        "remote",
        "hybrid",
        "onsite",
        "on-site",
        # Common US states/cities
        "california", "texas", "new york", "florida", "illinois",
        "georgia", "virginia", "washington", "massachusetts", "pennsylvania",
        "ohio", "north carolina", "new jersey", "arizona", "michigan",
        "san francisco", "los angeles", "chicago", "houston", "dallas",
        "austin", "seattle", "boston", "atlanta", "denver",
        "charlotte", "phoenix", "san jose", "columbus", "portland",
        "raleigh", "tampa", "minneapolis", "detroit", "nashville",
        "us", "u.s.", "u.s.a",
        # State abbreviations
        "ca", "tx", "ny", "fl", "il", "ga", "va", "wa", "ma", "pa",
        "oh", "nc", "nj", "az", "mi", "co", "mn", "wi", "or", "ct",
        "md", "tn", "in", "mo", "sc",
    ]

    @classmethod
    def validate(cls) -> list[str]:
        """Validate required configuration. Returns list of missing items."""
        warnings = []
        if not cls.GEMINI_API_KEY:
            warnings.append("GEMINI_API_KEY is not set")
        if not cls.GMAIL_ADDRESS:
            warnings.append("GMAIL_ADDRESS is not set")
        if not cls.GMAIL_APP_PASSWORD:
            warnings.append("GMAIL_APP_PASSWORD is not set")
        if cls.TEST_MODE and not cls.TEST_RECIPIENT_EMAIL:
            warnings.append("TEST_MODE is on but TEST_RECIPIENT_EMAIL is not set")
        return warnings

    @classmethod
    def get_session_path(cls) -> Path:
        return PROJECT_ROOT / cls.LINKEDIN_SESSION_FILE

    @classmethod
    def get_database_path(cls) -> Path:
        path = PROJECT_ROOT / cls.DATABASE_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def get_resume_path(cls) -> Path:
        return PROJECT_ROOT / cls.RESUME_PATH

    @classmethod
    def get_customized_resume_dir(cls) -> Path:
        path = PROJECT_ROOT / "customized_resumes"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @classmethod
    def get_export_dir(cls) -> Path:
        path = PROJECT_ROOT / "exports"
        path.mkdir(parents=True, exist_ok=True)
        return path
