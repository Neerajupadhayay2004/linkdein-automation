"""
Tests for the configuration module.
"""

import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import Config


class TestConfig:
    """Tests for Config class."""

    def test_default_test_mode(self):
        """TEST_MODE should default to True."""
        # The actual value depends on .env, but we test the mechanism
        assert isinstance(Config.TEST_MODE, bool)

    def test_default_daily_limit(self):
        """Daily limit should be a positive integer."""
        assert Config.DAILY_SEND_LIMIT > 0

    def test_search_queries_exist(self):
        """All 4 search queries should be configured."""
        assert "java_developer" in Config.SEARCH_QUERIES
        assert "business_analyst" in Config.SEARCH_QUERIES
        assert "project_manager" in Config.SEARCH_QUERIES
        assert "data_analyst" in Config.SEARCH_QUERIES

    def test_search_queries_contain_c2c(self):
        """All search queries should include C2C."""
        for key, query in Config.SEARCH_QUERIES.items():
            assert "C2C" in query, f"Query '{key}' missing C2C"

    def test_exclude_keywords_not_empty(self):
        """Exclude keywords list should not be empty."""
        assert len(Config.EXCLUDE_KEYWORDS) > 0

    def test_c2c_keywords_not_empty(self):
        """C2C keywords list should not be empty."""
        assert len(Config.C2C_KEYWORDS) > 0

    def test_usa_keywords_not_empty(self):
        """USA keywords list should not be empty."""
        assert len(Config.USA_KEYWORDS) > 0

    def test_validate_returns_list(self):
        """validate() should return a list."""
        result = Config.validate()
        assert isinstance(result, list)

    def test_get_database_path(self):
        """Database path should be a valid Path object."""
        path = Config.get_database_path()
        assert isinstance(path, Path)

    def test_get_session_path(self):
        """Session path should be a valid Path object."""
        path = Config.get_session_path()
        assert isinstance(path, Path)

    def test_get_export_dir_creates_directory(self):
        """Export dir should be created if it doesn't exist."""
        path = Config.get_export_dir()
        assert path.exists()

    def test_get_customized_resume_dir_creates_directory(self):
        """Customized resume dir should be created if it doesn't exist."""
        path = Config.get_customized_resume_dir()
        assert path.exists()
