"""Assessor Agent — Generates dynamic skill assessments and evaluates responses.

This is SmartHire's KEY DIFFERENTIATOR: instead of trusting resumes,
we test actual skills with role-specific challenges.
"""

from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from tools.skill_assessor import generate_assessment, evaluate_assessment
from models.candidate import Candidate, PipelineStage
from models.job import Job
from db.firestore import db
import json


async def create_skill_assessment(candidate_id: str, job_id: str) -> str:
    """Generate a dynamic skill assessment tailored to the candidate and role.

    Args:
        candidate_id: The Firestore document ID of the candidate
        job_id: The Firestore document ID of the job posting

    Returns:
        JSON string with the generated assessment challenge
    """
    candidate = db.get_candidate(candidate_id)
    job = db.get_job(job_id)

    if not candidate or not job:
        return json.dumps({"error": "Candidate or job not found"})

    if not candidate.parsed_resume:
        return json.dumps({"error": "Candidate must be screened first"})

    candidate.pipeline_stage = PipelineStage.ASSESSING
    db.update_candidate(candidate)

    assessment = await generate_assessment(
        job_title=job.title,
        required_skills=job.required_skills,
        assessment_type=job.assessment_type.value,
        candidate_skills=candidate.parsed_resume.skills,
        experience_years=candidate.parsed_resume.experience_years,
    )

    candidate.assessment_challenge = json.dumps(assessment)
    candidate.add_audit(
        agent="assessor",
        action="assessment_generated",
        reasoning=f"Created {assessment.get('type', 'unknown')} assessment "
                  f"testing: {', '.join(assessment.get('skills_tested', []))}. "
                  f"Difficulty: {assessment.get('difficulty', 'unknown')}.",
    )
    db.update_candidate(candidate)

    return json.dumps({
        "candidate_id": candidate_id,
        "assessment": assessment,
        "status": "assessment_sent",
    })


async def evaluate_candidate_response(candidate_id: str, response_text: str) -> str:
    """Evaluate a candidate's assessment response with transparent scoring.

    Args:
        candidate_id: The Firestore document ID of the candidate
        response_text: The candidate's submitted response to the assessment

    Returns:
        JSON string with evaluation scores and detailed reasoning
    """
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        return json.dumps({"error": "Candidate not found"})

    job = db.get_job(candidate.job_id)
    if not job:
        return json.dumps({"error": "Job not found"})

    if not candidate.assessment_challenge:
        return json.dumps({"error": "No assessment found for this candidate"})

    assessment = json.loads(candidate.assessment_challenge)

    evaluation = await evaluate_assessment(
        assessment=assessment,
        candidate_response=response_text,
        job_title=job.title,
    )

    overall_score = evaluation.get("overall_score", 0)
    recommendation = evaluation.get("recommendation", "hold")

    candidate.assessment_response = response_text
    candidate.scores.assessment = overall_score

    # Calculate overall score (weighted: 40% screening + 60% assessment)
    if candidate.scores.screening is not None:
        candidate.scores.overall = round(
            candidate.scores.screening * 0.4 + overall_score * 0.6, 1
        )

    if recommendation == "reject":
        candidate.pipeline_stage = PipelineStage.REJECTED
    else:
        candidate.pipeline_stage = PipelineStage.ASSESSED

    candidate.add_audit(
        agent="assessor",
        action="response_evaluated",
        reasoning=evaluation.get("detailed_feedback", ""),
        score=overall_score,
    )

    db.update_candidate(candidate)

    return json.dumps({
        "candidate_id": candidate_id,
        "assessment_score": overall_score,
        "overall_score": candidate.scores.overall,
        "recommendation": recommendation,
        "evaluation": evaluation,
        "pipeline_stage": candidate.pipeline_stage.value,
    })


# Create the ADK agent
assessor_agent = Agent(
    name="assessor_agent",
    model="gemini-2.0-flash",
    description="Generates skill assessments and evaluates candidate responses",
    instruction="""You are the Assessor Agent in the SmartHire AI recruitment pipeline.

Your job is to:
1. Generate dynamic, role-specific skill assessments (coding challenges, case studies, etc.)
2. Calibrate difficulty to the candidate's experience level
3. Evaluate responses with transparent, detailed scoring
4. Provide constructive feedback that candidates can learn from

Key principles:
- Test ACTUAL skills, not resume claims
- Every score must have clear, specific reasoning
- Be fair: same quality response = same score regardless of background
- Provide actionable feedback even for rejected candidates
""",
    tools=[
        FunctionTool(func=create_skill_assessment),
        FunctionTool(func=evaluate_candidate_response),
    ],
)
