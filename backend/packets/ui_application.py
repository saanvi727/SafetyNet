"""NY Unemployment Insurance application packet — companion to filing at dol.ny.gov."""
from __future__ import annotations

from datetime import date
from io import BytesIO

from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, PageBreak, Paragraph, Spacer

from models import UserProfile
from rules.evaluator import evaluate_ny_ui

from ._pdf import (
    base_styles, callout_box, checklist, field_grid, make_doc, numbered_steps,
    section_header,
)


def generate(profile: UserProfile) -> bytes:
    styles = base_styles()
    buf = BytesIO()
    doc = make_doc(
        buf,
        title="NY Unemployment Insurance Application Packet",
        subtitle="Companion document for filing your initial UI claim at dol.ny.gov",
    )

    ui = evaluate_ny_ui(profile)
    story: list = []

    # ---------- Eligibility determination (headline callout) ----------
    if ui.status in ("eligible", "needs_review") and ui.weekly_amount:
        wba = ui.weekly_amount
        weeks = (ui.duration_weeks or 26) - 1  # first week unpaid
        total = wba * weeks
        body = (
            f"Based on your wage history, your estimated <b>Weekly Benefit Amount is "
            f"${wba:,.2f}</b> for up to <b>{weeks} payable weeks</b> "
            f"(NY's first week is an unpaid waiting week).<br/><br/>"
            f"Estimated maximum total: <b>${total:,.0f}</b>."
        )
        if ui.status == "needs_review":
            body += (
                "<br/><br/><b>Note:</b> Your separation type may trigger a misconduct "
                "review by NYS DOL. This is not auto-disqualifying — answer all questions "
                "honestly and the agency will adjudicate."
            )
        story.append(callout_box("ELIGIBILITY DETERMINATION", body, styles, color="accent"))
    elif ui.status == "not_eligible":
        story.append(callout_box(
            "ELIGIBILITY DETERMINATION",
            f"Based on your profile, you appear <b>not currently eligible</b> for NY UI. "
            f"<br/><b>Reason:</b> {ui.not_eligible_reason}",
            styles, color="navy"))
    else:
        story.append(callout_box(
            "ELIGIBILITY DETERMINATION",
            f"Status: <b>{ui.status.replace('_', ' ')}</b>.",
            styles, color="navy"))

    story.append(Spacer(1, 14))

    # ---------- Section 1: Identity ----------
    story.append(section_header("Section 1 — Identity (verified at NY.gov login)", styles))
    blank = "_______________________"
    full_name = " ".join(filter(None, [profile.applicant_first_name, profile.applicant_last_name])) or blank
    address_line = ", ".join(filter(None, [profile.applicant_address, profile.applicant_city_state_zip])) or blank
    ssn_display = f"XXX-XX-{profile.applicant_ssn_last4}" if profile.applicant_ssn_last4 else "verified at login"
    story.append(field_grid([
        ("Full Legal Name", full_name),
        ("Date of Birth", str(profile.applicant_dob) if profile.applicant_dob else blank),
        ("Social Security Number", ssn_display),
        ("Mailing Address", address_line),
        ("Phone", profile.applicant_phone or blank),
        ("Email", profile.applicant_email or blank),
    ], styles, cols=2))
    story.append(Paragraph(
        "<i>Fields with values were extracted from your uploaded documents. "
        "Blank fields you'll enter during NY.gov ID verification.</i>",
        styles["Small"]))
    story.append(Spacer(1, 8))

    # ---------- Section 2: Most recent employer ----------
    story.append(section_header("Section 2 — Most Recent Employer", styles))
    story.append(field_grid([
        ("Employer Name", profile.employer_name),
        ("Employer Address", profile.employer_address or ""),
        ("Federal Employer ID (EIN)", profile.employer_ein or ""),
        ("Last Day Worked", str(profile.last_day_worked) if profile.last_day_worked else ""),
        ("Reason for Separation", profile.separation_type or ""),
    ], styles, cols=2))
    story.append(Spacer(1, 8))

    # ---------- Section 3: Severance ----------
    story.append(section_header("Section 3 — Severance Pay", styles))
    sev_amount = f"${profile.severance_amount:,.2f}" if profile.severance_amount else "$0"
    story.append(field_grid([
        ("Severance Type", profile.severance_type or "none"),
        ("Severance Amount", sev_amount),
        ("Severance Weeks (if continuation)", str(profile.severance_weeks or 0)),
    ], styles, cols=2))
    story.append(Paragraph(
        "<i>NY treats lump-sum severance differently from ongoing salary. A one-time payment "
        "generally does not delay your UI start date; weekly continuation above the WBA can.</i>",
        styles["Small"]))
    story.append(Spacer(1, 8))

    # ---------- Section 4: Wage history ----------
    story.append(section_header("Section 4 — Quarterly Wage History (Base Period)", styles))
    qrows: list[tuple[str, str]] = []
    for q, amount in (profile.quarterly_wages or {}).items():
        qrows.append((q, f"${amount:,.2f}"))
    if qrows:
        story.append(field_grid(qrows, styles, cols=2))
    else:
        story.append(Paragraph("No quarterly wages on file.", styles["Body"]))
    story.append(Spacer(1, 8))

    # ---------- Section 5: How we calculated ----------
    story.append(section_header("Section 5 — How We Calculated Your Estimate", styles))
    for line in ui.reasoning_trace:
        story.append(Paragraph(f"• {line}", styles["Small"]))

    story.append(PageBreak())

    # ---------- Section 6: Documents you'll need ----------
    story.append(section_header("Section 6 — Documents and Information to Have Ready", styles))
    story.append(checklist([
        "<b>Social Security Number</b> (entered during NY.gov ID verification)",
        "<b>NY State driver's license or non-driver photo ID</b>",
        "<b>Layoff/separation letter</b> from your most recent employer",
        "<b>Employer's name, address, and Federal EIN</b> for every employer in the last 18 months",
        "<b>Bank routing and account number</b> for direct deposit (entered after agent handoff — agent never fills banking info)",
        "<b>Alien Registration card</b> if not a US citizen",
        "<b>Form SF-8 and SF-50</b> if you were a federal employee",
        "<b>DD-214</b> if you were recently separated from military service",
    ], styles))
    story.append(Spacer(1, 14))

    # ---------- Section 7: How to file ----------
    story.append(section_header("Section 7 — How to File Your Claim", styles))
    story.append(numbered_steps([
        ("File online (recommended)",
         "Go to <b>unemployment.labor.ny.gov</b> and click File a Claim. You'll be asked to verify "
         "your identity through ID.me — Safety Net cannot do this for you. Have your government ID ready."),
        ("File by phone",
         "Call the Telephone Claims Center at <b>1-888-209-8124</b> Monday–Friday, 8am–5pm. "
         "Wait times are usually long; online filing is faster."),
        ("Certify weekly",
         "After your initial claim, you must <b>certify each week</b> at labor.ny.gov/signin or by phone. "
         "Missing a certification means no payment for that week, even if you're eligible."),
    ], styles))
    story.append(Spacer(1, 12))

    # ---------- Section 8: What to expect ----------
    story.append(section_header("Section 8 — What to Expect", styles))
    story.append(Paragraph(
        "After filing, NYS DOL contacts your most recent employer to verify the separation. "
        "If your employer disputes the reason for separation, you'll be scheduled for a fact-finding "
        "interview. Either way, you should receive a determination within 2–3 weeks. The first week "
        "of every claim is an unpaid waiting week — your second week is the first one you can collect on.",
        styles["Body"]))
    story.append(Spacer(1, 12))

    # ---------- Citation footer ----------
    story.append(HRFlowable(width="100%", thickness=0.5, color="#cbd5e1"))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>Citation:</b> {ui.citation_text} — "
        f"<a href='{ui.citation_url}'>{ui.citation_url}</a>",
        styles["Citation"]))
    story.append(Paragraph(
        f"Prepared by Safety Net on {date.today().isoformat()}. WBA values current as of "
        f"October 2025. Final amount determined by NYS DOL.",
        styles["Citation"]))

    doc.build(story)
    return buf.getvalue()
