"""Coordinator Agent — Primary orchestrator for the SmartHire AI pipeline.

This is the central brain that coordinates all sub-agents in sequence:
Screener → Assessor → Bias Auditor → Scheduler → Communicator
"""

from google.adk.agents import Agent, SequentialAgent
from google.adk.tools import FunctionTool
from models.candidate import Candidate, PipelineStage
from models.job import Job
from db.firestore import db
from agents.screener import screener_agent
from agents.assessor import assessor_agent
from agents.bias_auditor import bias_auditor_agent
from agents.scheduler import scheduler_agent
from agents.communicator import communicator_agent
import json


async def run_full_pipeline(candidate_id: str, job_id: str) -> str:
    """Run the complete recruitment pipeline for a single candidate.

    Orchestrates: Screen → Assess → Bias Audit → Schedule → Communicate

    Args:
        candidate_id: The Firestore document ID of the candidate
        job_id: The Firestore document ID of the job posting

    Returns:
        JSON string with full pipeline results and audit trail
    """
    candidate = db.get_candidate(candidate_id)
    job = db.get_job(job_id)

    if not candidate or not job:
        return json.dumps({"error": "Candidate or job not found"})

    results = {"candidate_id": candidate_id, "job_id": job_id, "stages": {}}

    # ── Stage 1: Screening ────────────────────────────────────
    from agents.screener import screen_candidate
    screening_result = json.loads(await screen_candidate(candidate_id, job_id))
    results["stages"]["screening"] = screening_result

    if screening_result.get("recommendation") == "reject":
        # Send rejection email with feedback
        from agents.communicator import send_candidate_email
        email_result = json.loads(await send_candidate_email(
            candidate_id, "rejection",
            json.dumps({"reason": "Did not meet minimum screening criteria"})
        ))
        results["stages"]["communication"] = email_result
        results["final_status"] = "rejected_at_screening"
        return json.dumps(results)

    # ── Stage 2: Skill Assessment ─────────────────────────────
    from agents.assessor import create_skill_assessment
    assessment_result = json.loads(await create_skill_assessment(candidate_id, job_id))
    results["stages"]["assessment_generated"] = assessment_result

    # NOTE: In production, we'd wait for the candidate to submit their response.
    # For the demo, we simulate with an auto-evaluation.
    results["stages"]["assessment_status"] = "awaiting_candidate_response"

    # ── Stage 3: Bias Audit ───────────────────────────────────
    from agents.bias_auditor import audit_candidate_decision
    bias_result = json.loads(await audit_candidate_decision(candidate_id, job_id))
    results["stages"]["bias_audit"] = bias_result

    if not bias_result.get("passed", True):
        results["final_status"] = "held_for_bias_review"
        return json.dumps(results)

    # ── Stage 4: Schedule Interview ───────────────────────────
    from agents.scheduler import schedule_interview
    schedule_result = json.loads(await schedule_interview(candidate_id, job_id))
    results["stages"]["scheduling"] = schedule_result

    # ── Stage 5: Send Interview Invite ────────────────────────
    if schedule_result.get("status") == "scheduled":
        from agents.communicator import send_candidate_email
        email_result = json.loads(await send_candidate_email(
            candidate_id, "interview_invite",
            json.dumps({
                "interview_time": schedule_result.get("event", {}).get("start"),
                "meet_link": schedule_result.get("event", {}).get("meet_link"),
            })
        ))
        results["stages"]["communication"] = email_result

    # ── Final result ──────────────────────────────────────────
    candidate = db.get_candidate(candidate_id)  # refresh
    results["final_status"] = candidate.pipeline_stage.value
    results["final_scores"] = candidate.scores.model_dump()
    results["audit_trail"] = [a.model_dump() for a in candidate.audit_trail]

    return json.dumps(results)


async def run_batch_pipeline(job_id: str) -> str:
    """Run the pipeline for all uploaded candidates for a job.

    Args:
        job_id: The Firestore document ID of the job posting

    Returns:
        JSON string with batch results summary
    """
    candidates = db.list_candidates_for_job(job_id)
    if not candidates:
        return json.dumps({"error": "No candidates found for this job"})

    batch_results = []
    for candidate in candidates:
        if candidate.pipeline_stage == PipelineStage.UPLOADED:
            result = json.loads(await run_full_pipeline(candidate.id, job_id))
            batch_results.append({
                "candidate_id": candidate.id,
                "name": candidate.name,
                "final_status": result.get("final_status"),
                "scores": result.get("final_scores"),
            })

    # Run systemic bias audit after all candidates processed
    from agents.bias_auditor import audit_full_pipeline
    pipeline_audit = json.loads(await audit_full_pipeline(job_id))

    return json.dumps({
        "job_id": job_id,
        "total_processed": len(batch_results),
        "results": batch_results,
        "pipeline_bias_audit": pipeline_audit,
        "stats": db.get_pipeline_stats(job_id),
    })


# ── Coordinator Agent (ADK) ──────────────────────────────────

coordinator_agent = Agent(
    name="coordinator_agent",
    model="gemini-2.0-flash",
    description="Primary orchestrator that coordinates all SmartHire sub-agents",
    instruction="""You are the Coordinator Agent — the brain of SmartHire AI.

You orchestrate the full recruitment pipeline by coordinating sub-agents:
1. Screener Agent: Parses resumes and scores initial fit
2. Assessor Agent: Generates and evaluates skill assessments
3. Bias Auditor Agent: Checks every decision for fairness
4. Scheduler Agent: Books interviews via Google Calendar
5. Communicator Agent: Sends personalized emails via Gmail

Pipeline flow:
Upload → Screen → Assess → Bias Audit → Schedule → Notify

Decision rules:
- Screening score < 40: Reject with feedback email
- Screening score 40-60: Generate assessment, hold for review
- Screening score > 60: Generate assessment, continue pipeline
- Bias flags (medium/high): Hold for human review
- Assessment score > 50 + no bias flags: Schedule interview

Use run_full_pipeline for individual candidates or run_batch_pipeline for all candidates on a job.
""",
    tools=[
        FunctionTool(func=run_full_pipeline),
        FunctionTool(func=run_batch_pipeline),
    ],
)
