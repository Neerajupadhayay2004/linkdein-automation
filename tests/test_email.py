"""
Tests for the email generator and sender modules.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.email.generator import EmailGenerator
from app.email.sender import EmailSender


class TestEmailGenerator:
    """Tests for EmailGenerator class."""

    def test_template_fallback(self):
        """Should generate template email when no AI provider."""
        gen = EmailGenerator(ai_provider=None)
        result = gen.generate(
            job_description="Java Developer needed with Spring Boot",
            role="Java Developer",
            recruiter_name="John Smith",
            resume_text="Java, Python, Spring Boot",
        )
        assert "subject" in result
        assert "body" in result
        assert "Java Developer" in result["subject"]
        assert "John Smith" in result["body"]

    def test_template_has_required_fields(self):
        """Template email should have subject and non-empty body."""
        gen = EmailGenerator(ai_provider=None)
        result = gen.generate(
            job_description="BA needed",
            role="Business Analyst",
            recruiter_name="Jane",
            resume_text="SQL, Requirements",
        )
        assert len(result["subject"]) > 0
        assert len(result["body"]) > 0
        assert "resume" in result["body"].lower()

    def test_ai_provider_used_when_available(self):
        """Should use AI provider when available."""
        mock_ai = MagicMock()
        mock_ai.generate_email.return_value = {
            "subject": "AI Subject",
            "body": "AI Body",
        }
        gen = EmailGenerator(ai_provider=mock_ai)
        result = gen.generate("JD", "Role", "Name", "Resume")
        assert result["subject"] == "AI Subject"
        mock_ai.generate_email.assert_called_once()

    def test_ai_failure_falls_back_to_template(self):
        """Should fall back to template when AI fails."""
        mock_ai = MagicMock()
        mock_ai.generate_email.side_effect = Exception("API Error")
        gen = EmailGenerator(ai_provider=mock_ai)
        result = gen.generate("JD", "Java Developer", "Bob", "Resume")
        assert "subject" in result
        assert "Java Developer" in result["subject"]


class TestEmailSender:
    """Tests for EmailSender class."""

    def test_test_mode_redirects(self):
        """In test mode, emails should be redirected to test recipient."""
        sender = EmailSender(
            gmail_address="sender@gmail.com",
            gmail_app_password="fake",
            test_mode=True,
            test_recipient="test@test.com",
            daily_limit=10,
            delay_seconds=0,
        )
        # We can't actually send, but we can verify the configuration
        assert sender.test_mode is True
        assert sender.test_recipient == "test@test.com"

    def test_daily_limit_tracking(self):
        """Should track daily send count."""
        sender = EmailSender(
            gmail_address="sender@gmail.com",
            gmail_app_password="fake",
            test_mode=True,
            test_recipient="test@test.com",
            daily_limit=2,
            delay_seconds=0,
        )
        sender._sent_today = 2
        success, msg = sender.send_email(
            "recruiter@company.com", "Subject", "Body"
        )
        assert success is False
        assert "limit" in msg.lower()

    def test_no_recipient_fails(self):
        """Should fail gracefully with no recipient."""
        sender = EmailSender(
            gmail_address="sender@gmail.com",
            gmail_app_password="fake",
            test_mode=False,
            test_recipient="",
            daily_limit=10,
            delay_seconds=0,
        )
        success, msg = sender.send_email("", "Subject", "Body")
        assert success is False

    @patch("app.email.sender.smtplib.SMTP")
    def test_successful_send(self, mock_smtp):
        """Should send email successfully via SMTP mock."""
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp.return_value.__exit__ = MagicMock(return_value=False)

        sender = EmailSender(
            gmail_address="sender@gmail.com",
            gmail_app_password="app-pass",
            test_mode=True,
            test_recipient="test@test.com",
            daily_limit=10,
            delay_seconds=0,
        )
        success, msg = sender.send_email(
            "recruiter@company.com",
            "Application for Java Dev",
            "Dear Recruiter...",
        )
        assert success is True
        assert "sent" in msg.lower()

    @patch("app.email.sender.smtplib.SMTP")
    def test_test_connection_no_credentials(self, mock_smtp):
        """Test connection should fail with bad credentials."""
        import smtplib
        mock_server = MagicMock()
        mock_server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"Authentication failed")
        mock_smtp.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp.return_value.__exit__ = MagicMock(return_value=False)
        
        sender = EmailSender(
            gmail_address="",
            gmail_app_password="",
            test_mode=True,
            test_recipient="test@test.com",
        )
        success, msg = sender.test_connection()
        assert success is False
