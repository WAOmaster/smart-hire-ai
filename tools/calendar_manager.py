"""MCP Tool: Calendar Manager — Google Calendar integration for interview scheduling."""

from __future__ import annotations
from datetime import datetime, timedelta
from typing import Optional
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


async def find_available_slots(
    credentials: Credentials,
    interviewer_email: str,
    duration_minutes: int = 60,
    days_ahead: int = 7,
    working_hours: tuple[int, int] = (9, 17),
) -> list[dict]:
    """Find available interview slots on the interviewer's calendar.

    Checks the next N days for free slots during working hours.
    """
    service = build("calendar", "v3", credentials=credentials)

    now = datetime.utcnow()
    time_min = now.isoformat() + "Z"
    time_max = (now + timedelta(days=days_ahead)).isoformat() + "Z"

    # Get busy times
    body = {
        "timeMin": time_min,
        "timeMax": time_max,
        "items": [{"id": interviewer_email}],
    }
    freebusy = service.freebusy().query(body=body).execute()
    busy_times = freebusy.get("calendars", {}).get(interviewer_email, {}).get("busy", [])

    # Calculate available slots
    available_slots = []
    for day_offset in range(1, days_ahead + 1):
        date = now + timedelta(days=day_offset)
        if date.weekday() >= 5:  # skip weekends
            continue

        for hour in range(working_hours[0], working_hours[1]):
            slot_start = date.replace(hour=hour, minute=0, second=0, microsecond=0)
            slot_end = slot_start + timedelta(minutes=duration_minutes)

            # Check if slot overlaps with any busy time
            is_free = True
            for busy in busy_times:
                busy_start = datetime.fromisoformat(busy["start"].replace("Z", "+00:00")).replace(tzinfo=None)
                busy_end = datetime.fromisoformat(busy["end"].replace("Z", "+00:00")).replace(tzinfo=None)
                if slot_start < busy_end and slot_end > busy_start:
                    is_free = False
                    break

            if is_free:
                available_slots.append({
                    "start": slot_start.isoformat() + "Z",
                    "end": slot_end.isoformat() + "Z",
                    "date": slot_start.strftime("%A, %B %d, %Y"),
                    "time": slot_start.strftime("%I:%M %p"),
                })

        if len(available_slots) >= 10:  # return max 10 slots
            break

    return available_slots


async def create_interview_event(
    credentials: Credentials,
    candidate_name: str,
    candidate_email: str,
    interviewer_email: str,
    start_time: str,
    duration_minutes: int = 60,
    job_title: str = "",
) -> dict:
    """Create a Google Calendar event for the interview.

    Sends invites to both candidate and interviewer with Google Meet link.
    """
    service = build("calendar", "v3", credentials=credentials)

    start_dt = datetime.fromisoformat(start_time.replace("Z", ""))
    end_dt = start_dt + timedelta(minutes=duration_minutes)

    event = {
        "summary": f"Interview: {candidate_name} — {job_title}",
        "description": (
            f"SmartHire AI Scheduled Interview\n\n"
            f"Candidate: {candidate_name} ({candidate_email})\n"
            f"Position: {job_title}\n\n"
            f"This interview was automatically scheduled by SmartHire AI."
        ),
        "start": {"dateTime": start_dt.isoformat(), "timeZone": "UTC"},
        "end": {"dateTime": end_dt.isoformat(), "timeZone": "UTC"},
        "attendees": [
            {"email": candidate_email},
            {"email": interviewer_email},
        ],
        "conferenceData": {
            "createRequest": {
                "requestId": f"smarthire-{candidate_name.replace(' ', '-').lower()}",
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        },
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "email", "minutes": 60},
                {"method": "popup", "minutes": 15},
            ],
        },
    }

    created_event = (
        service.events()
        .insert(calendarId="primary", body=event, conferenceDataVersion=1, sendUpdates="all")
        .execute()
    )

    return {
        "event_id": created_event["id"],
        "html_link": created_event.get("htmlLink", ""),
        "meet_link": created_event.get("conferenceData", {}).get("entryPoints", [{}])[0].get("uri", ""),
        "start": start_time,
        "end": end_dt.isoformat() + "Z",
    }
