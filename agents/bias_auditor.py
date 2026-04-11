"""Bias Auditor Agent — Proactive fairness monitoring for all pipeline decisions.

This is SmartHire's WOW FACTOR: every decision is audited for bias
before it's finalized, and systemic patterns are flagged in real-time.
"""

from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from tools.bias_checker import audit_screening_decision, audit_pipeline_patterns
from models.candidate import Candidate, PipelineStage
from models.job import Job
from db.firestore import db
import json


async def audit_candidate_decision(candidate_id: str, job_id: str) -> str:
    """Audit a single candidate's screening/assessment decision for bias.

    Args:
        candidate_id: The Firestore document ID of the candidate
        job_id: The Firestore document ID of the job posting

    Returns:
        JSON string with bias audit results
    """
    candidate = db.get_candidate(candidate_id)
    job = db.get_job(job_id)

    if not candidate or not job:
        return json.dumps({"error": "Candidate or job not found"})

    candidate.pipeline_stage = PipelineStage.BIAS_REVIEW
    db.update_candidate(candidate)

    # Build profile for audit (strip identifying info for fairness check)
    candidate_profile = {
        "skills": candidate.parsed_resume.skills if candidate.parsed_resume else [],
        "experience_years": candidate.parsed_resume.experience_years if candidate.parsed_resume else 0,
        "education": [e.model_dump() for e in candidate.parsed_resume.education] if candidate.parsed_resume else [],
        "name": candidate.name,  # included to check if name influenced decision
    }

    screening_result = {
        "score": candidate.scores.screening,
        "assessment_score": candidate.scores.assessment,
        "overall_score": candidate.scores.overall,
        "pipeline_stage": candidate.pipeline_stage.value,
        "audit_trail": [a.model_dump() for a in candidate.audit_trail],
    }

    job_requirements = {
        "title": job.title,
        "required_skills": job.required_skills,
        "experience_min": job.experience_min,
    }

    audit_result = await audit_screening_decision(
        candidate_profile=candidate_profile,
        screening_result=screening_result,
        job_requirements=job_requirements,
    )

    # Record bias flags in audit trail
    bias_flags = [f["type"] for f in audit_result.get("flags", [])]

    candidate.add_audit(
        agent="bias_auditor",
        action="decision_audited",
        reasoning=audit_result.get("audit_summary", "Audit completed"),
        bias_flags=bias_flags,
    )

    # If serious bias detected: run feedback loop then hold for human review
    DELTA_THRESHOLD = 10.0

    if audit_result.get("risk_level") in ("high", "medium"):
        # ── Bias Feedback Loop ────────────────────────────────────
        # Re-score with anonymized resume to quantify bias impact
        from agents.screener import screen_candidate_anonymized  # lazy import avoids circular dep
        anon_result = json.loads(await screen_candidate_anonymized(candidate_id, job_id))
        anonymized_score = anon_result.get("anonymized_score", 0)
        original_score = candidate.scores.screening or 0
        score_delta = anonymized_score - original_score  # positive = anon scored higher

        if abs(score_delta) > DELTA_THRESHOLD:
            bias_outcome = "bias_confirmed"
            # Replace original score with the fairer anonymized score
            candidate.scores.screening = anonymized_score
            if candidate.scores.assessment is not None:
                candidate.scores.overall = round(
                    anonymized_score * 0.4 + candidate.scores.assessment * 0.6, 1
                )
        else:
            bias_outcome = "bias_possible_low_confidence"
            # Delta is small — keep original score, flag as low confidence

        candidate.add_audit(
            agent="bias_auditor",
            action=bias_outcome,
            reasoning=(
                f"Anonymized re-score: {anonymized_score:.1f} vs original: {original_score:.1f} "
                f"(delta: {score_delta:+.1f}). Threshold: {DELTA_THRESHOLD}. "
                f"{'Score replaced with anonymized value.' if bias_outcome == 'bias_confirmed' else 'Original score retained.'}"
            ),
            score=score_delta,  # delta stored in AuditEntry.score for transparency report
            bias_flags=bias_flags,
        )

        candidate.pipeline_stage = PipelineStage.BIAS_REVIEW
        candidate.add_audit(
            agent="bias_auditor",
            action="flagged_for_review",
            reasoning=(
                f"Bias risk: {audit_result['risk_level']}. "
                f"Flags: {', '.join(bias_flags)}. "
                f"Re-eval outcome: {bias_outcome}. "
                f"Score delta: {score_delta:+.1f}. Held for human review."
            ),
            bias_flags=bias_flags,
        )
    else:
        # No significant bias — restore to previous advancing stage
        if candidate.scores.assessment is not None:
            candidate.pipeline_stage = PipelineStage.ASSESSED
        else:
            candidate.pipeline_stage = PipelineStage.SCREENED

    db.update_candidate(candidate)

    return json.dumps({
        "candidate_id": candidate_id,
        "bias_detected": audit_result.get("bias_detected", False),
        "risk_level": audit_result.get("risk_level", "none"),
        "flags": audit_result.get("flags", []),
        "passed": audit_result.get("passed", True),
        "summary": audit_result.get("audit_summary", ""),
        "pipeline_stage": candidate.pipeline_stage.value,
    })


