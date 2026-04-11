"""Coordinator Agent — Primary orchestrator for the SmartHire AI pipeline.

This is the central brain that coordinates all sub-agents in sequence:
Screener → Assessor → Bias Auditor → Scheduler → Communicator
"""

from google.adk.agents import Agent, SequentialAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools import FunctionTool
from google.genai import types as genai_types
from models.candidate import Candidate, PipelineStage
from models.job import Job
from db.firestore import db
from agents.screener import screener_agent
from agents.assessor import assessor_agent
from agents.bias_auditor import bias_auditor_agent
from agents.scheduler import scheduler_agent
from agents.communicator import communicator_agent
import json
import uuid

# ── Phase B Sequential Sub-Agent Chain ───────────────────────
# Bias Audit → Schedule → Communicate run in strict order as a real ADK SequentialAgent
phase_b_agent = SequentialAgent(
    name="phase_b_pipeline",
    description="Runs bias audit → schedule → communicate in strict order",
    sub_agents=[bias_auditor_agent, scheduler_agent, communicator_agent],
)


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


# ── ADK Runner Infrastructure ────────────────────────────────
# InMemorySessionService holds conversation context per-run.
# Firestore is the durable checkpoint — pipeline_stage survives restarts.

_session_service = InMemorySessionService()
_runner: "Runner | None" = None


def _get_runner() -> "Runner":
    """Lazily create the ADK Runner after coordinator_agent is defined."""
    global _runner
    if _runner is None:
        _runner = Runner(
            agent=coordinator_agent,
            app_name="smarthire",
            session_service=_session_service,
        )
    return _runner


async def run_pipeline_phase_a(candidate_id: str, job_id: str) -> str:
    """Phase A: Screen candidate and generate assessment via ADK Runner.

    The coordinator LLM now makes routing decisions (reject vs advance).
    Returns immediately with status='awaiting_assessment' — pipeline pauses
    here until the candidate submits their response.

    Args:
        candidate_id: Firestore document ID of the candidate
        job_id: Firestore document ID of the job posting

    Returns:
        JSON string with screening result, generated assessment, and status
    """
    runner = _get_runner()
    session_id = f"phase_a_{candidate_id}_{uuid.uuid4().hex[:8]}"
    await _session_service.create_session(
        app_name="smarthire", user_id="system", session_id=session_id
    )

    prompt = (
        f"Run Phase A of the recruitment pipeline for candidate_id='{candidate_id}' "
        f"and job_id='{job_id}'. "
        "Phase A steps: "
        "(1) Call screen_candidate to parse the resume and score job fit. "
        "(2) If recommendation is 'reject', stop — do not proceed further. "
        "(3) If not rejected, call create_skill_assessment to generate the skill challenge. "
        "Do NOT call bias audit, scheduler, or communicator. "
        "Stop after the assessment is generated and summarize what was done."
    )

    final_response = ""
    async for event in runner.run_async(
        user_id="system",
        session_id=session_id,
        new_message=genai_types.Content(
            role="user", parts=[genai_types.Part(text=prompt)]
        ),
    ):
        if event.is_final_response():
            final_response = event.content.parts[0].text

    candidate = db.get_candidate(candidate_id)
    return json.dumps({
        "candidate_id": candidate_id,
        "job_id": job_id,
        "status": "awaiting_assessment",
        "pipeline_stage": candidate.pipeline_stage.value if candidate else "unknown",
        "screening_score": candidate.scores.screening if candidate else None,
        "agent_summary": final_response,
    })


async def run_pipeline_phase_b(candidate_id: str, job_id: str) -> str:
    """Phase B: Bias audit → Schedule → Communicate via ADK Runner.

    Triggered after candidate submits assessment response or after HR
    approves a bias-flagged candidate. The coordinator LLM runs the
    phase_b_agent sub-agent chain and reports actions taken.

    Args:
        candidate_id: Firestore document ID of the candidate
        job_id: Firestore document ID of the job posting

    Returns:
        JSON string with final pipeline status and scores
    """
    runner = _get_runner()
    session_id = f"phase_b_{candidate_id}_{uuid.uuid4().hex[:8]}"
    await _session_service.create_session(
        app_name="smarthire", user_id="system", session_id=session_id
    )

    candidate = db.get_candidate(candidate_id)
    current_stage = candidate.pipeline_stage.value if candidate else "assessed"

    prompt = (
        f"Run Phase B of the recruitment pipeline for candidate_id='{candidate_id}' "
        f"and job_id='{job_id}'. "
        f"The candidate is currently at stage: '{current_stage}'. "
        "Phase B steps: "
        "(1) Call audit_candidate_decision to check for bias. "
        "    If bias check fails (risk_level medium/high), stop and report held for review. "
        "(2) If bias check passes, call schedule_interview to book an interview slot. "
        "(3) If scheduling succeeds, call send_candidate_email with type 'interview_invite'. "
        "Return a complete summary of all actions taken and the final pipeline stage."
    )

    final_response = ""
    async for event in runner.run_async(
        user_id="system",
        session_id=session_id,
        new_message=genai_types.Content(
            role="user", parts=[genai_types.Part(text=prompt)]
        ),
    ):
        if event.is_final_response():
            final_response = event.content.parts[0].text

    candidate = db.get_candidate(candidate_id)
    return json.dumps({
        "candidate_id": candidate_id,
        "job_id": job_id,
        "final_status": candidate.pipeline_stage.value if candidate else "unknown",
        "final_scores": candidate.scores.model_dump() if candidate else {},
        "agent_summary": final_response,
    })


async def resume_pipeline(candidate_id: str) -> str:
    """Resume the pipeline from the candidate's current Firestore checkpoint.

    Reads pipeline_stage and routes to the correct phase:
    - ASSESSED or SCREENED → run Phase B (bias audit → schedule → communicate)
    - Any other stage → no-op, returns current state

    Used by:
    - Assessment submission endpoint (after evaluate_candidate_response sets ASSESSED)
    - Bias review approval endpoint (after approve_bias_review sets ASSESSED)

    Args:
        candidate_id: Firestore document ID of the candidate

    Returns:
        JSON string with resume result or no-op message
    """
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        return json.dumps({"error": "Candidate not found"})

    if candidate.pipeline_stage in (PipelineStage.ASSESSED, PipelineStage.SCREENED):
        return await run_pipeline_phase_b(candidate_id, candidate.job_id)

    return json.dumps({
        "candidate_id": candidate_id,
        "message": f"No resume action for stage '{candidate.pipeline_stage.value}'.",
        "pipeline_stage": candidate.pipeline_stage.value,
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
        FunctionTool(func=run_full_pipeline),       # keep — backward compat
        FunctionTool(func=run_batch_pipeline),      # keep — backward compat
        FunctionTool(func=run_pipeline_phase_a),    # new — Phase A via ADK Runner
        FunctionTool(func=run_pipeline_phase_b),    # new — Phase B via ADK Runner
        FunctionTool(func=resume_pipeline),         # new — resume from Firestore checkpoint
    ],
)
