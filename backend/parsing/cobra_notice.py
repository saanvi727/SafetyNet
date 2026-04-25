from __future__ import annotations

from models import ParsedDocument

from ._base import parse_with_tool

SYSTEM = """You are a precise document extraction agent. Read this COBRA election notice
and extract every field via the extracted_cobra_data tool.

Rules:
- Premiums as numbers (monthly), no symbols.
- Dates in ISO 8601 format (YYYY-MM-DD).
- The election deadline is normally 60 days from the later of (loss-of-coverage, notice date).
- Extract BOTH the qualified beneficiary (the person being offered coverage) AND
  the plan administrator info.
- If the notice mentions both an individual and family premium, return individual.

Use the tool only."""

SCHEMA = {
    "type": "object",
    "properties": {
        # Applicant
        "applicant_first_name": {"type": ["string", "null"]},
        "applicant_last_name": {"type": ["string", "null"]},
        "applicant_address": {"type": ["string", "null"]},
        "applicant_city_state_zip": {"type": ["string", "null"]},
        "applicant_dob": {"type": ["string", "null"], "description": "ISO 8601 YYYY-MM-DD"},
        # Plan
        "health_plan_name": {"type": ["string", "null"]},
        "cobra_monthly_premium": {"type": ["number", "null"]},
        "cobra_notice_date": {"type": ["string", "null"]},
        "cobra_election_deadline": {"type": ["string", "null"]},
        "cobra_first_payment_due": {"type": ["string", "null"]},
        "plan_administrator_name": {"type": ["string", "null"]},
        "plan_administrator_address": {"type": ["string", "null"]},
        "confidence_notes": {"type": "string"},
    },
    "required": ["confidence_notes"],
}


def parse(image_bytes: bytes, *, content_type: str = "image/png") -> ParsedDocument:
    return parse_with_tool(
        image_bytes,
        content_type=content_type,
        doc_type="cobra",
        system_prompt=SYSTEM,
        tool_name="extracted_cobra_data",
        tool_description="Structured fields extracted from a COBRA election notice.",
        tool_schema=SCHEMA,
    )
