"""
Email content generator.
Creates personalized professional emails for job outreach.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class EmailGenerator:
    """Generates outreach emails using AI or template fallback."""

    def __init__(self, ai_provider=None):
        self.ai_provider = ai_provider

    def generate(
        self,
        job_description: str,
        role: str,
        recruiter_name: str,
        resume_text: str,
    ) -> dict:
        """
        Generate a personalized email for a job post.
        Uses AI if available, otherwise uses template.
        Returns dict with: subject, body.
        """
        if self.ai_provider:
            try:
                result = self.ai_provider.generate_email(
                    job_description=job_description,
                    role=role,
                    recruiter_name=recruiter_name,
                    resume_text=resume_text,
                )
                if result.get("body"):
                    logger.info("AI-generated email for %s", role)
                    return result
            except Exception as e:
                logger.warning("AI email generation failed, using template: %s", e)

        # Fallback template
        return self._template_email(role, recruiter_name)

    def _template_email(self, role: str, recruiter_name: str) -> dict:
        """Generate a template-based email as fallback."""
        subject = f"Application for {role} - C2C"
        body = (
            f"Dear {recruiter_name},\n\n"
            f"I came across your posting for the {role} position and "
            f"I am very interested in this opportunity.\n\n"
            f"I have relevant experience that aligns well with the requirements. "
            f"Please find my tailored resume attached for your review.\n\n"
            f"I am available on C2C basis and can start immediately. "
            f"I would appreciate the opportunity to discuss this further.\n\n"
            f"Best regards"
        )
        return {"subject": subject, "body": body}
