"""
Tests for the resume extractor and validator modules.
"""

import sys
from pathlib import Path

import pytest
from docx import Document

sys.path.insert(0, str(Path(__file__).parent.parent))
from app.resume.extractor import ResumeExtractor
from app.resume.validator import ResumeValidator


@pytest.fixture
def sample_resume(tmp_path):
    """Create a sample DOCX resume for testing."""
    doc = Document()
    doc.add_heading("John Smith", level=0)
    doc.add_paragraph("john@email.com | (555) 123-4567")

    doc.add_heading("Professional Summary", level=1)
    doc.add_paragraph(
        "Software Engineer with 8 years of experience in Java and Python development."
    )

    doc.add_heading("Technical Skills", level=1)
    doc.add_paragraph("Java, Python, SQL, Spring Boot, AWS, Docker, Kubernetes")

    doc.add_heading("Experience", level=1)
    doc.add_paragraph("Senior Java Developer")
    doc.add_paragraph("ABC Corp, Dallas, TX | 2021 – Present")
    doc.add_paragraph("Built REST APIs serving 10K daily requests")
    doc.add_paragraph("Led migration to microservices architecture")

    doc.add_heading("Education", level=1)
    doc.add_paragraph("MS Computer Science, University of Texas, 2016")

    doc.add_heading("Certifications", level=1)
    doc.add_paragraph("AWS Certified Solutions Architect")

    resume_path = tmp_path / "test_resume.docx"
    doc.save(str(resume_path))
    return resume_path


class TestResumeExtractor:
    """Tests for ResumeExtractor class."""

    def test_extract_full_text(self, sample_resume):
        """Should extract all text from the resume."""
        extractor = ResumeExtractor(sample_resume)
        result = extractor.extract()
        assert "John Smith" in result["full_text"]
        assert "Java" in result["full_text"]
        assert "AWS" in result["full_text"]

    def test_extract_sections(self, sample_resume):
        """Should identify resume sections."""
        extractor = ResumeExtractor(sample_resume)
        result = extractor.extract()
        sections = result["sections"]
        # Check that at least some sections were identified
        assert len(sections) > 0

    def test_file_not_found(self, tmp_path):
        """Should raise FileNotFoundError for missing file."""
        with pytest.raises(FileNotFoundError):
            ResumeExtractor(tmp_path / "nonexistent.docx")

    def test_file_path_stored(self, sample_resume):
        """Should store the file path in result."""
        extractor = ResumeExtractor(sample_resume)
        result = extractor.extract()
        assert result["file_path"] == str(sample_resume)


class TestResumeValidator:
    """Tests for ResumeValidator class."""

    @pytest.fixture
    def validator(self):
        """Create a validator with sample resume text."""
        resume_text = (
            "Software Engineer with 8 years of experience in Java and Python. "
            "Skills: Java, Python, SQL, Spring Boot, AWS, Docker. "
            "Senior Java Developer at ABC Corp. "
            "Built REST APIs serving 10K daily requests. "
            "AWS Certified Solutions Architect."
        )
        return ResumeValidator(resume_text)

    def test_valid_summary(self, validator):
        """Summary using existing info should pass validation."""
        summary = (
            "Experienced Software Engineer with 8 years in Java and Python, "
            "skilled in building REST APIs and cloud-native applications with AWS."
        )
        is_valid, issues = validator.validate_summary(summary)
        assert is_valid is True
        assert len(issues) == 0

    def test_fabricated_years(self, validator):
        """Summary with fabricated years should be flagged."""
        summary = "Software Engineer with 15 years of experience in Java."
        is_valid, issues = validator.validate_summary(summary)
        assert is_valid is False
        assert any("years" in i.lower() for i in issues)

    def test_valid_skills(self, validator):
        """Existing skills should pass validation."""
        skills = ["Java", "Python", "SQL", "Spring Boot"]
        is_valid, fabricated = validator.validate_skills(skills)
        assert is_valid is True

    def test_fabricated_skills(self, validator):
        """Skills not in original should be flagged."""
        skills = ["Java", "Python", "Blockchain", "Solidity"]
        is_valid, fabricated = validator.validate_skills(skills)
        assert is_valid is False
        assert len(fabricated) > 0

    def test_valid_bullet_improvement(self, validator):
        """Bullet using existing facts should pass."""
        original = "Built REST APIs serving 10K daily requests"
        improved = "Architected and deployed REST APIs handling 10K daily requests with high availability"
        is_valid, issues = validator.validate_bullet(original, improved)
        assert is_valid is True

    def test_fabricated_bullet_metric(self, validator):
        """Bullet with fabricated metrics should be flagged."""
        original = "Built REST APIs serving 10K daily requests"
        improved = "Built REST APIs serving 500K daily requests, reducing latency by 95%"
        is_valid, issues = validator.validate_bullet(original, improved)
        assert is_valid is False

    def test_full_validation_valid(self, validator):
        """Full validation with valid suggestions should pass."""
        suggestions = {
            "summary": "Experienced engineer with 8 years in Java development.",
            "skills_order": ["Java", "Python", "SQL"],
            "bullet_improvements": {},
        }
        is_valid, issues = validator.full_validation(suggestions)
        assert is_valid is True

    def test_full_validation_empty(self, validator):
        """Empty suggestions should pass validation."""
        suggestions = {"summary": "", "skills_order": [], "bullet_improvements": {}}
        is_valid, issues = validator.full_validation(suggestions)
        assert is_valid is True
