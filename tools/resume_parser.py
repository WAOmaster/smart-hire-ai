"""MCP Tool: Resume Parser — Extracts structured data from resume text using Gemini."""

from google import genai
from google.genai import types
from config.settings import settings
import json


client = genai.Client(api_key=settings.GOOGLE_API_KEY)

RESUME_PARSE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "email": {"type": "string"},
        "phone": {"type": "string"},
        "skills": {"type": "array", "items": {"type": "string"}},
        "experience_years": {"type": "number"},
        "positions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "company": {"type": "string"},
                    "duration": {"type": "string"},
                    "highlights": {"type": "array", "items": {"type": "string"}}
                }
            }
        },
        "education": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "degree": {"type": "string"},
                    "field": {"type": "string"},
                    "university": {"type": "string"},
                    "year": {"type": "integer"}
                }
            }
        },
        "summary": {"type": "string"},
        "inconsistencies": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Any inconsistencies found (e.g. claimed years don't match graduation date, skill claims vs experience mismatch)"
        }
    },
    "required": ["name", "skills", "experience_years", "education", "summary", "inconsistencies"]
}


async def parse_resume(resume_text: str) -> dict:
    """Parse resume text into structured JSON using Gemini.

    This is the core MCP tool used by the Screener Agent.
    It extracts skills, experience, education and flags inconsistencies.
    """
    prompt = f"""You are an expert HR resume parser. Analyze this resume and extract structured data.

CRITICAL: Also check for inconsistencies such as:
- Claimed years of experience that don't match graduation dates
- Skills listed that seem inconsistent with job history
- Overlapping employment periods
- Exaggerated claims (e.g., "10 years Python" but graduated 2 years ago)

Resume:
---
{resume_text}
---

Return a JSON object matching the required schema. Be thorough with inconsistency detection."""

    response = client.models.generate_content(
        model=settings.GOOGLE_GENAI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=RESUME_PARSE_SCHEMA,
            temperature=0.1,
        ),
    )

    return json.loads(response.text)


async def score_candidate_fit(parsed_resume: dict, job_requirements: dict) -> dict:
    """Score how well a candidate fits a job based on parsed resume vs requirements.

    Returns a fit score (0-100) with detailed reasoning for transparency.
    """
    prompt = f"""You are an expert recruiter evaluating candidate-job fit.

Candidate Profile:
{json.dumps(parsed_resume, indent=2)}

Job Requirements:
{json.dumps(job_requirements, indent=2)}

Score the candidate on a 0-100 scale across these dimensions:
1. skills_match (0-100): How many required skills does the candidate have?
2. experience_match (0-100): Does their experience level match?
3. education_match (0-100): Is their education relevant?
4. overall_fit (0-100): Weighted average

For EACH dimension, provide clear reasoning that can be shown to the candidate (transparency).

Return JSON with this structure:
{{
  "skills_match": {{"score": N, "reasoning": "..."}},
  "experience_match": {{"score": N, "reasoning": "..."}},
  "education_match": {{"score": N, "reasoning": "..."}},
  "overall_fit": {{"score": N, "reasoning": "..."}},
  "recommendation": "advance | hold | reject",
  "missing_skills": ["skill1", "skill2"],
  "strengths": ["strength1", "strength2"]
}}"""

    response = client.models.generate_content(
        model=settings.GOOGLE_GENAI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )

    return json.loads(response.text)
