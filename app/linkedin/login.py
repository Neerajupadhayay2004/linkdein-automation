"""
LinkedIn session management using Playwright.
Supports manual login with CAPTCHA/2FA, session save/restore.
"""

import json
import logging
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright, Browser, BrowserContext, Page

logger = logging.getLogger(__name__)

LINKEDIN_URL = "https://www.linkedin.com"
LINKEDIN_LOGIN_URL = "https://www.linkedin.com/login"
LINKEDIN_FEED_URL = "https://www.linkedin.com/feed"


class LinkedInSession:
    """Manages LinkedIn browser sessions with Playwright."""

    def __init__(self, session_file: str | Path):
        self.session_file = Path(session_file)
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    def setup_first_login(self) -> bool:
        """
        Open LinkedIn login page in a visible browser for manual login.
        User completes CAPTCHA, 2FA, etc. manually.
        Session is saved after successful login.
        Returns True if login was successful.
        """
        logger.info("Starting LinkedIn manual login flow...")
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        self.context = self.browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )
        self.page = self.context.new_page()

        try:
            self.page.goto(LINKEDIN_LOGIN_URL, wait_until="domcontentloaded")
            logger.info("LinkedIn login page opened. Please log in manually.")
            print("\n" + "=" * 60)
            print("🔐 LinkedIn Login Required")
            print("=" * 60)
            print("1. Enter your LinkedIn credentials in the browser window")
            print("2. Complete any CAPTCHA or 2FA challenges")
            print("3. Wait until the feed page loads")
            print("4. Then press ENTER here to save the session")
            print("=" * 60)

            input("\n⏳ Press ENTER after you've logged in successfully...")

            # Verify login was successful
            current_url = self.page.url
            if "feed" in current_url or "mynetwork" in current_url:
                self._save_session()
                logger.info("✅ Session saved successfully!")
                print("✅ Session saved to", self.session_file)
                return True
            else:
                # Give user another chance - maybe they're on a different valid page
                print(f"\n⚠️  Current URL: {current_url}")
                print("This doesn't look like the LinkedIn feed.")
                retry = input("Are you logged in? (y/n): ").strip().lower()
                if retry == "y":
                    self._save_session()
                    logger.info("✅ Session saved (user confirmed login)")
                    return True
                else:
                    logger.warning("Login not confirmed. Session not saved.")
                    return False

        except Exception as e:
            logger.error("Login setup failed: %s", e)
            return False
        finally:
            self._cleanup()

    def _save_session(self):
        """Save browser cookies and storage state to session file."""
        if self.context:
            state = self.context.storage_state()
            with open(self.session_file, "w") as f:
                json.dump(state, f, indent=2)
            logger.info("Session state saved to %s", self.session_file)

    def load_session(self, headless: bool = True) -> bool:
        """
        Load a previously saved session.
        Returns True if session was loaded successfully.
        """
        if not self.session_file.exists():
            logger.error("Session file not found: %s", self.session_file)
            return False

        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=headless,
                args=["--disable-blink-features=AutomationControlled"],
            )
            self.context = self.browser.new_context(
                storage_state=str(self.session_file),
                viewport={"width": 1280, "height": 800},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )
            self.page = self.context.new_page()
            logger.info("Session loaded from %s", self.session_file)
            return True
        except Exception as e:
            logger.error("Failed to load session: %s", e)
            self._cleanup()
            return False

    def validate_session(self) -> bool:
        """
        Validate that the current session is still active.
        Returns True if we can access the LinkedIn feed.
        """
        if not self.page:
            if not self.load_session(headless=True):
                return False

        try:
            self.page.goto(LINKEDIN_FEED_URL, wait_until="domcontentloaded", timeout=30000)
            # Check if we're redirected to login page
            current_url = self.page.url
            if "login" in current_url or "authwall" in current_url:
                logger.warning("Session expired - redirected to login")
                return False

            # Check for feed content
            self.page.wait_for_timeout(3000)
            is_valid = "feed" in self.page.url
            if is_valid:
                logger.info("✅ Session is valid")
            else:
                logger.warning("❌ Session appears invalid (URL: %s)", self.page.url)
            return is_valid
        except Exception as e:
            logger.error("Session validation failed: %s", e)
            return False
        finally:
            self._cleanup()

    def get_page(self) -> Optional[Page]:
        """Get the current page object for scraping."""
        return self.page

    def _cleanup(self):
        """Clean up browser resources."""
        try:
            if self.page:
                self.page.close()
                self.page = None
            if self.context:
                self.context.close()
                self.context = None
            if self.browser:
                self.browser.close()
                self.browser = None
            if self.playwright:
                self.playwright.stop()
                self.playwright = None
        except Exception as e:
            logger.debug("Cleanup warning: %s", e)

    def close(self):
        """Public method to close all resources."""
        self._cleanup()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
