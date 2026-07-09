"""
Resume truthfulness validator.
Ensures AI customizations don't fabricate information.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)


class ResumeValidator:
    """Validates that customized resume content is truthful relative to the original."""

    def __init__(self, original_resume_text: str):
        self.original_text = original_resume_text.lower()
        self.original_words = set(re.findall(r'\b\w+\b', self.original_text))

    def validate_summary(self, new_summary: str) -> tuple[bool, list[str]]:
        """
        Validate that a rewritten summary doesn't introduce fabricated information.
        Returns (is_valid, list_of_issues).
        """
        issues = []
        summary_lower = new_summary.lower()

        # Check for potentially fabricated years of experience
        year_claims = re.findall(r'(\d+)\+?\s*years?\s*(?:of\s+)?experience', summary_lower)
        original_years = re.findall(r'(\d+)\+?\s*years?\s*(?:of\s+)?experience', self.original_text)

        for claimed in year_claims:
            if claimed not in original_years:
                # Check if similar
                original_nums = [int(y) for y in original_years]
                if int(claimed) not in original_nums and not any(
                    abs(int(claimed) - n) <= 1 for n in original_nums
                ):
                    issues.append(f"Years of experience '{claimed}' not found in original resume")

        # Check for fabricated company names (proper nouns not in original)
        new_proper_nouns = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', new_summary)
        for noun in new_proper_nouns:
            if noun.lower() not in self.original_text and len(noun) > 3:
                # Could be a company name - flag if suspicious
                if any(word in noun.lower() for word in [
                    "inc", "corp", "ltd", "llc", "solutions", "technologies",
                    "systems", "consulting", "group", "labs",
                ]):
                    issues.append(f"Potentially fabricated company: '{noun}'")

        # Check for fabricated certifications
        cert_patterns = [
            r'certified\s+\w+',
            r'aws\s+certified',
            r'pmp',
            r'csp',
            r'csm',
        ]
        for pattern in cert_patterns:
            if re.search(pattern, summary_lower) and not re.search(pattern, self.original_text):
                issues.append(f"Certification mentioned but not in original: '{pattern}'")

        is_valid = len(issues) == 0
        if not is_valid:
            logger.warning("Summary validation issues: %s", issues)
        return is_valid, issues

    def validate_skills(self, skills: list[str]) -> tuple[bool, list[str]]:
        """
        Validate that skill list only contains skills from the original resume.
        Returns (is_valid, list_of_fabricated_skills).
        """
        fabricated = []
        for skill in skills:
            skill_lower = skill.lower().strip()
            # Check if skill or its key words are in original
            skill_words = set(re.findall(r'\b\w+\b', skill_lower))
            overlap = skill_words & self.original_words
            # If less than half the words match, it might be fabricated
            if len(overlap) < len(skill_words) * 0.5 and skill_lower not in self.original_text:
                fabricated.append(skill)

        is_valid = len(fabricated) == 0
        if not is_valid:
            logger.warning("Potentially fabricated skills: %s", fabricated)
        return is_valid, fabricated

    def validate_bullet(self, original_bullet: str, improved_bullet: str) -> tuple[bool, list[str]]:
        """
        Validate that an improved bullet point doesn't fabricate achievements.
        Returns (is_valid, list_of_issues).
        """
        issues = []
        improved_lower = improved_bullet.lower()

        # Check for fabricated metrics/numbers
        improved_numbers = re.findall(r'\d+(?:\.\d+)?[%$]?', improved_bullet)
        original_numbers = re.findall(r'\d+(?:\.\d+)?[%$]?', original_bullet)

        for num in improved_numbers:
            if num not in original_numbers and num not in self.original_text.lower():
                # Allow small common numbers like percentages
                try:
                    if float(num.rstrip("%$")) > 10:
                        issues.append(f"Fabricated metric: '{num}'")
                except ValueError:
                    pass

        # Check for fabricated tool/technology names
        tech_pattern = r'\b(?:AWS|Azure|GCP|Kubernetes|Docker|Jenkins|Terraform|Kafka|Spark)\b'
        improved_techs = set(re.findall(tech_pattern, improved_bullet, re.IGNORECASE))
        original_techs = set(re.findall(tech_pattern, original_bullet + " " + self.original_text, re.IGNORECASE))

        fabricated_techs = improved_techs - {t.lower() for t in original_techs}
        if fabricated_techs:
            issues.append(f"Fabricated technologies: {fabricated_techs}")

        is_valid = len(issues) == 0
        return is_valid, issues

    def full_validation(self, ai_suggestions: dict) -> tuple[bool, list[str]]:
        """Run full validation on all AI suggestions."""
        all_issues = []

        if ai_suggestions.get("summary"):
            valid, issues = self.validate_summary(ai_suggestions["summary"])
            all_issues.extend(issues)

        if ai_suggestions.get("skills_order"):
            valid, fabricated = self.validate_skills(ai_suggestions["skills_order"])
            all_issues.extend([f"Fabricated skill: {s}" for s in fabricated])

        if ai_suggestions.get("bullet_improvements"):
            for orig, improved in ai_suggestions["bullet_improvements"].items():
                valid, issues = self.validate_bullet(orig, improved)
                all_issues.extend(issues)

        is_valid = len(all_issues) == 0
        if is_valid:
            logger.info("✅ Resume customization passed validation")
        else:
            logger.warning("⚠️ Validation issues found: %d", len(all_issues))

        return is_valid, all_issues
