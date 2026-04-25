"""COBRA election letter — formal letter format with election form attached."""
from __future__ import annotations

from datetime import date
from io import BytesIO

from reportlab.platypus import HRFlowable, PageBreak, Paragraph, Spacer

from models import UserProfile
from rules.evaluator import evaluate_cobra

from ._pdf import (
    base_styles, callout_box, checklist, field_grid, make_doc, numbered_steps,
    section_header,
)


def generate(profile: UserProfile) -> bytes:
    styles = base_styles()
    buf = BytesIO()
    doc = make_doc(
        buf,
        title="COBRA Continuation Coverage — Election Packet",
        subtitle="Federal COBRA (29 U.S.C. §1161 et seq.) — election letter, form, and instructions",
    )

    cobra = evaluate_cobra(profile)
    today = date.today().isoformat()
    story: list = []

    # ---------- Eligibility callout ----------
    if cobra.status in ("eligible", "needs_review"):
        premium = profile.cobra_monthly_premium
        body = (
            f"Based on your separation type, you are <b>eligible to elect COBRA continuation "
            f"coverage</b>. "
            + (f"Your premium per the notice is <b>${premium:,.2f}/month</b>. " if premium else "")
            + "You have <b>60 days</b> from the later of (loss-of-coverage date, notice date) to "
            "elect, and <b>45 days</b> from election to make your first premium payment.<br/><br/>"
            "<b>Compare to NY Medicaid and the ACA Marketplace before electing</b> — both have "
            "the same 60-day window and may be substantially cheaper or free."
        )
        story.append(callout_box("ELIGIBILITY DETERMINATION", body, styles, color="accent"))
    elif cobra.status == "not_eligible":
        story.append(callout_box(
            "ELIGIBILITY DETERMINATION",
            f"You appear <b>not eligible</b> for COBRA. <br/><b>Reason:</b> {cobra.not_eligible_reason}",
            styles, color="navy"))
    story.append(Spacer(1, 14))

    # ---------- Election letter ----------
    story.append(section_header("Election Letter (sign and mail)", styles))
    story.append(Paragraph(f"<b>Date:</b> {today}", styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f"<b>To:</b> Plan Administrator — {profile.health_plan_name or '[plan name from your COBRA notice]'}",
        styles["Body"]))
    story.append(Paragraph(
        "<b>Address:</b> [from your COBRA notice — fill in by hand]",
        styles["Body"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Dear Plan Administrator,", styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f"I am writing to formally <b>elect COBRA continuation coverage</b> following my separation "
        f"from {profile.employer_name or '[employer]'} on "
        f"{profile.last_day_worked or '[last day worked]'}.",
        styles["Body"]))
    story.append(Paragraph(
        f"My election deadline per the notice is "
        f"<b>{profile.cobra_election_deadline or '[election deadline]'}</b>.",
        styles["Body"]))
    story.append(Paragraph(
        "Please confirm receipt of this election in writing, and provide:",
        styles["Body"]))
    story.append(Spacer(1, 2))
    story.append(checklist([
        "Confirmed coverage start date and identification numbers for myself and any covered dependents",
        "Address and instructions for premium payments",
        "First premium amount and due date",
        "Documentation of any open claims that may be paid retroactively to my coverage start date",
    ], styles))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Sincerely,", styles["Body"]))
    story.append(Spacer(1, 22))
    story.append(field_grid([
        ("Signature", "_______________________"),
        ("Printed Name", "_______________________"),
        ("Date Signed", "_______________________"),
        ("Phone", "_______________________"),
    ], styles, cols=2))

    story.append(PageBreak())

    # ---------- Coverage selection ----------
    story.append(section_header("Coverage Selection", styles))
    story.append(field_grid([
        ("Tier (Self / Self+Spouse / Self+Children / Family)", "_______________________"),
        ("Member ID (from current insurance card)", "_______________________"),
        ("Date of Qualifying Event (last day worked)",
         str(profile.last_day_worked) if profile.last_day_worked else ""),
        ("Coverage Start Date (next day after qualifying event)", ""),
    ], styles, cols=2))
    story.append(Spacer(1, 12))

    # ---------- Documents needed ----------
    story.append(section_header("Documents You'll Need", styles))
    story.append(checklist([
        "<b>Your COBRA notice</b> from the plan administrator (the document that triggered this election)",
        "<b>Your current insurance ID card</b> for the plan member ID",
        "<b>Funds for the first premium</b> — due 45 days after you mail this election",
        "<b>List of covered dependents</b> — name, DOB, relationship for each",
    ], styles))
    story.append(Spacer(1, 14))

    # ---------- How to submit ----------
    story.append(section_header("How to Submit", styles))
    story.append(numbered_steps([
        ("Sign by hand", "Print this packet. Sign the election letter on page 1 in pen — electronic signatures may not be accepted by all plan administrators."),
        ("Mail certified",
         "Mail to the plan administrator address on your COBRA notice. <b>Use USPS Certified Mail with Return Receipt</b> "
         "($4–5) — your postmark must be on or before the election deadline. Keep the receipt as proof."),
        ("Pay first premium within 45 days",
         "Once the plan administrator confirms your election, you have <b>45 days</b> from the election date to pay the first premium. "
         "Coverage is retroactive to the day after your last day of employment, but only takes effect once payment is received."),
    ], styles))
    story.append(Spacer(1, 12))

    # ---------- Watch-outs ----------
    story.append(section_header("Important Considerations", styles))
    story.append(Paragraph(
        "COBRA premiums are typically <b>2-3x what you paid as an active employee</b> because "
        "you now pay the full premium plus a 2% administrative fee. Before electing, check whether "
        "you qualify for free or reduced-cost coverage:",
        styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(checklist([
        "<b>NY Medicaid</b> — likely free if your projected annual income is below 138% FPL",
        "<b>ACA Marketplace with subsidies</b> — premium tax credits available between 100-400% FPL",
        "<b>Spouse's employer plan</b> — losing job-based coverage triggers a Special Enrollment Period",
    ], styles))
    story.append(Paragraph(
        "<i>You can always elect COBRA later within the 60-day window if other options fall through.</i>",
        styles["Small"]))

    # ---------- Citation footer ----------
    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=0.5, color="#cbd5e1"))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>Citation:</b> {cobra.citation_text} — "
        f"<a href='{cobra.citation_url}'>{cobra.citation_url}</a>",
        styles["Citation"]))
    story.append(Paragraph(
        f"Prepared by Safety Net on {today}.",
        styles["Citation"]))

    doc.build(story)
    return buf.getvalue()
