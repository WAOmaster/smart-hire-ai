"""Communicator Agent — Handles all candidate email communication via Gmail."""

from google.adk.agents import Agent
from google.adk.tools import FunctionTool
from tools.email_sender import generate_email, send_email
from models.candidate import Candidate, PipelineStage
from db.firestore import db
import json


# Reuse OAuth credentials from scheduler
_oauth_credentials = None


def set_oauth_credentials(credentials):
    global _oauth_credentials
    _oauth_credentials = credentials


async def send_candidate_email(
    candidate_id: str,
    email_type: str,
    additional_context: str = "{}",
) -> str:
    """Generate and send a personalized email to a candidate.

    Args:
        candidate_id: The Firestore document ID of the candidate
        email_type: One of "interview_invite", "rejection", "assessment_invite", "status_update"
        additional_context: JSON string with extra context (interview time, feedback, etc.)

    Returns:
        JSON string with email sending result
    """
    candidate = db.get_candidate(candidate_id)
    if not candidate:
        return json.dumps({"error": "Candidate not found"})

    job = db.get_job(candidate.job_id)
    if not job:
        return json.dumps({"error": "Job not found"})

    context = json.loads(additional_context) if additional_context else {}

    # Add relevant candidate data to context
    if candidate.scores.overall is not None:
        context["overall_score"] = candidate.scores.overall
    if candidate.interview_time:
        context["interview_time"] = candidate.interview_time
    if candidate.parsed_resume and email_type == "rejection":
        context["strengths"] = candidate.parsed_resume.skills[:3]
        # Include audit reasoning for transparent rejection
        rejection_reasons = [
            a.reasoning for a in candidate.audit_trail
            if a.action in ("fit_scored", "response_evaluated")
        ]
        context["feedback"] = rejection_reasons

    # Generate email content
    email_content = await generate_email(
        candidate_name=candidate.name,
        candidate_email=candidate.email,
        job_title=job.title,
        email_type=email_type,
        context=context,
    )

    # Send via Gmail if credentials available
    result = {"status": "draft_generated", "email": email_content}

    if _oauth_credentials:
        send_result = await send_email(
            credentials=_oauth_credentials,
            to_email=candidate.email,
            subject=email_content["subject"],
            body_html=email_content["body_html"],
        )
        result = {**result, **send_result, "status": "sent"}

    candidate.add_audit(
        agent="communicator",
        action=f"email_{email_type}",
        reasoning=f"{'Sent' if result['status'] == 'sent' else 'Generated'} "
                  f"{email_type} email: {email_content['subject']}",
    )
    db.update_candidate(candidate)

    return json.dumps(result)


# Create the ADK agent
communicator_agent = Agent(
    name="communicator_agent",
    model="gemini-2.0-flash",
    description="Sends personalized emails to candidates via Gmail",
    instruction="""You are the Communicator Agent in the SmartHire AI recruitment pipeline.

Your job is to:
1. Generate personalized, professional emails for candidates
2. Send interview invitations with all necessary details
3. Send transparent rejection emails with constructive feedback
4. Keep candidates informed about their pipeline status

Key principles:
- Every rejection includes specific, constructive feedback (our transparency commitment)
- Emails are warm and professional, never robotic
- Use the candidate's first name
- Include all relevant details (interview time, prep tips, feedback)
""",
    tools=[FunctionTool(func=send_candidate_email)],
)
