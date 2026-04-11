"""Firestore database operations for SmartHire AI."""

from __future__ import annotations
from google.cloud import firestore
from typing import Optional
from models.candidate import Candidate, PipelineStage
from models.job import Job
from config.settings import settings


class FirestoreDB:
    """Firestore client wrapper for all database operations.

    Uses lazy initialization so the app can start without GCP credentials
    (e.g., for local development or frontend-only testing).
    """

    def __init__(self):
        self._db = None

    @property
    def db(self):
        if self._db is None:
            try:
                self._db = firestore.Client(
                    project=settings.GOOGLE_CLOUD_PROJECT,
                    database=settings.FIRESTORE_DATABASE,
                )
            except Exception as e:
                raise RuntimeError(
                    f"Failed to connect to Firestore: {e}. "
                    "Ensure GOOGLE_APPLICATION_CREDENTIALS or "
                    "GOOGLE_CLOUD_PROJECT is set correctly."
                ) from e
        return self._db

    # ── Jobs ──────────────────────────────────────────────────

    def create_job(self, job: Job) -> Job:
        doc_ref = self.db.collection("jobs").document()
        job.id = doc_ref.id
        doc_ref.set(job.model_dump())
        return job

    def get_job(self, job_id: str) -> Optional[Job]:
        doc = self.db.collection("jobs").document(job_id).get()
        if doc.exists:
            return Job(**doc.to_dict())
        return None

    def list_jobs(self) -> list[Job]:
        docs = self.db.collection("jobs").stream()
        return [Job(**doc.to_dict()) for doc in docs]

    # ── Candidates ────────────────────────────────────────────

    def create_candidate(self, candidate: Candidate) -> Candidate:
        doc_ref = self.db.collection("candidates").document()
        candidate.id = doc_ref.id
        doc_ref.set(candidate.model_dump())
        return candidate

    def get_candidate(self, candidate_id: str) -> Optional[Candidate]:
        doc = self.db.collection("candidates").document(candidate_id).get()
        if doc.exists:
            return Candidate(**doc.to_dict())
        return None

    def update_candidate(self, candidate: Candidate) -> Candidate:
        if not candidate.id:
            raise ValueError("Candidate must have an ID to update")
        self.db.collection("candidates").document(candidate.id).set(
            candidate.model_dump()
        )
        return candidate

    def list_candidates_for_job(self, job_id: str) -> list[Candidate]:
        docs = (
            self.db.collection("candidates")
            .where("job_id", "==", job_id)
            .stream()
        )
        return [Candidate(**doc.to_dict()) for doc in docs]

    def get_candidates_by_stage(self, job_id: str, stage: PipelineStage) -> list[Candidate]:
        docs = (
            self.db.collection("candidates")
            .where("job_id", "==", job_id)
            .where("pipeline_stage", "==", stage.value)
            .stream()
        )
        return [Candidate(**doc.to_dict()) for doc in docs]

    # ── Pipeline Stats ────────────────────────────────────────

    def get_pipeline_stats(self, job_id: str) -> dict:
        candidates = self.list_candidates_for_job(job_id)
        stats = {stage.value: 0 for stage in PipelineStage}
        for c in candidates:
            stats[c.pipeline_stage.value] = stats.get(c.pipeline_stage.value, 0) + 1
        return {
            "total": len(candidates),
            "stages": stats,
            "avg_screening_score": _avg([c.scores.screening for c in candidates if c.scores.screening is not None]),
            "avg_assessment_score": _avg([c.scores.assessment for c in candidates if c.scores.assessment is not None]),
        }


def _avg(values: list[float]) -> Optional[float]:
    return round(sum(values) / len(values), 1) if values else None


# Singleton instance
db = FirestoreDB()
