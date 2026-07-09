"""
Gemini AI provider for resume customization and email generation.
Uses Google's Generative AI SDK.
"""

import json
import logging
import re
from typing import Optional

import google.generativeai as genai

logger = logging.getLogger(__name__)


class GeminiProvider:
    """Interface to Google Gemini API for resume customization and email generation."""

    def __init__(self, api_key: str, model_name: str = "gemini-1.5-flash"):
        if not api_key:
            raise ValueError("Gemini API key is required")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        logger.info("Gemini provider initialized with model: %s", model_name)

    def customize_resume(self, resume_text: str, job_description: str, role: str) -> dict:
        """
        Generate resume customization suggestions based on JD.
        Returns dict with: summary, skills_order, bullet_improvements.

        CRITICAL: The AI is instructed NOT to fabricate any information.
        """
        prompt = f"""You are a professional resume customizer. Analyze the resume and job description below.

STRICT RULES:
1. You MUST NOT invent or fabricate any employers, job titles, projects, education, certifications, skills, achievements, or years of experience.
2. You can ONLY rewrite the professional summary to better highlight EXISTING skills relevant to the JD.
3. You can ONLY reorder EXISTING skills to prioritize those matching the JD.
4. You can ONLY improve wording of EXISTING experience bullet points to better align with the JD - using ONLY facts already present.
5. If a skill in the JD is not in the resume, DO NOT add it.

JOB ROLE: {role}

JOB DESCRIPTION:
{job_description}

RESUME:
{resume_text}

Respond with a JSON object (no markdown code fences) with these keys:
{{
    "summary": "Rewritten professional summary highlighting relevant existing skills",
    "skills_order": ["skill1", "skill2", ...],
    "bullet_improvements": {{
        "original bullet text exactly": "improved version using only existing facts"
    }}
}}

Only include bullet_improvements for bullets that can meaningfully be improved. Keep the same factual content.
Return valid JSON only, no explanation text.
"""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            # Clean up response - remove markdown code fences if present
            text = re.sub(r'^```(?:json)?\s*', '', text)
            text = re.sub(r'\s*```$', '', text)

            result = json.loads(text)

            # Validate structure
            if not isinstance(result, dict):
                raise ValueError("Response is not a dictionary")

            result.setdefault("summary", "")
            result.setdefault("skills_order", [])
            result.setdefault("bullet_improvements", {})

            logger.info("Resume customization generated successfully")
            return result

        except json.JSONDecodeError as e:
            logger.error("Failed to parse Gemini response as JSON: %s", e)
            logger.debug("Raw response: %s", text[:500] if text else "empty")
            return {"summary": "", "skills_order": [], "bullet_improvements": {}}
        except Exception as e:
            logger.error("Gemini API error during resume customization: %s", e)
            return {"summary": "", "skills_order": [], "bullet_improvements": {}}

    def generate_email(
        self,
        job_description: str,
        role: str,
        recruiter_name: str,
        resume_text: str,
    ) -> dict:
        """
        Generate a personalized professional outreach email.
        Returns dict with: subject, body.
        """
        prompt = f"""Write a short, professional outreach email for a job application.

RULES:
1. Keep it concise (under 150 words for the body).
2. Reference specific skills from the resume that match the JD.
3. Do NOT fabricate or exaggerate any qualifications.
4. Be professional but personable.
5. Mention that a tailored resume is attached.
6. Do NOT include placeholders like [Your Name] - just end with professional closing.

RECRUITER NAME: {recruiter_name}
JOB ROLE: {role}

JOB DESCRIPTION (abbreviated):
{job_description[:1500]}

CANDIDATE'S KEY SKILLS (from resume):
{resume_text[:1000]}

Respond with a JSON object (no markdown code fences):
{{
    "subject": "email subject line",
    "body": "full email body text"
}}

Return valid JSON only.
"""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            # Clean up
            text = re.sub(r'^```(?:json)?\s*', '', text)
            text = re.sub(r'\s*```$', '', text)

            result = json.loads(text)

            if not isinstance(result, dict):
                raise ValueError("Response is not a dictionary")

            result.setdefault("subject", f"Application for {role}")
            result.setdefault("body", "")

            logger.info("Email generated for role: %s", role)
            return result

        except json.JSONDecodeError as e:
            logger.error("Failed to parse email response: %s", e)
            # Provide a basic fallback
            return {
                "subject": f"Application for {role} - C2C",
                "body": f"Dear {recruiter_name},\n\nI am interested in the {role} position. Please find my resume attached.\n\nBest regards",
            }
        except Exception as e:
            logger.error("Gemini API error during email generation: %s", e)
            return {
                "subject": f"Application for {role} - C2C",
                "body": f"Dear {recruiter_name},\n\nI am interested in the {role} position. Please find my resume attached.\n\nBest regards",
            }
