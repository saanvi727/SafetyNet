"""Deterministic eligibility evaluator. NO Claude calls in this module — that's the rule.

Each program method takes a UserProfile and the loaded rules JSON and returns an
EligibilityResult with reasoning_trace populated step by step. The trace is what
the dashboard renders so the user can see *why* each decision was made.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from models import Deadline, EligibilityResult, UserProfile

RULES_DIR = Path(__file__).parent


def _load(name: str) -> dict:
    return json.loads((RULES_DIR / f"{name}.json").read_text())


def _fpl_monthly(table: dict, household_size: int) -> float:
    if str(household_size) in table:
        return float(table[str(household_size)])
    base = float(table["8"])
    extra = float(table["additional_per_person"])
    return base + extra * (household_size - 8)


def _high_quarter(quarterly_wages: dict[str, float]) -> float:
    return max(quarterly_wages.values()) if quarterly_wages else 0.0


def _total_wages(quarterly_wages: dict[str, float]) -> float:
    return sum(quarterly_wages.values())


def _resolve_deadline(profile: UserProfile, spec: dict) -> Deadline | None:
    only_if = spec.get("only_if")
    if only_if and not getattr(profile, only_if, False):
        return None

    trigger = spec["trigger"]
    if trigger == "today":
        anchor = date.today()
    else:
        anchor = getattr(profile, trigger, None)
    if anchor is None:
        return None
    return Deadline(
        program=spec.get("program", "ny_ui"),
        label=spec["label"],
        deadline_date=anchor + timedelta(days=spec["offset_days"]),
        severity=spec["severity"],
    )


# -------- NY UI --------
def evaluate_ny_ui(profile: UserProfile) -> EligibilityResult:
    rules = _load("ny_ui")
    trace: list[str] = []
    citation = rules["citation"]

    # Separation gate
    sep_rules = rules["separation_eligibility"]
    sep = profile.separation_type
    if sep is None:
        return EligibilityResult(
            program="ny_ui",
            status="insufficient_data",
            reasoning_trace=["Separation type unknown — ask the user."],
            citation_text=citation["text"],
            citation_url=citation["url"],
        )
    if sep in sep_rules["ineligible_separations"]:
        trace.append(f"Separation type '{sep}' is generally ineligible ({sep_rules['citation']}).")
        return EligibilityResult(
            program="ny_ui", status="not_eligible",
            reasoning_trace=trace, citation_text=citation["text"], citation_url=citation["url"],
            not_eligible_reason="Voluntary quit without good cause is ineligible under NY Labor Law §593.",
        )
    if sep in sep_rules["review_separations"]:
        trace.append(f"Separation type '{sep}' triggers misconduct review by NYS DOL — not auto-disqualifying.")
    else:
        trace.append(f"Separation type '{sep}' meets NY UI separation requirements.")

    # Monetary eligibility
    mon = rules["monetary_eligibility"]
    if not profile.quarterly_wages:
        trace.append("No quarterly wage data — likely eligible if wage history meets minimums.")
        return EligibilityResult(
            program="ny_ui", status="insufficient_data",
            reasoning_trace=trace, citation_text=citation["text"], citation_url=citation["url"],
        )
    hq = _high_quarter(profile.quarterly_wages)
    total = _total_wages(profile.quarterly_wages)
    trace.append(f"High-quarter wages = ${hq:,.0f} (need ≥ ${mon['high_quarter_min']:,}).")
    if hq < mon["high_quarter_min"]:
        return EligibilityResult(
            program="ny_ui", status="not_eligible",
            reasoning_trace=trace + [mon["fail_message_high_quarter"]],
            citation_text=citation["text"], citation_url=citation["url"],
            not_eligible_reason=mon["fail_message_high_quarter"],
        )
    needed_total = mon["alternate_total_min_when_capped"] if hq >= mon["high_quarter_cap"] else hq * mon["ratio_threshold"]
    trace.append(f"Total base-period wages = ${total:,.0f} (need ≥ ${needed_total:,.0f}).")
    if total < needed_total:
        return EligibilityResult(
            program="ny_ui", status="not_eligible",
            reasoning_trace=trace + [mon["fail_message_ratio"]],
            citation_text=citation["text"], citation_url=citation["url"],
            not_eligible_reason=mon["fail_message_ratio"],
        )

    # Calculation
    calc = rules["calculation"]
    raw_wba = hq / calc["wba_divisor"]
    wba = max(calc["wba_min"], min(calc["wba_max"], round(raw_wba, 2)))
    trace.append(f"Weekly Benefit Amount = high quarter / {calc['wba_divisor']} = ${raw_wba:,.2f}, "
                 f"clamped to [${calc['wba_min']}, ${calc['wba_max']}] → ${wba:,.2f}.")
    if calc["first_week_unpaid"]:
        trace.append("Note: NY's first week is an unpaid waiting week.")
    payable_weeks = calc["duration_weeks"] - (1 if calc["first_week_unpaid"] else 0)
    total_potential = wba * payable_weeks
    trace.append(f"Up to {payable_weeks} payable weeks × ${wba:,.2f} = ${total_potential:,.0f} potential.")

    # Deadlines
    deadlines = []
    for d in rules["deadlines"]:
        spec = {**d, "program": "ny_ui"}
        resolved = _resolve_deadline(profile, spec)
        if resolved:
            deadlines.append(resolved)

    status = "needs_review" if sep in sep_rules["review_separations"] else "eligible"
    return EligibilityResult(
        program="ny_ui", status=status,
        weekly_amount=wba, duration_weeks=calc["duration_weeks"], total_potential=total_potential,
        reasoning_trace=trace, citation_text=citation["text"], citation_url=citation["url"],
        deadlines=deadlines,
    )


# -------- NY SNAP (BBCE) --------
def evaluate_ny_snap(profile: UserProfile, ui_result: EligibilityResult | None = None) -> EligibilityResult:
    rules = _load("ny_snap")
    trace: list[str] = []
    citation = rules["citation"]
    calc = rules["calculation"]

    # Project monthly gross income: UI weekly × 4.33 (if eligible) + other income.
    ui_monthly = (ui_result.weekly_amount or 0) * 4.33 if ui_result and ui_result.weekly_amount else 0
    gross = ui_monthly + profile.other_household_income
    trace.append(f"Projected monthly gross income = UI (${ui_monthly:,.0f}) + other (${profile.other_household_income:,.0f}) = ${gross:,.0f}.")

    fpl = _fpl_monthly(rules["fpl_monthly_100pct_by_household_size"], profile.household_size)
    gross_limit = fpl * (calc["gross_income_limit_pct_fpl"] / 100)
    trace.append(f"Household of {profile.household_size}: 100% FPL = ${fpl:,.0f}/mo; SNAP gross limit (BBCE 200%) = ${gross_limit:,.0f}/mo.")
    if gross > gross_limit:
        return EligibilityResult(
            program="ny_snap", status="not_eligible",
            reasoning_trace=trace + ["Gross income exceeds the 200% FPL BBCE threshold."],
            citation_text=citation["text"], citation_url=citation["url"],
            not_eligible_reason="Household gross income exceeds 200% FPL.",
        )

    # Net income test
    standard_ded = float(calc["standard_deduction_by_household_size"].get(
        str(min(profile.household_size, 8)), 299
    ))
    trace.append(f"Standard deduction = ${standard_ded:,.0f}.")
    # All UI income is unearned; no earned-income deduction applied here.
    net_before_shelter = max(0, gross - standard_ded)

    shelter_total = profile.monthly_rent + profile.monthly_utilities
    shelter_threshold = net_before_shelter * calc["shelter_deduction_threshold_pct_of_net"]
    raw_shelter_ded = max(0, shelter_total - shelter_threshold)
    shelter_ded = min(raw_shelter_ded, calc["shelter_deduction_cap"])
    trace.append(f"Shelter cost ${shelter_total:,.0f}; deduction (shelter − 50% of net) = ${raw_shelter_ded:,.0f}, capped at ${calc['shelter_deduction_cap']} → ${shelter_ded:,.0f}.")

    net = max(0, net_before_shelter - shelter_ded)
    net_limit = fpl  # 100% FPL
    trace.append(f"Net income = ${net:,.0f} (limit 100% FPL = ${net_limit:,.0f}).")
    if net > net_limit:
        return EligibilityResult(
            program="ny_snap", status="not_eligible",
            reasoning_trace=trace + ["Net income exceeds 100% FPL."],
            citation_text=citation["text"], citation_url=citation["url"],
            not_eligible_reason="Household net income exceeds 100% FPL after deductions.",
        )

    # Benefit estimate (Thrifty Food Plan max minus 30% of net)
    max_benefit = float(calc["max_monthly_benefit_by_household_size"].get(
        str(min(profile.household_size, 8)), 1751
    ))
    estimated = max(0, round(max_benefit - 0.30 * net))
    trace.append(f"Max benefit for household of {profile.household_size} = ${max_benefit:,.0f}; minus 30% of net (${0.30*net:,.0f}) → estimated ${estimated:,.0f}/mo.")

    deadlines = []
    for d in rules["deadlines"]:
        spec = {**d, "program": "ny_snap"}
        resolved = _resolve_deadline(profile, spec)
        if resolved:
            deadlines.append(resolved)

    return EligibilityResult(
        program="ny_snap", status="likely_eligible",
        monthly_amount=float(estimated),
        reasoning_trace=trace, citation_text=citation["text"], citation_url=citation["url"],
        deadlines=deadlines,
    )


# -------- COBRA --------
def evaluate_cobra(profile: UserProfile) -> EligibilityResult:
    rules = _load("cobra")
    trace: list[str] = []
    citation = rules["citation"]

    if profile.separation_type not in rules["eligibility"]["qualifying_events"]:
        trace.append(f"Separation type '{profile.separation_type}' is not a COBRA qualifying event.")
        return EligibilityResult(
            program="cobra", status="not_eligible",
            reasoning_trace=trace, citation_text=citation["text"], citation_url=citation["url"],
            not_eligible_reason="Separation type does not qualify for COBRA continuation.",
        )
    trace.append(f"Separation type '{profile.separation_type}' is a qualifying event.")

    if profile.cobra_monthly_premium is None:
        trace.append("COBRA premium not parsed yet — eligibility likely; ask employer for the COBRA notice.")
        status = "needs_review"
    else:
        trace.append(f"COBRA premium from notice: ${profile.cobra_monthly_premium:,.2f}/mo (up to 102% of group rate, max 18 months).")
        status = "eligible"

    deadlines = []
    for d in rules["deadlines"]:
        spec = {**d, "program": "cobra"}
        resolved = _resolve_deadline(profile, spec)
        if resolved:
            deadlines.append(resolved)

    return EligibilityResult(
        program="cobra", status=status,
        monthly_amount=profile.cobra_monthly_premium,
        duration_weeks=18 * 4,
        reasoning_trace=trace, citation_text=citation["text"], citation_url=citation["url"],
        deadlines=deadlines,
    )


# -------- ACA / Medicaid --------
def evaluate_aca_medicaid(profile: UserProfile, ui_result: EligibilityResult | None = None) -> tuple[EligibilityResult, EligibilityResult]:
    """Returns (medicaid_result, aca_result). They're mutually exclusive in practice."""
    rules = _load("aca_medicaid")
    citation = rules["citation"]
    calc = rules["calculation"]
    trace_common: list[str] = []

    # Project annual household income.
    ui_income = (ui_result.weekly_amount or 0) * (ui_result.duration_weeks or 0) if ui_result else 0
    annual = ui_income + profile.other_household_income * 12
    trace_common.append(f"Projected annual household income = UI (${ui_income:,.0f}) + other (${profile.other_household_income*12:,.0f}) = ${annual:,.0f}.")

    fpl_monthly = _fpl_monthly(rules["fpl_monthly_100pct_by_household_size"], profile.household_size)
    fpl_annual = fpl_monthly * 12
    pct_fpl = (annual / fpl_annual * 100) if fpl_annual else 0
    trace_common.append(f"Household of {profile.household_size}: 100% FPL = ${fpl_annual:,.0f}/yr. Income is {pct_fpl:.0f}% of FPL.")

    # Medicaid
    medicaid_trace = trace_common.copy()
    if pct_fpl <= calc["medicaid_magi_adult_pct_fpl"]:
        medicaid_trace.append(f"Income ≤ {calc['medicaid_magi_adult_pct_fpl']}% FPL → likely eligible for NY Medicaid (MAGI).")
        medicaid = EligibilityResult(
            program="ny_medicaid", status="likely_eligible",
            monthly_amount=0,
            reasoning_trace=medicaid_trace,
            citation_text=citation["text"], citation_url=citation["url"],
        )
    else:
        medicaid_trace.append(f"Income > {calc['medicaid_magi_adult_pct_fpl']}% FPL → not Medicaid eligible (MAGI adult).")
        medicaid = EligibilityResult(
            program="ny_medicaid", status="not_eligible",
            reasoning_trace=medicaid_trace,
            citation_text=citation["text"], citation_url=citation["url"],
            not_eligible_reason=f"Income exceeds {calc['medicaid_magi_adult_pct_fpl']}% FPL.",
        )

    # ACA subsidies
    aca_trace = trace_common.copy()
    if calc["aca_subsidy_min_pct_fpl"] <= pct_fpl <= calc["aca_subsidy_max_pct_fpl"]:
        aca_trace.append(f"Income in {calc['aca_subsidy_min_pct_fpl']}-{calc['aca_subsidy_max_pct_fpl']}% FPL band → ACA premium tax credits available.")
        aca_status = "likely_eligible"
    elif pct_fpl < calc["aca_subsidy_min_pct_fpl"]:
        aca_trace.append("Income below 100% FPL → typically routed to Medicaid instead of ACA.")
        aca_status = "needs_review"
    else:
        aca_trace.append(f"Income above {calc['aca_subsidy_max_pct_fpl']}% FPL → ACA available without subsidies.")
        aca_status = "needs_review"

    aca_deadlines = []
    for d in rules["deadlines"]:
        spec = {**d, "program": "aca_marketplace"}
        resolved = _resolve_deadline(profile, spec)
        if resolved:
            aca_deadlines.append(resolved)

    aca = EligibilityResult(
        program="aca_marketplace", status=aca_status,
        reasoning_trace=aca_trace,
        citation_text=citation["text"], citation_url=citation["url"],
        deadlines=aca_deadlines,
    )
    return medicaid, aca


def evaluate_all(profile: UserProfile) -> list[EligibilityResult]:
    """Run every program. Order matters: UI result feeds SNAP and ACA income projection."""
    ui = evaluate_ny_ui(profile)
    cobra = evaluate_cobra(profile)
    snap = evaluate_ny_snap(profile, ui_result=ui)
    medicaid, aca = evaluate_aca_medicaid(profile, ui_result=ui)
    return [ui, cobra, snap, medicaid, aca]
