"""FastAPI app — all routes live here.

Endpoints
  POST /api/parse-document      multipart upload → ParsedDocument
  POST /api/evaluate            UserProfile → list[EligibilityResult]
  POST /api/conflicts           {profile, results} → list[Conflict]
  GET  /api/agent/run/{flow}    SSE stream of AgentEvent
  POST /api/packet/{program}    UserProfile → PDF bytes
  POST /api/sms/schedule        {phone, deadlines[]} → confirmation
  GET  /api/health
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse

from models import AgentEvent, Conflict, EligibilityResult, ParsedDocument, UserProfile
from rules.evaluator import evaluate_all

load_dotenv(override=True)  # override any inherited shell env (e.g. tools that set their own ANTHROPIC_API_KEY)

app = FastAPI(title="Safety Net API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "anthropic_key_present": bool(os.environ.get("ANTHROPIC_API_KEY")),
        "twilio_configured": bool(os.environ.get("TWILIO_ACCOUNT_SID")),
        "use_cached_pages": os.environ.get("USE_CACHED_PAGES", "false").lower() == "true",
    }


# ---------- Parsing ----------
@app.post("/api/parse-document", response_model=ParsedDocument)
async def parse_document(
    doc_type: str = Form(...),
    file: UploadFile = File(...),
) -> ParsedDocument:
    from parsing import cobra_notice, layoff_letter, pay_stub
    parsers = {
        "layoff": layoff_letter.parse,
        "paystub": pay_stub.parse,
        "cobra": cobra_notice.parse,
    }
    if doc_type not in parsers:
        raise HTTPException(400, f"unknown doc_type: {doc_type}")
    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(400, "empty file")
    return parsers[doc_type](image_bytes, content_type=file.content_type or "image/png")


# ---------- Eligibility ----------
@app.post("/api/evaluate", response_model=list[EligibilityResult])
def evaluate(profile: UserProfile) -> list[EligibilityResult]:
    return evaluate_all(profile)


# ---------- Conflicts ----------
from pydantic import BaseModel  # noqa: E402  (grouped with request-body models)


class ConflictsBody(BaseModel):
    profile: UserProfile
    results: list[EligibilityResult]


@app.post("/api/conflicts", response_model=list[Conflict])
def conflicts(body: ConflictsBody) -> list[Conflict]:
    from agent.conflict_detector import detect_conflicts
    return detect_conflicts(body.profile, body.results)


# ---------- Agent flow streaming (SSE) ----------
@app.post("/api/agent/run/{flow_name}")
async def agent_run(flow_name: str, profile: UserProfile):
    """Server-Sent Events. Each event is a JSON-encoded AgentEvent."""
    from playwright_flows import aca_browse, ny_ui_flow, snap_screener

    flows = {
        "ny_ui": ny_ui_flow.run,
        "snap": snap_screener.run,
        "aca": aca_browse.run,
    }
    if flow_name not in flows:
        raise HTTPException(404, f"unknown flow: {flow_name}")

    async def event_stream():
        try:
            async for ev in flows[flow_name](profile):
                yield f"data: {ev.model_dump_json()}\n\n"
        except Exception as e:
            err = AgentEvent(kind="error", message=f"flow crashed: {e!r}")
            yield f"data: {err.model_dump_json()}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# ---------- Packets (PDFs) ----------
@app.post("/api/packet/{program}")
def packet(program: str, profile: UserProfile) -> Response:
    from packets import cobra_letter, snap_application, ui_application
    generators = {
        "ny_ui": ui_application.generate,
        "ny_snap": snap_application.generate,
        "cobra": cobra_letter.generate,
    }
    if program not in generators:
        raise HTTPException(404, f"no packet for program: {program}")
    pdf_bytes = generators[program](profile)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{program}_packet.pdf"'},
    )


# ---------- SMS reminders ----------
class SmsScheduleBody(BaseModel):
    phone: str
    deadlines: list[dict]


@app.post("/api/sms/schedule")
def sms_schedule(body: SmsScheduleBody) -> dict:
    from deadlines.sms import schedule_reminders
    sent = schedule_reminders(body.phone, body.deadlines)
    return {"ok": True, "messages_sent": sent}
