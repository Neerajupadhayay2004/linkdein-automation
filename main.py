#!/usr/bin/env python3
"""
AI Recruitment & Outreach Automation System
Main CLI entry point.
"""

import logging
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from app.linkedin.login import LinkedInSession
from app.services.pipeline import Pipeline

console = Console()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("recruitment.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


def display_banner():
    """Display the application banner."""
    banner = """
╔══════════════════════════════════════════════════════════╗
║       AI Recruitment & Outreach Automation System       ║
║                                                         ║
║  LinkedIn → Filter → AI Resume → Email → Outreach       ║
╚══════════════════════════════════════════════════════════╝
    """
    console.print(Panel(banner, style="bold cyan"))

    # Show mode
    if Config.TEST_MODE:
        console.print("[bold yellow]⚠️  TEST MODE is ON - Emails will go to test recipient only[/bold yellow]")
    else:
        console.print("[bold red]🔴 LIVE MODE - Emails will be sent to real recruiters![/bold red]")

    # Config warnings
    warnings = Config.validate()
    if warnings:
        console.print("\n[yellow]Configuration warnings:[/yellow]")
        for w in warnings:
            console.print(f"  ⚠️  {w}")


def display_menu():
    """Display the main menu."""
    console.print("\n[bold]═══ Main Menu ═══[/bold]")
    console.print("[1] 🔐 Setup LinkedIn Session")
    console.print("[2] ✅ Validate Session")
    console.print("[3] ☕ Java Developer + C2C")
    console.print("[4] 📊 Business Analyst + C2C")
    console.print("[5] 📋 Project Manager + C2C")
    console.print("[6] 📈 Data Analyst + C2C")
    console.print("[7] 🔍 Run All Searches")
    console.print("[8] 📋 View Results")
    console.print("[9] 📁 Export CSV")
    console.print("[10] 📧 Process Outreach (Email Pipeline)")
    console.print("[0] 🚪 Exit")


def handle_session_setup():
    """Handle LinkedIn session setup."""
    session = LinkedInSession(Config.get_session_path())
    success = session.setup_first_login()
    if success:
        console.print("[green]✅ LinkedIn session saved successfully![/green]")
    else:
        console.print("[red]❌ Session setup failed. Please try again.[/red]")


def handle_session_validate():
    """Handle LinkedIn session validation."""
    session_path = Config.get_session_path()
    if not session_path.exists():
        console.print("[red]❌ No session file found. Run 'Setup LinkedIn Session' first.[/red]")
        return

    session = LinkedInSession(session_path)
    is_valid = session.validate_session()
    if is_valid:
        console.print("[green]✅ Session is valid and active![/green]")
    else:
        console.print("[red]❌ Session is expired or invalid. Please set up again.[/red]")


def main():
    """Main CLI loop."""
    display_banner()

    pipeline = Pipeline()

    query_map = {
        "3": "java_developer",
        "4": "business_analyst",
        "5": "project_manager",
        "6": "data_analyst",
    }

    try:
        while True:
            display_menu()
            choice = Prompt.ask("\n[bold]Select option[/bold]", default="0")

            if choice == "0":
                console.print("[cyan]👋 Goodbye![/cyan]")
                break

            elif choice == "1":
                handle_session_setup()

            elif choice == "2":
                handle_session_validate()

            elif choice in query_map:
                results = pipeline.run_search(query_map[choice])
                if results:
                    console.print(f"\n[green]Found {len(results)} valid posts[/green]")
                    process = Prompt.ask(
                        "Process outreach for these results?",
                        choices=["y", "n"],
                        default="n",
                    )
                    if process == "y":
                        pipeline.process_outreach()

            elif choice == "7":
                results = pipeline.run_all_searches()
                console.print(f"\n[green]Total: {len(results)} valid posts across all searches[/green]")
                if results:
                    process = Prompt.ask(
                        "Process outreach for all results?",
                        choices=["y", "n"],
                        default="n",
                    )
                    if process == "y":
                        pipeline.process_outreach()

            elif choice == "8":
                pipeline.view_results()

            elif choice == "9":
                pipeline.export_csv()

            elif choice == "10":
                pipeline.process_outreach()

            else:
                console.print("[red]Invalid option. Please try again.[/red]")

    except KeyboardInterrupt:
        console.print("\n[cyan]👋 Interrupted. Goodbye![/cyan]")
    finally:
        pipeline.close()


if __name__ == "__main__":
    main()
