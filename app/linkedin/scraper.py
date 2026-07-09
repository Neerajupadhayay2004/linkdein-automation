"""
LinkedIn content/post scraper using Playwright.
Searches for job posts and extracts raw post data.
"""

import logging
import re
import time
from typing import Optional
from urllib.parse import quote_plus

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

logger = logging.getLogger(__name__)

LINKEDIN_SEARCH_URL = "https://www.linkedin.com/search/results/content/"


class LinkedInScraper:
    """Scrapes LinkedIn content search results for job posts."""

    def __init__(self, page: Page):
        self.page = page

    def search_posts(self, query: str, max_posts: int = 25) -> list[dict]:
        """
        Search LinkedIn content for posts matching the query.
        Filters for posts from the last 24 hours using LinkedIn's date filter.
        Returns list of raw post data dictionaries.
        """
        logger.info("Searching LinkedIn for: %s", query)
        encoded_query = quote_plus(query)
        # datePosted=past-24h filters for posts in the last 24 hours
        search_url = (
            f"{LINKEDIN_SEARCH_URL}?keywords={encoded_query}"
            f"&datePosted=%22past-24h%22&origin=FACETED_SEARCH&sortBy=%22date_posted%22"
        )

        try:
            self.page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
            self.page.wait_for_timeout(3000)  # Let results load
        except PlaywrightTimeout:
            logger.error("Timeout loading search results for: %s", query)
            return []
        except Exception as e:
            logger.error("Error loading search: %s", e)
            return []

        # Check if we got results
        if self._is_no_results():
            logger.info("No results found for: %s", query)
            return []

        posts = []
        scroll_attempts = 0
        max_scrolls = 10

        while len(posts) < max_posts and scroll_attempts < max_scrolls:
            new_posts = self._extract_visible_posts()
            for post in new_posts:
                if post not in posts and len(posts) < max_posts:
                    posts.append(post)

            if len(posts) >= max_posts:
                break

            # Scroll down to load more
            self.page.evaluate("window.scrollBy(0, 1000)")
            self.page.wait_for_timeout(2000)
            scroll_attempts += 1

            # Check for "Show more results" button
            try:
                show_more = self.page.query_selector(
                    "button.scaffold-finite-scroll__load-button"
                )
                if show_more and show_more.is_visible():
                    show_more.click()
                    self.page.wait_for_timeout(2000)
            except Exception:
                pass

        logger.info("Found %d posts for query: %s", len(posts), query)
        return posts

    def _is_no_results(self) -> bool:
        """Check if the search returned no results."""
        try:
            no_results_selectors = [
                "div.search-reusable-search-no-results",
                "h2.search-reusable-search-no-results__title",
                ".search-no-results__message",
            ]
            for selector in no_results_selectors:
                el = self.page.query_selector(selector)
                if el and el.is_visible():
                    return True
            return False
        except Exception:
            return False

    def _extract_visible_posts(self) -> list[dict]:
        """Extract post data from currently visible post elements."""
        posts = []

        # LinkedIn content search results are in feed update containers
        post_selectors = [
            "div.feed-shared-update-v2",
            "div.update-components-actor",
            "li.reusable-search__result-container",
        ]

        post_elements = []
        for selector in post_selectors:
            elements = self.page.query_selector_all(selector)
            if elements:
                post_elements = elements
                break

        if not post_elements:
            # Fallback: try to get any search result containers
            post_elements = self.page.query_selector_all(
                "div[data-urn]"
            )

        for element in post_elements:
            try:
                post_data = self._parse_post_element(element)
                if post_data:
                    posts.append(post_data)
            except Exception as e:
                logger.debug("Error parsing post element: %s", e)
                continue

        return posts

    def _parse_post_element(self, element) -> Optional[dict]:
        """Parse a single post element and extract data."""
        try:
            # Extract post text content
            text_content = ""
            text_selectors = [
                ".feed-shared-text__text-view",
                ".update-components-text",
                "span.break-words",
                ".feed-shared-update-v2__description",
            ]
            for sel in text_selectors:
                text_el = element.query_selector(sel)
                if text_el:
                    text_content = text_el.inner_text().strip()
                    if text_content:
                        break

            if not text_content:
                # Try getting all text from the element
                text_content = element.inner_text().strip()

            if not text_content or len(text_content) < 50:
                return None

            # Extract author/recruiter name
            author_name = ""
            author_selectors = [
                ".update-components-actor__name span",
                ".feed-shared-actor__name span",
                "span.feed-shared-actor__title",
                ".update-components-actor__title span",
            ]
            for sel in author_selectors:
                name_el = element.query_selector(sel)
                if name_el:
                    author_name = name_el.inner_text().strip()
                    # Clean up name (remove "• 1st", "• 2nd" etc.)
                    author_name = re.sub(r"\s*[•·]\s*(1st|2nd|3rd|\d+th).*", "", author_name)
                    if author_name:
                        break

            # Extract post URL
            post_url = ""
            link_selectors = [
                "a.app-aware-link[href*='activity']",
                "a[href*='/feed/update/']",
                "a.update-components-actor__meta-link",
                "a.feed-shared-actor__container-link",
            ]
            for sel in link_selectors:
                link_el = element.query_selector(sel)
                if link_el:
                    href = link_el.get_attribute("href") or ""
                    if href:
                        # Clean URL
                        post_url = href.split("?")[0]
                        if not post_url.startswith("http"):
                            post_url = "https://www.linkedin.com" + post_url
                        break

            # If no specific post URL, try data-urn
            if not post_url:
                urn = element.get_attribute("data-urn") or ""
                if urn:
                    activity_id = urn.split(":")[-1]
                    post_url = f"https://www.linkedin.com/feed/update/urn:li:activity:{activity_id}"

            # Extract posted time
            posted_time = ""
            time_selectors = [
                ".update-components-actor__sub-description span",
                ".feed-shared-actor__sub-description span",
                "time",
                "span.visually-hidden",
            ]
            for sel in time_selectors:
                time_els = element.query_selector_all(sel)
                for time_el in time_els:
                    time_text = time_el.inner_text().strip().lower()
                    if any(t in time_text for t in ["hr", "hour", "min", "ago", "day", "1d", "2d"]):
                        posted_time = time_text
                        break
                if posted_time:
                    break

            return {
                "author_name": author_name,
                "text_content": text_content,
                "post_url": post_url,
                "posted_time": posted_time,
            }

        except Exception as e:
            logger.debug("Error in _parse_post_element: %s", e)
            return None

    def get_post_details(self, post_url: str) -> Optional[dict]:
        """Navigate to a specific post to get full details."""
        try:
            self.page.goto(post_url, wait_until="domcontentloaded", timeout=20000)
            self.page.wait_for_timeout(2000)

            # Get full post text
            text = ""
            for sel in [".feed-shared-text__text-view", ".update-components-text", "span.break-words"]:
                el = self.page.query_selector(sel)
                if el:
                    text = el.inner_text().strip()
                    if text:
                        break

            return {"full_text": text, "url": post_url}
        except Exception as e:
            logger.error("Error getting post details: %s", e)
            return None
