"""MCP Tool: Skill Assessor — Generates dynamic skill challenges and evaluates responses."""

from google import genai
from google.genai import types
from config.settings import settings
import json

client = genai.Client(api_key=settings.GOOGLE_API_KEY)


async def generate_assessment(
    job_title: str,
    required_skills: list[str],
    assessment_type: str,
    candidate_skills: list[str],
    experience_years: float,
) -> dict:
    """Generate a dynamic, role-specific skill assessment.

    This is the KEY DIFFERENTIATOR — instead of relying on resumes,
    we test actual skills with tailored challenges.
    """
    prompt = f"""You are a senior technical interviewer creating a skill assessment.

Job: {job_title}
Required Skills: {', '.join(required_skills)}
Assessment Type: {assessment_type}
Candidate's Claimed Skills: {', '.join(candidate_skills)}
Candidate's Experience: {experience_years} years

Create a skill assessment that:
1. Tests the MOST CRITICAL skills for this role
2. Is calibrated to the candidate's experience level
3. Can be completed in 15-20 minutes
4. Has clear, objective evaluation criteria

For assessment type "{assessment_type}", generate:
- A clear problem statement
- Specific requirements/constraints
- Expected deliverable format
- Evaluation rubric (what constitutes 0-25, 25-50, 50-75, 75-100)

Return JSON:
{{
  "title": "Assessment title",
  "type": "{assessment_type}",
  "difficulty": "junior | mid | senior",
  "time_limit_minutes": 20,
  "problem_statement": "Detailed problem description...",
  "requirements": ["req1", "req2", ...],
  "skills_tested": ["skill1", "skill2", ...],
  "evaluation_rubric": {{
    "excellent_75_100": "Criteria for excellent...",
    "good_50_75": "Criteria for good...",
    "fair_25_50": "Criteria for fair...",
    "poor_0_25": "Criteria for poor..."
  }},
  "sample_excellent_answer_hints": "Brief hints on what a top answer includes"
}}"""

    response = client.models.generate_content(
        model=settings.GOOGLE_GENAI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,  # some creativity in challenge design
        ),
    )

    return json.loads(response.text)


async def evaluate_assessment(
    assessment: dict,
    candidate_response: str,
    job_title: str,
) -> dict:
    """Evaluate a candidate's assessment response with transparent scoring.

    Every score comes with detailed reasoning — the candidate can see WHY.
    """
    prompt = f"""You are a senior technical evaluator. Score this assessment response.

Job: {job_title}

Assessment Given:
{json.dumps(assessment, indent=2)}

Candidate's Response:
---
{candidate_response}
---

Evaluate the response using the rubric provided in the assessment. Be fair and thorough.

IMPORTANT: Your evaluation must be TRANSPARENT — every score needs clear reasoning
that could be shown directly to the candidate. No vague statements.

Return JSON:
{{
  "overall_score": N,  // 0-100
  "skills_evaluation": [
    {{
      "skill": "skill name",
      "score": N,
      "reasoning": "Specific reasoning with examples from their response..."
    }}
  ],
  "strengths": ["What they did well - be specific"],
  "areas_for_improvement": ["What could be better - be constructive"],
  "rubric_level": "excellent | good | fair | poor",
  "detailed_feedback": "2-3 sentences of overall feedback for the candidate",
  "recommendation": "advance | hold | reject"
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
