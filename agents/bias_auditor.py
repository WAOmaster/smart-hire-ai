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

    # If serious bias detected, hold the candidate for human review
    if audit_result.get("risk_level") in ("high", "medium"):
        candidate.pipeline_stage = PipelineStage.BIAS_REVIEW  # keep in review
        candidate.add_audit(
            agent="bias_auditor",
            action="flagged_for_review",
            reasoning=f"Bias risk level: {audit_result['risk_level']}. "
                      f"Flags: {', '.join(bias_flags)}. Holding for human review.",
            bias_flags=bias_flags,
        )
    else:
        # Restore to previous advancing stage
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
    ],
)
