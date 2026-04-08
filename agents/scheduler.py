"""Scheduler Agent — Handles interview scheduling via Google Calendar."""

from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from tools.calendar_manager import find_available_slots, create_interview_event
from models.candidate import Candidate, PipelineStage
from models.job import Job
from db.firestore import db
import json


# Store OAuth credentials in-memory (set during auth flow)
_oauth_credentials = None


def set_oauth_credentials(credentials):
    global _oauth_credentials
    _oauth_credentials = credentials


async def schedule_interview(candidate_id: str, job_id: str, preferred_slot_index: int = 0) -> str:
    """Schedule an interview for an assessed candidate.

    Finds available slots on the interviewer's calendar and books the best one.

    Args:
        candidate_id: The Firestore document ID of the candidate
        job_id: The Firestore document ID of the job posting
        preferred_slot_index: Index of preferred slot (0 = first available)

    Returns:
        JSON string with scheduling result including calendar event details
    """
    candidate = db.get_candidate(candidate_id)
    job = db.get_job(job_id)

    if not candidate or not job:
        return json.dumps({"error": "Candidate or job not found"})

    if not _oauth_credentials:
        return json.dumps({
            "error": "OAuth credentials not configured",
            "action_required": "Complete Google OAuth flow at /auth/login",
            "note": "Calendar integration requires user authorization"
        })

    candidate.pipeline_stage = PipelineStage.SCHEDULING
    db.update_candidate(candidate)

    # Find available slots
    slots = await find_available_slots(
        credentials=_oauth_credentials,
        interviewer_email=job.interviewer_email,
        duration_minutes=job.interview_duration_minutes,
    )

    if not slots:
        candidate.add_audit(
            agent="scheduler",
            action="no_slots_available",
            reasoning="No available interview slots found in the next 7 days.",
        )
        db.update_candidate(candidate)
        return json.dumps({
            "candidate_id": candidate_id,
            "status": "no_slots",
            "message": "No available slots. Interviewer calendar is full.",
        })

    # Book the preferred slot
    slot_index = min(preferred_slot_index, len(slots) - 1)
    chosen_slot = slots[slot_index]

    event = await create_interview_event(
        credentials=_oauth_credentials,
        candidate_name=candidate.name,
        candidate_email=candidate.email,
        interviewer_email=job.interviewer_email,
        start_time=chosen_slot["start"],
        duration_minutes=job.interview_duration_minutes,
        job_title=job.title,
    )

    candidate.pipeline_stage = PipelineStage.SCHEDULED
    candidate.interview_event_id = event.get("event_id")
    candidate.interview_time = chosen_slot["start"]

    candidate.add_audit(
        agent="scheduler",
        action="interview_scheduled",
        reasoning=f"Interview scheduled for {chosen_slot['date']} at {chosen_slot['time']}. "
                  f"Google Meet link created. Calendar invites sent to candidate and interviewer.",
    )
    db.update_candidate(candidate)

    return json.dumps({
        "candidate_id": candidate_id,
        "status": "scheduled",
        "event": event,
        "available_slots": slots[:5],
    })


# Create the ADK agent
scheduler_agent = Agent(
    name="scheduler_agent",
    model="gemini-2.0-flash",
    description="Schedules interviews using Google Calendar",
    instruction="""You are the Scheduler Agent in the SmartHire AI recruitment pipeline.

Your job is to:
1. Find available interview slots on the interviewer's calendar
2. Book the most convenient slot for both parties
3. Create Google Calendar events with Meet links
4. Handle scheduling conflicts gracefully

Use the schedule_interview tool with the candidate_id and job_id.
Always pick the earliest available slot unless specified otherwise.
""",
    tools=[FunctionTool(func=schedule_interview)],
)
