from __future__ import annotations

from models import ParsedDocument

from ._base import parse_with_tool

SYSTEM = """You are a precise document extraction agent. Read this pay-stub image and
extract every field via the extracted_paystub_data tool.

Pay stubs typically have the EMPLOYEE's name and address in one corner and the EMPLOYER's
in another. Extract BOTH — don't confuse them. The employee is the person whose wages
are being paid; the employer is the entity paying.

Rules:
- Dates in ISO 8601 format (YYYY-MM-DD).
- All amounts as numbers, no symbols, no commas.
- For SSN, ONLY return the last 4 digits if visible (e.g., "1234"). Never the full SSN.
- Quarterly wages: estimate the four most recent calendar quarters from YTD if the
  stub shows YTD plus a pay date; otherwise return null and note it in confidence_notes.
- pay_frequency must be EXACTLY one of: weekly, biweekly, semimonthly, monthly.

Use the tool only."""

SCHEMA = {
    "type": "object",
    "properties": {
        # Applicant
        "applicant_first_name": {"type": ["string", "null"]},
        "applicant_last_name": {"type": ["string", "null"]},
        "applicant_address": {"type": ["string", "null"]},
        "applicant_city_state_zip": {"type": ["string", "null"]},
        "applicant_ssn_last4": {"type": ["string", "null"], "description": "Last 4 digits only"},
        # Employer
        "employer_name": {"type": ["string", "null"]},
        "employer_address": {"type": ["string", "null"]},
        "employer_ein": {"type": ["string", "null"]},
        # Pay
        "pay_period_start": {"type": ["string", "null"]},
        "pay_period_end": {"type": ["string", "null"]},
        "pay_frequency": {
            "type": ["string", "null"],
            "enum": ["weekly", "biweekly", "semimonthly", "monthly", None],
        },
        "gross_pay_period": {"type": ["number", "null"]},
        "ytd_gross": {"type": ["number", "null"]},
        "estimated_quarterly_wages": {
            "type": ["object", "null"],
            "description": "Map like {\"2024Q4\": 18500.0, ...} — estimate only if confident.",
        },
        "confidence_notes": {"type": "string"},
    },
    "required": ["confidence_notes"],
}


def parse(image_bytes: bytes, *, content_type: str = "image/png") -> ParsedDocument:
    return parse_with_tool(
        image_bytes,
        content_type=content_type,
        doc_type="paystub",
        system_prompt=SYSTEM,
        tool_name="extracted_paystub_data",
        tool_description="Structured fields extracted from a pay stub.",
        tool_schema=SCHEMA,
    )
