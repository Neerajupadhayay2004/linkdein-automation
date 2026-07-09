"""
Email sender via Gmail SMTP.
Supports TEST_MODE to send only to test recipient.
Includes rate limiting, daily send limits, and error handling.
"""

import logging
import smtplib
import time
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = 587


class EmailSender:
    """Sends emails via Gmail SMTP with rate limiting and safety controls."""

    def __init__(
        self,
        gmail_address: str,
        gmail_app_password: str,
        test_mode: bool = True,
        test_recipient: str = "",
        daily_limit: int = 25,
        delay_seconds: int = 30,
    ):
        self.gmail_address = gmail_address
        self.gmail_app_password = gmail_app_password
        self.test_mode = test_mode
        self.test_recipient = test_recipient
        self.daily_limit = daily_limit
        self.delay_seconds = delay_seconds
        self._sent_today = 0

        if not gmail_address or not gmail_app_password:
            logger.warning("Gmail credentials not configured - emails will fail")

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        attachment_path: Optional[str | Path] = None,
    ) -> tuple[bool, str]:
        """
        Send an email with optional attachment.
        In TEST_MODE, sends to test recipient instead of actual recruiter.
        Returns (success, message).
        """
        # Apply test mode
        actual_recipient = self.test_recipient if self.test_mode else to_email

        if not actual_recipient:
            return False, "No recipient email address"

        if self.test_mode:
            logger.info("TEST_MODE: Redirecting email from %s to %s", to_email, actual_recipient)
            subject = f"[TEST - Would go to: {to_email}] {subject}"

        # Check daily limit
        if self._sent_today >= self.daily_limit:
            msg = f"Daily send limit reached ({self.daily_limit})"
            logger.warning(msg)
            return False, msg

        # Build email
        message = MIMEMultipart()
        message["From"] = self.gmail_address
        message["To"] = actual_recipient
        message["Subject"] = subject
        message.attach(MIMEText(body, "plain"))

        # Attach resume if provided
        if attachment_path:
            attachment_path = Path(attachment_path)
            if attachment_path.exists():
                try:
                    with open(attachment_path, "rb") as f:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header(
                            "Content-Disposition",
                            f"attachment; filename={attachment_path.name}",
                        )
                        message.attach(part)
                    logger.debug("Attached: %s", attachment_path.name)
                except Exception as e:
                    logger.error("Failed to attach file: %s", e)
            else:
                logger.warning("Attachment not found: %s", attachment_path)

        # Send via SMTP
        try:
            with smtplib.SMTP(GMAIL_SMTP_HOST, GMAIL_SMTP_PORT) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.gmail_address, self.gmail_app_password)
                server.send_message(message)

            self._sent_today += 1
            mode_str = " (TEST MODE)" if self.test_mode else ""
            msg = f"Email sent to {actual_recipient}{mode_str}"
            logger.info(msg)

            # Rate limiting delay
            if self.delay_seconds > 0:
                logger.debug("Waiting %d seconds before next send...", self.delay_seconds)
                time.sleep(self.delay_seconds)

            return True, msg

        except smtplib.SMTPAuthenticationError:
            msg = "Gmail authentication failed. Check GMAIL_ADDRESS and GMAIL_APP_PASSWORD"
            logger.error(msg)
            return False, msg
        except smtplib.SMTPException as e:
            msg = f"SMTP error: {e}"
            logger.error(msg)
            return False, msg
        except Exception as e:
            msg = f"Email send failed: {e}"
            logger.error(msg)
            return False, msg

    def test_connection(self) -> tuple[bool, str]:
        """Test SMTP connection without sending an email."""
        try:
            with smtplib.SMTP(GMAIL_SMTP_HOST, GMAIL_SMTP_PORT) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.gmail_address, self.gmail_app_password)
            return True, "SMTP connection successful"
        except smtplib.SMTPAuthenticationError:
            return False, "Authentication failed - check Gmail App Password"
        except Exception as e:
            return False, f"Connection failed: {e}"
