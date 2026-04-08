"""Candidate data models."""

from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class PipelineStage(str, Enum):
    UPLOADED = "uploaded"
    SCREENING = "screening"
    SCREENED = "screened"
    ASSESSING = "assessing"
    ASSESSED = "assessed"
    BIAS_REVIEW = "bias_review"
    SCHEDULING = "scheduling"
    SCHEDULED = "scheduled"
    REJECTED = "rejected"
    OFFERED = "offered"


class Education(BaseModel):
    degree: str = ""
    field: str = ""
    university: str = ""
    year: Optional[int] = None


class ParsedResume(BaseModel):
    skills: list[str] = Field(default_factory=list)
    experience_years: float = 0
    education: list[Education] = Field(default_factory=list)
    summary: str = ""
    inconsistencies: list[str] = Field(default_factory=list)
    raw_text: str = ""


class AuditEntry(BaseModel):
    agent: str
    action: str
    reasoning: str
    score: Optional[float] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    bias_flags: list[str] = Field(default_factory=list)


class CandidateScores(BaseModel):
    screening: Optional[float] = None
    assessment: Optional[float] = None
    overall: Optional[float] = None


class Candidate(BaseModel):
    id: Optional[str] = None
    name: str
    email: str
    resume_text: str = ""
    resume_url: Optional[str] = None
    job_id: str
    parsed_resume: Optional[ParsedResume] = None
    pipeline_stage: PipelineStage = PipelineStage.UPLOADED
    scores: CandidateScores = Field(default_factory=CandidateScores)
    audit_trail: list[AuditEntry] = Field(default_factory=list)
    assessment_challenge: Optional[str] = None
    assessment_response: Optional[str] = None
    interview_event_id: Optional[str] = None
    interview_time: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def add_audit(self, agent: str, action: str, reasoning: str,
                  score: float | None = None, bias_flags: list[str] | None = None):
        self.audit_trail.append(AuditEntry(
            agent=agent, action=action, reasoning=reasoning,
            score=score, bias_flags=bias_flags or []
        ))
        self.updated_at = datetime.utcnow().isoformat()
