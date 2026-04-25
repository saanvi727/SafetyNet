"""Twilio SMS reminders. Mocked when creds aren't set, so the demo flow still completes."""
from __future__ import annotations

import os


def schedule_reminders(phone: str, deadlines: list[dict]) -> int:
    """For the hackathon, we send ONE real confirmation SMS now (the mic-drop) and
    log the rest of the schedule. A scheduler isn't worth building in 6 hours.
    """
    sid = os.environ.get("TWILIO_ACCOUNT_SID")
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_number = os.environ.get("TWILIO_FROM_NUMBER")

    summary = "; ".join(f"{d.get('label', '?')} on {d.get('deadline_date', '?')}" for d in deadlines[:3])
    body = f"Safety Net: tracking {len(deadlines)} deadlines. Top: {summary}"

    if not (sid and token and from_number):
        print(f"[SMS MOCK] to={phone} body={body!r}")
        return 0

    from twilio.rest import Client  # imported lazily so missing twilio creds don't block startup
    client = Client(sid, token)
    client.messages.create(to=phone, from_=from_number, body=body)
    return 1
