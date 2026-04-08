"""SmartHire AI — Multi-Agent Recruitment System API.

Powered by Google ADK, Gemini 2.0 Flash, and MCP integrations.
"""

from __future__ import annotations
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import json
import uvicorn

from config.settings import settings
from db.firestore import db
from models.candidate import Candidate, PipelineStage
from models.job import Job, AssessmentType
from agents.coordinator import run_full_pipeline, run_batch_pipeline
from agents.screener import screen_candidate
from agents.assessor import create_skill_assessment, evaluate_candidate_response
from agents.bias_auditor import audit_candidate_decision, audit_full_pipeline


# ── App Setup ─────────────────────────────────────────────────

app = FastAPI(
    title="SmartHire AI",
    description="Skill-First, Transparent Multi-Agent Recruitment System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request/Response Models ───────────────────────────────────

class CreateJobRequest(BaseModel):
    title: str
    description: str
    required_skills: list[str]
    nice_to_have: list[str] = []
    experience_min: int = 0
    experience_max: Optional[int] = None
    assessment_type: str = "coding_challenge"
    interviewer_email: str = ""
    interview_duration_minutes: int = 60


class UploadCandidateRequest(BaseModel):
    name: str
    email: str
    resume_text: str
    job_id: str


class SubmitAssessmentRequest(BaseModel):
    candidate_id: str
    response_text: str


# ── Health Check ──────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "service": "SmartHire AI",
        "version": "1.0.0",
        "status": "running",
        "agents": [
            "coordinator", "screener", "assessor",
            "scheduler", "communicator", "bias_auditor"
        ],
        "powered_by": ["Google ADK", "Gemini 2.0 Flash", "Firestore", "MCP"],
    }


# ── Job Endpoints ─────────────────────────────────────────────

@app.post("/api/jobs")
async def create_job(req: CreateJobRequest):
    """Create a new job posting."""
    job = Job(
        title=req.title,
        description=req.description,
        required_skills=req.required_skills,
        nice_to_have=req.nice_to_have,
        experience_min=req.experience_min,
        experience_max=req.experience_max,
        assessment_type=AssessmentType(req.assessment_type),
        interviewer_email=req.interviewer_email,
        interview_duration_minutes=req.interview_duration_minutes,
    )
    created = db.create_job(job)
    return {"status": "created", "job": created.model_dump()}


@app.get("/api/jobs")
async def list_jobs():
    """List all job postings."""
    jobs = db.list_jobs()
    return {"jobs": [j.model_dump() for j in jobs]}


@app.get("/api/jobs/{job_id}")
async def get_job(job_id: str):
    """Get a specific job posting."""
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job.model_dump()


# ── Candidate Endpoints ───────────────────────────────────────

@app.post("/api/candidates")
async def upload_candidate(req: UploadCandidateRequest):
    """Upload a candidate with their resume text."""
    job = db.get_job(req.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    candidate = Candidate(
        name=req.name,
        email=req.email,
        resume_text=req.resume_text,
        job_id=req.job_id,
    )
    created = db.create_candidate(candidate)
    return {"status": "uploaded", "candidate": created.model_dump()}


@app.get("/api/candidates/{candidate_id}")
async def get_candidate(candidate_id: str):
    """Get candidate details including pipeline stage and scores."""
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate.model_dump()


@app.get("/api/candidates/{candidate_id}/audit")
async def get_audit_trail(candidate_id: str):
    """Get the full transparency audit trail for a candidate.

    This is the TRANSPARENCY endpoint — shows every decision and why.
    """
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return {
        "candidate_id": candidate_id,
        "name": candidate.name,
        "pipeline_stage": candidate.pipeline_stage.value,
        "scores": candidate.scores.model_dump(),
        "audit_trail": [a.model_dump() for a in candidate.audit_trail],
        "total_decisions": len(candidate.audit_trail),
        "bias_flags": [
            flag
            for a in candidate.audit_trail
            for flag in a.bias_flags
        ],
    }


@app.get("/api/jobs/{job_id}/candidates")
async def list_candidates_for_job(job_id: str):
    """List all candidates for a specific job."""
    candidates = db.list_candidates_for_job(job_id)
    return {
        "job_id": job_id,
        "total": len(candidates),
        "candidates": [c.model_dump() for c in candidates],
    }


# ── Pipeline Endpoints ────────────────────────────────────────

@app.post("/api/pipeline/run/{candidate_id}")
async def run_pipeline_single(candidate_id: str):
    """Run the full pipeline for a single candidate.

    Executes: Screen → Assess → Bias Audit → Schedule → Notify
    """
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    result = json.loads(await run_full_pipeline(candidate_id, candidate.job_id))
    return result


@app.post("/api/pipeline/run-batch/{job_id}")
async def run_pipeline_batch(job_id: str):
    """Run the pipeline for ALL uploaded candidates on a job.

    Also runs a systemic bias audit across all candidates.
    """
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    result = json.loads(await run_batch_pipeline(job_id))
    return result


# ── Individual Agent Endpoints (for granular control) ─────────

@app.post("/api/agents/screen/{candidate_id}")
async def run_screener(candidate_id: str):
    """Run only the Screener Agent for a candidate."""
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    result = json.loads(await screen_candidate(candidate_id, candidate.job_id))
    return result


@app.post("/api/agents/assess/{candidate_id}")
async def run_assessor(candidate_id: str):
    """Run only the Assessor Agent to generate a skill assessment."""
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    result = json.loads(await create_skill_assessment(candidate_id, candidate.job_id))
    return result


@app.post("/api/agents/assess/{candidate_id}/submit")
async def submit_assessment(candidate_id: str, req: SubmitAssessmentRequest):
    """Submit and evaluate a candidate's assessment response."""
    result = json.loads(await evaluate_candidate_response(
        req.candidate_id, req.response_text
    ))
    return result


@app.post("/api/agents/bias-audit/{candidate_id}")
async def run_bias_audit(candidate_id: str):
    """Run only the Bias Auditor Agent for a candidate."""
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    result = json.loads(await audit_candidate_decision(candidate_id, candidate.job_id))
    return result


@app.get("/api/agents/bias-audit/pipeline/{job_id}")
async def run_pipeline_bias_audit(job_id: str):
    """Run systemic bias audit across all candidates for a job."""
    result = json.loads(await audit_full_pipeline(job_id))
    return result


# ── Dashboard Endpoint ────────────────────────────────────────

@app.get("/api/dashboard/{job_id}")
async def get_dashboard(job_id: str):
    """Get pipeline dashboard with stats, scores, and audit summary."""
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    stats = db.get_pipeline_stats(job_id)
    candidates = db.list_candidates_for_job(job_id)

    # Build leaderboard
    leaderboard = sorted(
        [
            {
                "id": c.id,
                "name": c.name,
                "stage": c.pipeline_stage.value,
                "screening_score": c.scores.screening,
                "assessment_score": c.scores.assessment,
                "overall_score": c.scores.overall,
                "bias_flags": [f for a in c.audit_trail for f in a.bias_flags],
            }
            for c in candidates
        ],
        key=lambda x: x.get("overall_score") or 0,
        reverse=True,
    )

    return {
        "job": job.model_dump(),
        "stats": stats,
        "leaderboard": leaderboard,
    }


# ── Run Server ────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.ENVIRONMENT == "development",
    )
