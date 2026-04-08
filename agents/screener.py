"""Screener Agent — Parses resumes and performs initial candidate screening.

Uses the resume_parser MCP tool to extract structured data from resumes,
detect inconsistencies, and score initial candidate-job fit.
"""

from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from tools.resume_parser import parse_resume, score_candidate_fit
from models.candidate import Candidate, ParsedResume, Education, PipelineStage
from models.job import Job
from db.firestore import db
import json


async def screen_candidate(candidate_id: str, job_id: str) -> str:
    """Screen a candidate by parsing their resume and scoring job fit.

    Args:
        candidate_id: The Firestore document ID of the candidate
        job_id: The Firestore document ID of the job posting

    Returns:
        JSON string with screening results including score and reasoning
    """
    candidate = db.get_candidate(candidate_id)
    job = db.get_job(job_id)

    if not candidate or not job:
        return json.dumps({"error": "Candidate or job not found"})

    # Step 1: Parse resume
    candidate.pipeline_stage = PipelineStage.SCREENING
    db.update_candidate(candidate)

    parsed = await parse_resume(candidate.resume_text)

    candidate.parsed_resume = ParsedResume(
        skills=parsed.get("skills", []),
        experience_years=parsed.get("experience_years", 0),
        education=[Education(**edu) for edu in parsed.get("education", [])],
        summary=parsed.get("summary", ""),
        inconsistencies=parsed.get("inconsistencies", []),
        raw_text=candidate.resume_text,
    )
    candidate.name = parsed.get("name", candidate.name)
    candidate.email = parsed.get("email", candidate.email)

    candidate.add_audit(
        agent="screener",
        action="resume_parsed",
        reasoning=f"Extracted {len(candidate.parsed_resume.skills)} skills, "
                  f"{candidate.parsed_resume.experience_years} years experience. "
                  f"Found {len(candidate.parsed_resume.inconsistencies)} inconsistencies.",
    )

    # Step 2: Score fit
    job_requirements = {
        "title": job.title,
        "required_skills": job.required_skills,
        "nice_to_have": job.nice_to_have,
        "experience_min": job.experience_min,
        "experience_max": job.experience_max,
    }

    fit_result = await score_candidate_fit(parsed, job_requirements)

    overall_score = fit_result.get("overall_fit", {}).get("score", 0)
    recommendation = fit_result.get("recommendation", "hold")

    candidate.scores.screening = overall_score

    if recommendation == "reject":
        candidate.pipeline_stage = PipelineStage.REJECTED
    else:
        candidate.pipeline_stage = PipelineStage.SCREENED

    candidate.add_audit(
        agent="screener",
        action="fit_scored",
        reasoning=fit_result.get("overall_fit", {}).get("reasoning", ""),
        score=overall_score,
    )

    db.update_candidate(candidate)

    return json.dumps({
        "candidate_id": candidate_id,
        "screening_score": overall_score,
        "recommendation": recommendation,
        "parsed_skills": candidate.parsed_resume.skills,
        "inconsistencies": candidate.parsed_resume.inconsistencies,
        "missing_skills": fit_result.get("missing_skills", []),
        "strengths": fit_result.get("strengths", []),
        "pipeline_stage": candidate.pipeline_stage.value,
    })


# Create the ADK agent
screener_agent = Agent(
    name="screener_agent",
    model="gemini-2.0-flash",
    description="Screens candidates by parsing resumes and scoring job fit",
    instruction="""You are the Screener Agent in the SmartHire AI recruitment pipeline.

Your job is to:
1. Parse candidate resumes to extract structured data (skills, experience, education)
2. Detect resume inconsistencies (exaggerated claims, timeline mismatches)
3. Score how well the candidate fits the job requirements
4. Provide transparent reasoning for every scoring decision

Use the screen_candidate tool with the candidate_id and job_id provided.
Always be thorough in inconsistency detection — this builds trust in the system.
""",
    tools=[FunctionTool(func=screen_candidate)],
)
