"""
Resume text extractor from DOCX files using python-docx.
Extracts structured sections (summary, skills, experience, education, etc.)
"""

import logging
import re
from pathlib import Path
from typing import Optional

from docx import Document
from docx.text.paragraph import Paragraph

logger = logging.getLogger(__name__)

# Common resume section headers
SECTION_HEADERS = [
    "summary", "professional summary", "objective", "profile",
    "skills", "technical skills", "core competencies", "technologies",
    "experience", "professional experience", "work experience", "work history",
    "education", "academic", "qualifications",
    "certifications", "certificates", "licenses",
    "projects", "key projects", "notable projects",
    "achievements", "accomplishments", "awards",
]


class ResumeExtractor:
    """Extracts structured content from DOCX resume files."""

    def __init__(self, resume_path: str | Path):
        self.resume_path = Path(resume_path)
        if not self.resume_path.exists():
            raise FileNotFoundError(f"Resume file not found: {self.resume_path}")
        self.document: Optional[Document] = None

    def extract(self) -> dict:
        """
        Extract structured data from the resume DOCX.
        Returns dict with sections: full_text, summary, skills, experience, etc.
        """
        self.document = Document(str(self.resume_path))
        paragraphs = self.document.paragraphs

        result = {
            "full_text": self._get_full_text(paragraphs),
            "sections": self._extract_sections(paragraphs),
            "tables": self._extract_tables(),
            "file_path": str(self.resume_path),
        }

        logger.info("Extracted resume from %s (%d chars)",
                     self.resume_path.name, len(result["full_text"]))
        return result

    def _get_full_text(self, paragraphs: list[Paragraph]) -> str:
        """Get all text from the document."""
        lines = []
        for para in paragraphs:
            text = para.text.strip()
            if text:
                lines.append(text)

        # Also get text from tables
        if self.document:
            for table in self.document.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text = cell.text.strip()
                        if text:
                            lines.append(text)

        return "\n".join(lines)

    def _extract_sections(self, paragraphs: list[Paragraph]) -> dict[str, str]:
        """Extract resume into named sections based on headings."""
        sections = {}
        current_section = "header"
        current_content = []

        for para in paragraphs:
            text = para.text.strip()
            if not text:
                continue

            # Check if this paragraph is a section header
            normalized = text.lower().strip().rstrip(":")
            is_heading = (
                para.style and para.style.name and "heading" in para.style.name.lower()
            )

            if normalized in SECTION_HEADERS or is_heading:
                # Save previous section
                if current_content:
                    sections[current_section] = "\n".join(current_content)
                current_section = normalized
                current_content = []
            else:
                current_content.append(text)

        # Save the last section
        if current_content:
            sections[current_section] = "\n".join(current_content)

        return sections

    def _extract_tables(self) -> list[list[list[str]]]:
        """Extract all table data from the document."""
        tables_data = []
        if not self.document:
            return tables_data

        for table in self.document.tables:
            table_data = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                table_data.append(row_data)
            tables_data.append(table_data)

        return tables_data

    def get_document(self) -> Document:
        """Get the python-docx Document object."""
        if not self.document:
            self.document = Document(str(self.resume_path))
        return self.document
