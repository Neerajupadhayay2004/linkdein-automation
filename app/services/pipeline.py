"""
Main pipeline service.
Orchestrates the full workflow: scrape → filter → parse → customize → email → send.
"""

import logging
import time
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Confirm

from app.database import Database
from app.linkedin.login import LinkedInSession
from app.linkedin.scraper import LinkedInScraper
from app.linkedin.filters import PostFilter, create_filter_from_config
from app.linkedin.parser import PostParser
from app.resume.extractor import ResumeExtractor
from app.resume.customizer import ResumeCustomizer
from app.resume.validator import ResumeValidator
from app.ai.gemini_provider import GeminiProvider
from app.email.generator import EmailGenerator
from app.email.sender import EmailSender
from app.services.deduplication import DeduplicationService
from config import Config

logger = logging.getLogger(__name__)
console = Console()


class Pipeline:
    """Orchestrates the complete recruitment outreach pipeline."""

    def __init__(self):
        self.db = Database(Config.get_database_path())
        self.dedup = DeduplicationService(self.db)
        self.parser = PostParser()
        self.post_filter = create_filter_from_config(Config)
        self.ai_provider: Optional[GeminiProvider] = None
        self.email_sender: Optional[EmailSender] = None

        # Initialize AI if configured
        if Config.GEMINI_API_KEY:
            try:
                self.ai_provider = GeminiProvider(Config.GEMINI_API_KEY)
                logger.info("Gemini AI provider initialized")
            except Exception as e:
                logger.warning("Gemini initialization failed: %s", e)

        # Initialize email sender if configured
        if Config.GMAIL_ADDRESS and Config.GMAIL_APP_PASSWORD:
            self.email_sender = EmailSender(
                gmail_address=Config.GMAIL_ADDRESS,
                gmail_app_password=Config.GMAIL_APP_PASSWORD,
                test_mode=Config.TEST_MODE,
                test_recipient=Config.TEST_RECIPIENT_EMAIL,
                daily_limit=Config.DAILY_SEND_LIMIT,
                delay_seconds=Config.EMAIL_DELAY_SECONDS,
            )

    def run_search(self, query_key: str) -> list[dict]:
        """
        Run a single search query through the full pipeline.
        Returns list of valid parsed posts.
        """
        if query_key not in Config.SEARCH_QUERIES:
            console.print(f"[red]Unknown query key: {query_key}[/red]")
            return []

        query = Config.SEARCH_QUERIES[query_key]
        console.print(f"\n[bold cyan]🔍 Searching: {query}[/bold cyan]")

        # Load LinkedIn session
        session = LinkedInSession(Config.get_session_path())
        if not session.load_session(headless=True):
            console.print("[red]❌ Failed to load LinkedIn session. Run 'Setup LinkedIn Session' first.[/red]")
            return []

        try:
            # Scrape posts
            scraper = LinkedInScraper(session.get_page())
            raw_posts = scraper.search_posts(query, max_posts=25)
            console.print(f"  📥 Found {len(raw_posts)} raw posts")

            if not raw_posts:
                return []

            # Deduplicate
            new_posts = self.dedup.filter_new_posts(raw_posts)
            console.print(f"  🔄 {len(new_posts)} new posts after deduplication")

            # Filter and parse
            valid_posts = []
            for post in new_posts:
                is_valid, reason = self.post_filter.filter_post(post)
                if not is_valid:
                    logger.debug("Post filtered out: %s - %s", post.get("post_url", ""), reason)
                    continue

                # Parse structured data
                parsed = self.parser.parse(post)
                parsed["search_query"] = query_key

                # Save to database
                post_id = self.db.insert_job_post(
                    post_url=parsed["post_url"],
                    recruiter_name=parsed["recruiter_name"],
                    recruiter_email=parsed["recruiter_email"],
                    role=parsed["role"],
                    job_description=parsed["job_description"],
                    posted_time=parsed["posted_time"],
                    search_query=query_key,
                )

                if post_id:
                    parsed["id"] = post_id
                    valid_posts.append(parsed)

            console.print(f"  ✅ {len(valid_posts)} valid posts saved to database")
            return valid_posts

        except Exception as e:
            logger.error("Search pipeline error: %s", e)
            console.print(f"[red]Error during search: {e}[/red]")
            return []
        finally:
            session.close()

    def run_all_searches(self) -> list[dict]:
        """Run all configured search queries."""
        all_posts = []
        for query_key in Config.SEARCH_QUERIES:
            posts = self.run_search(query_key)
            all_posts.extend(posts)
            # Be respectful with LinkedIn
            if posts:
                time.sleep(5)
        return all_posts

    def process_outreach(self) -> int:
        """
        Process pending outreach: customize resumes, generate emails, send with approval.
        Returns count of emails sent.
        """
        posts = self.db.get_posts_without_outreach()
        if not posts:
            console.print("[yellow]No pending posts for outreach[/yellow]")
            return 0

        console.print(f"\n[bold cyan]📧 Processing {len(posts)} posts for outreach[/bold cyan]")

        # Check prerequisites
        resume_path = Config.get_resume_path()
        if not resume_path.exists():
            console.print(f"[red]Resume not found: {resume_path}[/red]")
            console.print("[yellow]Place your resume DOCX at the configured path[/yellow]")
            return 0

        if not self.ai_provider:
            console.print("[yellow]⚠️ Gemini AI not configured - using template emails[/yellow]")

        if not self.email_sender:
            console.print("[red]❌ Gmail not configured. Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD[/red]")
            return 0

        # Extract resume
        try:
            extractor = ResumeExtractor(resume_path)
            resume_data = extractor.extract()
        except Exception as e:
            console.print(f"[red]Failed to read resume: {e}[/red]")
            return 0

        email_gen = EmailGenerator(self.ai_provider)
        customizer = ResumeCustomizer(resume_path, Config.get_customized_resume_dir())
        validator = ResumeValidator(resume_data["full_text"])

        sent_count = 0

        for post in posts:
            if not self.db.can_send_today(Config.DAILY_SEND_LIMIT):
                console.print("[yellow]Daily send limit reached. Stopping.[/yellow]")
                break

            if not post.get("recruiter_email"):
                logger.debug("No email for post %s, skipping", post["id"])
                continue

            # Check duplicate outreach
            if self.dedup.is_duplicate_email_for_role(post["recruiter_email"], post["role"]):
                logger.info("Already contacted %s for %s", post["recruiter_email"], post["role"])
                continue

            console.print(f"\n{'='*60}")

            # Customize resume
            customized_path = None
            if self.ai_provider:
                try:
                    suggestions = self.ai_provider.customize_resume(
                        resume_text=resume_data["full_text"],
                        job_description=post["job_description"],
                        role=post["role"],
                    )

                    # Validate truthfulness
                    is_valid, issues = validator.full_validation(suggestions)
                    if not is_valid:
                        console.print("[yellow]⚠️ Validation issues in resume customization:[/yellow]")
                        for issue in issues:
                            console.print(f"  - {issue}")
                        # Still proceed but with warning

                    customized_path = customizer.apply_customization(
                        ai_suggestions=suggestions,
                        job_role=post["role"],
                        recruiter_name=post["recruiter_name"],
                    )
                except Exception as e:
                    logger.error("Resume customization failed: %s", e)
                    customized_path = resume_path  # Use original

            if not customized_path:
                customized_path = resume_path

            # Generate email
            email_data = email_gen.generate(
                job_description=post["job_description"],
                role=post["role"],
                recruiter_name=post["recruiter_name"],
                resume_text=resume_data["full_text"],
            )

            # Display for approval
            self._display_outreach_preview(post, email_data, customized_path)

            # Ask for explicit approval
            approved = Confirm.ask("\n[bold]Do you approve sending this email?[/bold]")

            if not approved:
                console.print("[yellow]Skipped.[/yellow]")
                outreach_id = self.db.insert_outreach(
                    job_post_id=post["id"],
                    recipient_email=post["recruiter_email"],
                    email_subject=email_data["subject"],
                    email_body=email_data["body"],
                    customized_resume_path=str(customized_path),
                )
                self.db.mark_outreach_rejected(outreach_id)
                continue

            # Send email
            outreach_id = self.db.insert_outreach(
                job_post_id=post["id"],
                recipient_email=post["recruiter_email"],
                email_subject=email_data["subject"],
                email_body=email_data["body"],
                customized_resume_path=str(customized_path),
            )

            success, msg = self.email_sender.send_email(
                to_email=post["recruiter_email"],
                subject=email_data["subject"],
                body=email_data["body"],
                attachment_path=customized_path,
            )

            if success:
                self.db.mark_outreach_sent(outreach_id)
                self.db.increment_send_count()
                sent_count += 1
                console.print(f"[green]✅ {msg}[/green]")
            else:
                console.print(f"[red]❌ {msg}[/red]")

        console.print(f"\n[bold green]📊 Total emails sent: {sent_count}[/bold green]")
        return sent_count

    def _display_outreach_preview(self, post: dict, email_data: dict, resume_path: Path):
        """Display outreach details for user review before sending."""
        # Recruiter details
        console.print(Panel(
            f"[bold]Recruiter:[/bold] {post['recruiter_name']}\n"
            f"[bold]Email:[/bold] {post['recruiter_email']}\n"
            f"[bold]Role:[/bold] {post['role']}\n"
            f"[bold]Post URL:[/bold] {post['post_url']}\n"
            f"[bold]Posted:[/bold] {post.get('posted_time', 'Unknown')}",
            title="📋 Recruiter Details",
            border_style="cyan",
        ))

        # JD preview
        jd_preview = post.get("job_description", "")[:500]
        if len(post.get("job_description", "")) > 500:
            jd_preview += "..."
        console.print(Panel(
            jd_preview,
            title="📄 Job Description Preview",
            border_style="blue",
        ))

        # Email preview
        console.print(Panel(
            f"[bold]Subject:[/bold] {email_data['subject']}\n\n"
            f"{email_data['body']}",
            title="✉️ Generated Email",
            border_style="green",
        ))

        # Resume path
        mode = "[TEST MODE]" if Config.TEST_MODE else "[LIVE]"
        console.print(Panel(
            f"[bold]Resume:[/bold] {resume_path}\n"
            f"[bold]Mode:[/bold] {mode}",
            title="📎 Attachment",
            border_style="yellow",
        ))

    def view_results(self):
        """Display all valid posts in a formatted table."""
        posts = self.db.get_all_valid_posts()
        if not posts:
            console.print("[yellow]No results found[/yellow]")
            return

        table = Table(title=f"📊 Job Posts ({len(posts)} results)")
        table.add_column("ID", style="cyan", width=4)
        table.add_column("Role", style="green", width=25)
        table.add_column("Recruiter", style="yellow", width=20)
        table.add_column("Email", style="blue", width=30)
        table.add_column("Query", style="magenta", width=15)
        table.add_column("Posted", style="white", width=12)

        for post in posts:
            table.add_row(
                str(post["id"]),
                post.get("role", "")[:25],
                post.get("recruiter_name", "")[:20],
                post.get("recruiter_email", "")[:30] or "N/A",
                post.get("search_query", "")[:15],
                post.get("posted_time", "")[:12],
            )

        console.print(table)

        # Show stats
        stats = self.db.get_stats()
        console.print(f"\n[bold]Total posts:[/bold] {stats['total_posts']}")
        console.print(f"[bold]Valid posts:[/bold] {stats['valid_posts']}")
        console.print(f"[bold]Emails sent:[/bold] {stats['emails_sent']}")
        console.print(f"[bold]Sent today:[/bold] {stats['today_sent']}")

    def export_csv(self) -> Optional[str]:
        """Export results to CSV."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = Config.get_export_dir() / f"job_posts_{timestamp}.csv"
        count = self.db.export_to_csv(filepath)
        if count > 0:
            console.print(f"[green]✅ Exported {count} posts to {filepath}[/green]")
            return str(filepath)
        else:
            console.print("[yellow]No data to export[/yellow]")
            return None

    def close(self):
        """Clean up resources."""
        self.db.close()
