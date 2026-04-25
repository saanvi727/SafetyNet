"""NY SNAP application packet — modeled on LDSS-4826 layout.

Includes the eligibility determination (the headline), applicant info section,
household composition, income/expenses, document checklist, and submission paths.
"""
from __future__ import annotations

from datetime import date

from models import UserProfile
from rules.evaluator import evaluate_ny_ui, evaluate_ny_snap

from ._pdf import (
    base_styles, callout_box, checklist, field_grid, make_doc, numbered_steps,
    section_header,
)
from io import BytesIO
from reportlab.platypus import HRFlowable, PageBreak, Paragraph, Spacer
from reportlab.lib.units import inch


def generate(profile: UserProfile) -> bytes:
    styles = base_styles()
    buf = BytesIO()
    doc = make_doc(
        buf,
        title="NY SNAP Benefits Application Packet",
        subtitle="Form LDSS-4826 — Application for Supplemental Nutrition Assistance Program (SNAP)",
    )

    # Re-run eligibility deterministically so the packet always reflects the latest profile
    ui_result = evaluate_ny_ui(profile)
    snap = evaluate_ny_snap(profile, ui_result=ui_result)

    story: list = []

    # ---------- Eligibility determination (headline callout) ----------
    if snap.status == "likely_eligible" and snap.monthly_amount:
        determination_html = (
            f"Based on your profile, you appear <b>likely eligible</b> for "
            f"<b>${snap.monthly_amount:,.0f}/month</b> in SNAP benefits under New York's "
            f"Broad-Based Categorical Eligibility (BBCE) rules.<br/><br/>"
            f"This is a Safety Net estimate — your county DSS office determines the "
            f"final amount when they process this application. The questions in this "
            f"packet are what the agency uses to verify."
        )
        story.append(callout_box(
            "ELIGIBILITY DETERMINATION", determination_html, styles, color="accent"))
    elif snap.status == "not_eligible":
        determination_html = (
            f"Based on your profile, you appear <b>not currently eligible</b> for SNAP. "
            f"<br/><b>Reason:</b> {snap.not_eligible_reason}<br/><br/>"
            f"You can still submit this application — eligibility may change if your income drops, "
            f"your household grows, or your shelter costs rise. Re-apply when UI benefits exhaust."
        )
        story.append(callout_box(
            "ELIGIBILITY DETERMINATION", determination_html, styles, color="navy"))
    else:
        determination_html = (
            f"Status: <b>{snap.status.replace('_', ' ')}</b>. "
            f"Your county DSS office will make the final determination."
        )
        story.append(callout_box(
            "ELIGIBILITY DETERMINATION", determination_html, styles, color="navy"))

    story.append(Spacer(1, 14))

    # ---------- Section 1: Applicant information ----------
    story.append(section_header("Section 1 — Applicant Information", styles))
    blank = "_______________________"
    ssn_display = f"XXX-XX-{profile.applicant_ssn_last4}" if profile.applicant_ssn_last4 else blank
    story.append(field_grid([
        ("First Name", profile.applicant_first_name or blank),
        ("Last Name", profile.applicant_last_name or blank),
        ("Date of Birth", str(profile.applicant_dob) if profile.applicant_dob else blank),
        ("Social Security Number", ssn_display),
        ("Mailing Address", profile.applicant_address or blank),
        ("City, State, ZIP", profile.applicant_city_state_zip or blank),
        ("Phone Number", profile.applicant_phone or blank),
        ("Email", profile.applicant_email or blank),
    ], styles, cols=2))
    story.append(Paragraph(
        "<i>Fields with values were extracted from your uploaded documents. Blank fields "
        "fill by hand or in your county's online portal.</i>",
        styles["Small"]))
    story.append(Spacer(1, 10))

    # ---------- Section 2: Household composition ----------
    story.append(section_header("Section 2 — Household Composition", styles))
    composition = profile.household_composition or "(list each person — name, age, relationship)"
    story.append(field_grid([
        ("Household Size", str(profile.household_size)),
        ("Composition", composition),
    ], styles, cols=2))
    story.append(Paragraph(
        "<i>SNAP counts everyone who buys and prepares food together as one household.</i>",
        styles["Small"]))
    story.append(Spacer(1, 10))

    # ---------- Section 3: Income ----------
    story.append(section_header("Section 3 — Monthly Income", styles))
    ui_monthly = (ui_result.weekly_amount or 0) * 4.33 if ui_result.weekly_amount else 0
    story.append(field_grid([
        ("Unemployment Insurance (est.)", f"${ui_monthly:,.0f}/mo"),
        ("Other Household Income", f"${profile.other_household_income:,.0f}/mo"),
        ("Earned Income (wages)", "$0/mo (recently separated)"),
        ("Total Gross Monthly Income", f"${ui_monthly + profile.other_household_income:,.0f}/mo"),
    ], styles, cols=2))
    story.append(Spacer(1, 10))

    # ---------- Section 4: Expenses ----------
    story.append(section_header("Section 4 — Monthly Expenses (for shelter deduction)", styles))
    story.append(field_grid([
        ("Rent or Mortgage", f"${profile.monthly_rent:,.0f}/mo"),
        ("Utilities (heat, electric, water)", f"${profile.monthly_utilities:,.0f}/mo"),
    ], styles, cols=2))
    story.append(Paragraph(
        "<i>Shelter costs above 50% of your net income may qualify for an additional deduction "
        "(capped at $744/mo).</i>", styles["Small"]))
    story.append(Spacer(1, 10))

    # ---------- Section 5: Reasoning trace ----------
    story.append(section_header("Section 5 — How We Calculated Your Estimate", styles))
    for line in snap.reasoning_trace:
        story.append(Paragraph(f"• {line}", styles["Small"]))
    story.append(Spacer(1, 12))

    # ---------- Page break before checklist + submission ----------
    story.append(PageBreak())

    # ---------- Section 6: Documents you'll need ----------
    story.append(section_header("Section 6 — Documents to Bring or Upload", styles))
    story.append(Paragraph(
        "Your county DSS office will ask for these to verify your application:",
        styles["Body"]))
    story.append(Spacer(1, 6))
    story.append(checklist([
        "<b>Proof of identity</b> — driver's license, state ID, passport, or birth certificate",
        "<b>Proof of NY residence</b> — utility bill, lease, or mail from a government agency",
        "<b>Social Security Number</b> for every household member",
        "<b>Proof of income</b> — recent pay stubs (last 30 days), UI determination letter, or self-employment records",
        "<b>Proof of housing costs</b> — current lease or mortgage statement, plus utility bills",
        "<b>Bank statements</b> — most recent month for all accounts (NY waives the asset test for most households via BBCE, but the agency may still ask)",
        "<b>Immigration documents</b> if you are a non-citizen applying for yourself",
        "<b>Medical expense receipts</b> if you are 60+ or disabled — these can increase your benefit",
    ], styles))
    story.append(Spacer(1, 14))

    # ---------- Section 7: How to submit ----------
    story.append(section_header("Section 7 — How to Submit", styles))
    story.append(Paragraph(
        "Pick whichever is most convenient. All three reach the same DSS office.",
        styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(numbered_steps([
        ("Online (fastest, recommended)",
         "Apply at <b>mybenefits.ny.gov</b>. Create an account, complete the application, "
         "and upload the documents above as photos or PDFs. You'll get a case number immediately."),
        ("By mail",
         "Print this packet, complete the blank fields, and mail it with copies of the documents "
         "to your <b>local county Department of Social Services</b>. Find your office at "
         "otda.ny.gov/workingfamilies/dss.asp."),
        ("In person",
         "Walk into your county DSS office during business hours. Bring this packet and original "
         "documents. You can request <b>expedited service</b> at the counter if you have very low "
         "income (less than $150/mo) or low resources — that triggers a 7-day decision."),
    ], styles))
    story.append(Spacer(1, 14))

    # ---------- Section 8: After you apply ----------
    story.append(section_header("Section 8 — What Happens After You Apply", styles))
    story.append(Paragraph(
        "Standard SNAP applications are processed in <b>30 days</b>. Expedited applications are "
        "processed in <b>7 days</b>. You'll typically be scheduled for a phone interview within "
        "the first week — keep your phone available. If approved, your benefits load onto an EBT "
        "card and arrive within a few business days.",
        styles["Body"]))
    story.append(Spacer(1, 12))

    # ---------- Citation footer ----------
    story.append(HRFlowable(width="100%", thickness=0.5, color="#cbd5e1"))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>Citation:</b> {snap.citation_text} — "
        f"<a href='{snap.citation_url}'>{snap.citation_url}</a>",
        styles["Citation"]))
    story.append(Paragraph(
        f"This packet was prepared by Safety Net on {date.today().isoformat()} based on the "
        f"information you provided. Eligibility values current as of October 2025. "
        f"Verify amounts at otda.ny.gov before relying on the estimate.",
        styles["Citation"]))

    doc.build(story)
    return buf.getvalue()
