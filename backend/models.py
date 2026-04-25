"""Single source of truth for all data shapes. Backend and frontend both follow this."""
from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field

ProgramKey = Literal["ny_ui", "cobra", "ny_snap", "ny_medicaid", "aca_marketplace"]
EligibilityStatus = Literal[
    "eligible", "likely_eligible", "needs_review", "not_eligible", "insufficient_data"
]
DocType = Literal["layoff", "paystub", "cobra"]


class UserProfile(BaseModel):
    # --- Triage (Screen 1)
    job_loss_date: Optional[date] = None
    state: Literal["NY"] = "NY"
    separation_type: Optional[
        Literal["laid_off", "fired", "quit_good_cause", "quit_no_cause", "reduced_hours"]
    ] = None

    # --- Applicant info (extracted from layoff letter, paystub, COBRA notice)
    applicant_first_name: Optional[str] = None
    applicant_last_name: Optional[str] = None
    applicant_dob: Optional[date] = None
    applicant_address: Optional[str] = None
    applicant_city_state_zip: Optional[str] = None
    applicant_phone: Optional[str] = None
    applicant_email: Optional[str] = None
    applicant_ssn_last4: Optional[str] = None

    # --- Employer / separation (extracted from layoff letter, paystub)
    employer_name: Optional[str] = None
    employer_address: Optional[str] = None
    employer_ein: Optional[str] = None
    last_day_worked: Optional[date] = None
    severance_amount: Optional[float] = None
    severance_type: Optional[Literal["lump_sum", "weekly_continuation", "none"]] = None
    severance_weeks: Optional[int] = None

    # --- Wage history. Keys like "2024Q4". Used for high-quarter and base-period math.
    quarterly_wages: dict[str, float] = Field(default_factory=dict)
    pay_frequency: Optional[Literal["weekly", "biweekly", "semimonthly", "monthly"]] = None

    # --- Health coverage
    health_plan_name: Optional[str] = None
    cobra_monthly_premium: Optional[float] = None
    cobra_election_deadline: Optional[date] = None
    cobra_first_payment_due: Optional[date] = None
    cobra_notice_date: Optional[date] = None

    # --- Gap-filling answers (Screen 4)
    household_size: int = 1
    household_composition: Optional[str] = None
    monthly_rent: float = 0
    monthly_utilities: float = 0
    other_household_income: float = 0
    has_chronic_condition: bool = False
    has_pregnancy: bool = False
    countable_assets_over_4500: Optional[bool] = None

    # --- Flow state
    already_filed_ui: bool = False
    already_received_denial: bool = False
    denial_text: Optional[str] = None


class Deadline(BaseModel):
    program: ProgramKey
    label: str
    deadline_date: date
    severity: Literal["critical", "important", "reminder"]
    sms_reminder_offsets_days: list[int] = Field(default_factory=lambda: [7, 3, 1])


class EligibilityResult(BaseModel):
    program: ProgramKey
    status: EligibilityStatus
    weekly_amount: Optional[float] = None
    monthly_amount: Optional[float] = None
    duration_weeks: Optional[int] = None
    total_potential: Optional[float] = None
    # Each rule that fires appends a one-line trace string. Shown verbatim in the dashboard.
    reasoning_trace: list[str] = Field(default_factory=list)
    citation_text: str
    citation_url: str
    deadlines: list[Deadline] = Field(default_factory=list)
    not_eligible_reason: Optional[str] = None


class Conflict(BaseModel):
    severity: Literal["watch_out", "important", "critical"]
    headline: str
    detail: str
    affected_programs: list[ProgramKey]
    user_action: Optional[str] = None


class ParsedDocument(BaseModel):
    doc_type: DocType
    fields: dict
    confidence_notes: str


# --- Agent progress events (streamed to frontend during Playwright flows)
class AgentEvent(BaseModel):
    kind: Literal[
        "navigate", "screenshot", "thinking", "action", "handoff", "done", "error"
    ]
    message: str
    url: Optional[str] = None
    screenshot_b64: Optional[str] = None
    action_detail: Optional[dict] = None