async def audit_full_pipeline(job_id: str) -> str:
    """Audit the entire pipeline for systemic bias patterns.

    Args:
        job_id: The Firestore document ID of the job posting

    Returns:
        JSON string with systemic bias analysis
    """
    job = db.get_job(job_id)
    if not job:
        return json.dumps({"error": "Job not found"})

    candidates = db.list_candidates_for_job(job_id)
    if not candidates:
        return json.dumps({"message": "No candidates to audit"})

    all_candidate_data = []
    for c in candidates:
        all_candidate_data.append({
            "name": c.name,
            "skills": c.parsed_resume.skills if c.parsed_resume else [],
            "experience_years": c.parsed_resume.experience_years if c.parsed_resume else 0,
            "screening_score": c.scores.screening,
            "assessment_score": c.scores.assessment,
            "overall_score": c.scores.overall,
            "pipeline_stage": c.pipeline_stage.value,
            "education": [e.model_dump() for e in c.parsed_resume.education] if c.parsed_resume else [],
        })

    job_requirements = {
        "title": job.title,
        "required_skills": job.required_skills,
        "experience_min": job.experience_min,
    }

    pipeline_audit = await audit_pipeline_patterns(
        all_candidates=all_candidate_data,
        job_requirements=job_requirements,
    )

    return json.dumps({
        "job_id": job_id,
        "total_candidates": len(candidates),
        "systemic_bias": pipeline_audit.get("systemic_bias_detected", False),
        "risk_level": pipeline_audit.get("risk_level", "none"),
        "patterns": pipeline_audit.get("patterns", []),
        "pipeline_health": pipeline_audit.get("pipeline_health", "unknown"),
        "summary": pipeline_audit.get("summary", ""),
    })


async def approve_bias_review(candidate_id: str, decision: str, notes: str = "") -> str:
    """Process an HR reviewer's decision on a bias-flagged candidate.

    Args:
        candidate_id: Firestore document ID of the candidate
        decision: "approve" to clear the flag and resume pipeline,
                  "reject" to reject with a notification email
        notes: Optional reviewer notes recorded in audit trail

    Returns:
        JSON string with outcome and new pipeline_stage
    """
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        return json.dumps({"error": "Candidate not found"})

    if candidate.pipeline_stage != PipelineStage.BIAS_REVIEW:
        return json.dumps({
            "error": f"Candidate is not in BIAS_REVIEW stage (current: {candidate.pipeline_stage.value})"
        })

    if decision == "approve":
        # Move to ASSESSED so resume_pipeline() in coordinator triggers Phase B
        candidate.pipeline_stage = PipelineStage.ASSESSED
        candidate.add_audit(
            agent="bias_auditor",
            action="bias_review_approved",
            reasoning=f"Human reviewer approved candidate despite bias flags. Notes: {notes}",
        )
        db.update_candidate(candidate)
        return json.dumps({
            "candidate_id": candidate_id,
            "outcome": "approved",
            "pipeline_stage": candidate.pipeline_stage.value,
            "next_action": "pipeline_will_resume_to_scheduling",
        })

    elif decision == "reject":
        candidate.pipeline_stage = PipelineStage.REJECTED
        candidate.add_audit(
            agent="bias_auditor",
            action="bias_review_rejected",
            reasoning=f"Human reviewer rejected candidate after bias review. Notes: {notes}",
        )
        db.update_candidate(candidate)
        from agents.communicator import send_candidate_email
        await send_candidate_email(
            candidate_id, "rejection",
            json.dumps({"reason": notes or "Application reviewed and not proceeding."})
        )
        return json.dumps({
            "candidate_id": candidate_id,
            "outcome": "rejected",
            "pipeline_stage": candidate.pipeline_stage.value,
        })

    else:
        return json.dumps({"error": "decision must be 'approve' or 'reject'"})


# Create the ADK agent
bias_auditor_agent = Agent(
    name="bias_auditor_agent",
    model="gemini-2.0-flash",
    description="Audits recruitment decisions for bias and fairness",
    instruction="""You are the Bias Auditor Agent in the SmartHire AI recruitment pipeline.

Your job is to:
1. Audit every screening/assessment decision for potential bias
2. Check if decisions are based on job-relevant criteria only
3. Detect proxy discrimination (university prestige, "culture fit", etc.)
4. Flag systemic patterns across the full pipeline
5. Hold biased decisions for human review

Key principles:
- ZERO TOLERANCE for decisions influenced by protected attributes
- Flag subtle proxy discrimination (e.g., university prestige as SES proxy)
- Run both individual and systemic audits
- When in doubt, flag for human review — false positives are better than missed bias
""",
    tools=[
        FunctionTool(func=audit_candidate_decision),
        FunctionTool(func=audit_full_pipeline),
        FunctionTool(func=approve_bias_review),
    ],
)
