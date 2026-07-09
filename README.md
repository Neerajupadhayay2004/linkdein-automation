# AI Recruitment & Outreach Automation System

A complete, modular Python automation system that finds relevant job posts on LinkedIn, filters them, extracts recruiter information, customizes your resume using Google Gemini AI, and sends personalized outreach emails via Gmail SMTP.
<img width="1920" height="1080" alt="Screenshot_2026-07-09_19-24-31" src="https://github.com/user-attachments/assets/3207bc45-4caa-44fd-930e-22e9af9e3e33" />
<img width="1920" height="1080" alt="Screenshot_2026-07-09_19-25-21" src="https://github.com/user-attachments/assets/d5b18a15-fa75-4b52-a7ed-3734414cf0b5" />
<img width="722" height="1600" alt="image" src="https://github.com/user-attachments/assets/d0461d5f-ba2e-4be2-8256-8a2fb819616f" />
<img width="1920" height="1080" alt="Screenshot_2026-07-09_19-25-52" src="https://github.com/user-attachments/assets/88b84db8-d8bb-473a-a620-018801a7e2fe" />
<img width="1920" height="1080" alt="Screenshot_2026-07-09_19-26-08" src="https://github.com/user-attachments/assets/4eba8d0a-7470-4dd4-a827-81ad9f69dc0b" />
![Uploading Screenshot_2026-07-09_19-30-01.png…]()


## Features

- **Playwright Automation**: Logs into LinkedIn (supports manual 2FA/CAPTCHA completion) and securely reuses the session.
- **Smart Searching & Filtering**: Finds C2C jobs for Java Developers, Business Analysts, Project Managers, and Data Analysts posted within the last 24 hours. Automatically filters out bench marketing and non-USA roles.
- **Data Extraction**: Parses raw post text to extract recruiter names, emails, job roles, and descriptions.
- **AI Resume Customization**: Uses Gemini 1.5 Flash to rewrite your professional summary, reorder skills, and improve bullet points based on the specific job description, without fabricating any information.
- **Truthfulness Validation**: Ensures the AI doesn't invent experience, metrics, or certifications that aren't in your original resume.
- **Personalized Emails**: Generates a concise, professional outreach email tailored to the job description and your matching skills.
- **Duplicate Prevention**: SQLite database prevents reaching out to the same recruiter for the same role multiple times.
- **Safety First**: Runs in `TEST_MODE` by default, sending all emails to a designated test address. Requires manual approval before sending any email. Limits daily sends to avoid spam filters.

## Prerequisites

- Python 3.11+
- Google Gemini API Key
- Gmail Account with an App Password (2FA enabled)
- A base resume in `.docx` format

## Setup Instructions

1. **Clone/Create the project directory**:
   Ensure you are in the project root directory.

2. **Set up Virtual Environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

4. **Configure Environment Variables**:
   Copy the example environment file and fill in your details.
   ```bash
   cp .env.example .env
   # Edit .env with your favorite editor
   ```

5. **Prepare Your Resume**:
   Generate the demo resume or place your own at the configured path (`resumes/demo_resume.docx`).
   ```bash
   python3 create_demo_resume.py
   ```

## Usage

Run the main interactive CLI:
```bash
python3 main.py
```

### Typical Workflow

1. **Setup LinkedIn Session (Option 1)**: This will open a visible browser window. Log into LinkedIn manually and complete any CAPTCHA/2FA. Once you see the feed, go back to the terminal and press ENTER to save the session to `session.json`.
2. **Run Searches (Options 3-7)**: Search for specific roles or run all searches. The system will find posts, filter them, and save valid ones to the database.
3. **Process Outreach (Option 10)**: The system will go through pending jobs. For each job, it will:
   - AI-customize your resume based on the job description.
   - Generate a personalized email.
   - Display a preview of the recruiter info, email, and customized resume path.
   - Wait for your approval (`y/n`).
   - If approved, send the email (to your test address if `TEST_MODE=true`, or the real recruiter if `false`).
4. **View Results / Export (Options 8-9)**: See what jobs have been collected or export them to CSV.

## Project Structure

- `main.py`: The main CLI application.
- `config.py`: Configuration and environment variables.
- `app/linkedin/`: Playwright automation, scraping, filtering, and parsing.
- `app/resume/`: DOCX extraction, AI customization, and truthfulness validation.
- `app/ai/`: Gemini API integration.
- `app/email/`: Email generation and SMTP sending.
- `app/services/`: Pipeline orchestration and deduplication logic.
- `app/database.py`: SQLite persistence layer.
- `tests/`: Comprehensive pytest suite.

## Running Tests

To run the complete test suite:
```bash
python3 -m pytest
```
