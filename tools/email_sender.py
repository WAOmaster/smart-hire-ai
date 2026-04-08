"""MCP Tool: Email Sender — Gmail integration for candidate communication."""

from __future__ import annotations
import base64
from email.mime.text import MIMEText
from google import genai
from google.genai import types
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from config.settings import settings
import json


client = genai.Client(api_key=settings.GOOGLE_API_KEY)


async def generate_email(
    candidate_name: str,
    candidate_email: str,
    job_title: str,
    email_type: str,  # "interview_invite" | "rejection" | "assessment_invite" | "status_update"
    context: dict | None = None,
) -> dict:
    """Generate a personalized, professional email using Gemini.

    For rejections, includes constructive feedback (transparency commitment).
    """
    context_str = json.dumps(context or {}, indent=2)

    prompt = f"""You are a professional recruiter writing an email.

Candidate: {candidate_name} ({candidate_email})
Position: {job_title}
Email Type: {email_type}
Additional Context: {context_str}

Write a professional, warm, and personalized email.

IMPORTANT RULES:
- For rejections: Include specific, constructive feedback about why. Be transparent but kind.
- For interview invites: Include date, time, meeting link, and what to prepare.
- For assessment invites: Explain what the assessment tests and how long it takes.
- Keep it concise (under 200 words).
- Use the candidate's first name.
- Sign off as "SmartHire AI Recruitment Team"

Return JSON:
{{
  "subject": "Email subject line",
  "body_html": "Full email body in HTML",
  "body_text": "Plain text version"
}}"""

    response = client.models.generate_content(
        model=settings.GOOGLE_GENAI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.4,
        ),
    )

    return json.loads(response.text)


async def send_email(
    credentials: Credentials,
    to_email: str,
    subject: str,
    body_html: str,
) -> dict:
    """Send an email via Gmail API."""
    service = build("gmail", "v1", credentials=credentials)

    message = MIMEText(body_html, "html")
    message["to"] = to_email
    message["subject"] = subject

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    body = {"raw": raw}

    sent = service.users().messages().send(userId="me", body=body).execute()

    return {
        "message_id": sent["id"],
        "thread_id": sent.get("threadId", ""),
        "status": "sent",
    }
