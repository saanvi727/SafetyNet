from __future__ import annotations

from models import ParsedDocument

from ._base import parse_with_tool

SYSTEM = """You are a precise document extraction agent. Read this layoff/separation letter
and extract every field via the extracted_layoff_data tool.

Rules:
- If a field is not visible or you are uncertain, return null. Never guess.
- Dates in ISO 8601 format (YYYY-MM-DD). If you see "April 10, 2026" → return "2026-04-10".
- Severance amounts as numbers, no symbols, no commas.
- Extract BOTH applicant info (the person being laid off — typically in the address
  block at the top) AND employer info.
- separation_type must be EXACTLY one of: laid_off, fired, quit_good_cause,
  quit_no_cause, reduced_hours. Layoff letters are almost always "laid_off".
- In confidence_notes, briefly state any field you couldn't read clearly.

Use the tool only. No prose output."""

SCHEMA = {
    "type": "object",
    "properties": {
        # Applicant (the person being laid off)
        "applicant_first_name": {"type": ["string", "null"]},
        "applicant_last_name": {"type": ["string", "null"]},
        "applicant_address": {"type": ["string", "null"], "description": "Street address only"},
        "applicant_city_state_zip": {"type": ["string", "null"]},
        # Employer
        "employer_name": {"type": ["string", "null"]},
        "employer_address": {"type": ["string", "null"]},
        "employer_ein": {"type": ["string", "null"]},
        # Separation
        "last_day_worked": {"type": ["string", "null"], "description": "ISO 8601 YYYY-MM-DD"},
        "separation_type": {
            "type": ["string", "null"],
            "enum": ["laid_off", "fired", "quit_good_cause", "quit_no_cause", "reduced_hours", None],
        },
        "severance_amount": {"type": ["number", "null"]},
        "severance_type": {
            "type": ["string", "null"],
            "enum": ["lump_sum", "weekly_continuation", "none", None],
        },
        "severance_weeks": {"type": ["integer", "null"]},
        "confidence_notes": {"type": "string"},
    },
    "required": ["confidence_notes"],
}


def parse(image_bytes: bytes, *, content_type: str = "image/png") -> ParsedDocument:
    return parse_with_tool(
        image_bytes,
        content_type=content_type,
        doc_type="layoff",
        system_prompt=SYSTEM,
        tool_name="extracted_layoff_data",
        tool_description="Structured fields extracted from a layoff/separation letter.",
        tool_schema=SCHEMA,
    )
