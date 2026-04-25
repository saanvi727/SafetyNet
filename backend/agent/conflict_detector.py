"""Cross-program conflict reasoning. Claude opus-4-7 — the reasoning matters here.

Looks for cliff effects, sequencing issues, mutually exclusive deadlines, and
negotiation opportunities. Forces a single tool call so the response shape is fixed.
"""
from __future__ import annotations

import json

from claude_client import REASONING_MODEL, get_client
from models import Conflict, EligibilityResult, UserProfile

SYSTEM = """You are a benefits-orchestration agent for a recently laid-off New Yorker.

Given their profile and eligibility results across NY UI, COBRA, NY SNAP, NY Medicaid,
and ACA Marketplace, identify 0-3 cross-program interactions that meaningfully affect
their decisions or financial outcomes.

Look for:
- Cliff effects (e.g., income lands near Medicaid/ACA boundary)
- Decision sequencing (e.g., severance type affects when UI starts)
- Mutual exclusivity (e.g., COBRA and ACA SEP both have 60-day windows)
- Negotiation opportunities (e.g., "ask HR for lump-sum severance")

Do not invent interactions. If unsure, don't flag it. Quality over quantity.

Each conflict has severity, headline, detail, affected_programs, user_action.
Output via the report_conflicts tool only."""

TOOL_SCHEMA = {
    "type": "object",
    "properties": {
        "conflicts": {
            "type": "array",
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "severity": {"enum": ["watch_out", "important", "critical"]},
                    "headline": {"type": "string"},
                    "detail": {"type": "string"},
                    "affected_programs": {
                        "type": "array",
                        "items": {"enum": ["ny_ui", "cobra", "ny_snap", "ny_medicaid", "aca_marketplace"]},
                    },
                    "user_action": {"type": ["string", "null"]},
                },
                "required": ["severity", "headline", "detail", "affected_programs"],
            },
        }
    },
    "required": ["conflicts"],
}


def detect_conflicts(profile: UserProfile, results: list[EligibilityResult]) -> list[Conflict]:
    client = get_client()
    payload = {
        "profile": profile.model_dump(mode="json"),
        "results": [r.model_dump(mode="json") for r in results],
    }
    resp = client.messages.create(
        model=REASONING_MODEL,
        max_tokens=2048,
        system=SYSTEM,
        tools=[{
            "name": "report_conflicts",
            "description": "Report 0-3 cross-program conflicts.",
            "input_schema": TOOL_SCHEMA,
        }],
        tool_choice={"type": "tool", "name": "report_conflicts"},
        messages=[{
            "role": "user",
            "content": [{"type": "text", "text": json.dumps(payload)}],
        }],
    )
    tool_uses = [b for b in resp.content if getattr(b, "type", None) == "tool_use"]
    if not tool_uses:
        return []
    raw = tool_uses[0].input.get("conflicts", [])
    return [Conflict(**c) for c in raw]
