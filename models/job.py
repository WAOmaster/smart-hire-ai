"""Job posting data models."""

from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class AssessmentType(str, Enum):
    CODING_CHALLENGE = "coding_challenge"
    CASE_STUDY = "case_study"
    SYSTEM_DESIGN = "system_design"
    PROBLEM_SOLVING = "problem_solving"


class Job(BaseModel):
    id: Optional[str] = None
    title: str
    company: str = "SmartHire Demo"
    description: str
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)
    experience_min: int = 0
    experience_max: Optional[int] = None
    assessment_type: AssessmentType = AssessmentType.CODING_CHALLENGE
    interviewer_email: str = ""
    interview_duration_minutes: int = 60
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
