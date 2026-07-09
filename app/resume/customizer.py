"""
Resume customizer.
Uses Gemini AI to tailor a resume to a specific JD while preserving truthfulness.
Creates a new DOCX file with customizations applied.
"""

import copy
import logging
import re
from pathlib import Path
from typing import Optional

from docx import Document

logger = logging.getLogger(__name__)


class ResumeCustomizer:
    """Customizes a DOCX resume based on AI-generated suggestions."""

    def __init__(self, original_resume_path: str | Path, output_dir: str | Path):
        self.original_path = Path(original_resume_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def apply_customization(
        self,
        ai_suggestions: dict,
        job_role: str,
        recruiter_name: str,
    ) -> Path:
        """
        Apply AI-generated customizations to the resume.
        Creates a new DOCX file. Never modifies the original.

        ai_suggestions should contain:
          - summary: rewritten professional summary
          - skills_order: list of skills in priority order
          - bullet_improvements: dict of {original: improved} bullet points

        Returns path to the customized resume file.
        """
        # Load original document
        doc = Document(str(self.original_path))

        # Apply summary rewrite
        if ai_suggestions.get("summary"):
            self._apply_summary(doc, ai_suggestions["summary"])

        # Apply skill reordering
        if ai_suggestions.get("skills_order"):
            self._apply_skill_reorder(doc, ai_suggestions["skills_order"])

        # Apply bullet point improvements
        if ai_suggestions.get("bullet_improvements"):
            self._apply_bullet_improvements(doc, ai_suggestions["bullet_improvements"])

        # Generate output filename
        safe_role = re.sub(r"[^a-zA-Z0-9]", "_", job_role)[:30]
        safe_name = re.sub(r"[^a-zA-Z0-9]", "_", recruiter_name)[:20]
        output_filename = f"resume_{safe_role}_{safe_name}.docx"
        output_path = self.output_dir / output_filename

        # Save customized resume
        doc.save(str(output_path))
        logger.info("Customized resume saved to: %s", output_path)
        return output_path

    def _apply_summary(self, doc: Document, new_summary: str):
        """Replace the professional summary section in the document."""
        summary_headers = [
            "summary", "professional summary", "objective",
            "profile", "about", "career summary",
        ]
        found_section = False

        for i, para in enumerate(doc.paragraphs):
            text_lower = para.text.strip().lower().rstrip(":")
            if text_lower in summary_headers:
                found_section = True
                continue

            if found_section:
                # This is the summary content paragraph
                # Preserve formatting but replace text
                if para.runs:
                    # Keep the formatting of the first run
                    first_run = para.runs[0]
                    # Clear all runs
                    for run in para.runs:
                        run.text = ""
                    # Set new text on first run
                    first_run.text = new_summary
                else:
                    para.text = new_summary
                logger.debug("Summary updated")
                break

    def _apply_skill_reorder(self, doc: Document, skills_order: list[str]):
        """Reorder skills to match the prioritized list."""
        skill_headers = ["skills", "technical skills", "core competencies", "technologies"]

        for i, para in enumerate(doc.paragraphs):
            text_lower = para.text.strip().lower().rstrip(":")
            if text_lower in skill_headers:
                # Look at the next paragraph(s) for skill content
                for j in range(i + 1, min(i + 5, len(doc.paragraphs))):
                    next_para = doc.paragraphs[j]
                    if next_para.text.strip():
                        # Check if this looks like a skills list
                        original_text = next_para.text.strip()
                        if any(sep in original_text for sep in [",", "|", "•", "·"]):
                            # Reorder using AI suggestions
                            new_text = ", ".join(skills_order)
                            if next_para.runs:
                                for run in next_para.runs:
                                    run.text = ""
                                next_para.runs[0].text = new_text
                            else:
                                next_para.text = new_text
                            logger.debug("Skills reordered")
                            return

    def _apply_bullet_improvements(self, doc: Document, improvements: dict[str, str]):
        """Apply improved bullet point text while preserving formatting."""
        for para in doc.paragraphs:
            original_text = para.text.strip()
            if original_text in improvements:
                new_text = improvements[original_text]
                if para.runs:
                    for run in para.runs:
                        run.text = ""
                    para.runs[0].text = new_text
                else:
                    para.text = new_text
                logger.debug("Bullet improved: %s -> %s", original_text[:50], new_text[:50])
