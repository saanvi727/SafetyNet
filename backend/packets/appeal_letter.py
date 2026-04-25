"""NY UI appeal letter — formal appeal to NYS DOL Appeal Board."""
from __future__ import annotations

from datetime import date
from io import BytesIO

from reportlab.platypus import HRFlowable, Paragraph, Spacer

from models import UserProfile

from ._pdf import base_styles, callout_box, field_grid, make_doc, section_header


def generate(profile: UserProfile) -> bytes:
    styles = base_styles()
    buf = BytesIO()
    doc = make_doc(
        buf,
        title="NY UI Determination — Appeal Letter",
        subtitle="Formal appeal to the NYS Department of Labor Appeal Board",
    )
    today = date.today().isoformat()
    story: list = []

    story.append(callout_box(
        "DEADLINE",
        "You have <b>30 days</b> from the date on the determination notice to file this appeal "
        "(NY Labor Law §621). Mail this letter so it is postmarked before that deadline.",
        styles, color="accent"))
    story.append(Spacer(1, 14))

    story.append(section_header("Appeal Letter", styles))
    story.append(Paragraph(f"<b>Date:</b> {today}", styles["Body"]))
    story.append(Paragraph("<b>To:</b> NYS Department of Labor — Appeal Board", styles["Body"]))
    story.append(Paragraph("<b>Address:</b> PO Box 15131, Albany, NY 12212-5131", styles["Body"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Re: Appeal of Unemployment Insurance Determination", styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph("To Whom It May Concern,", styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "I am formally appealing the recent determination on my unemployment insurance claim. "
        "I respectfully request a hearing before an Administrative Law Judge.",
        styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph("<b>Reason for appeal:</b>", styles["Body"]))
    story.append(Paragraph(
        profile.denial_text or "[Describe why the determination is incorrect — be specific. "
        "Reference the section of the determination you disagree with and the facts that support your appeal.]",
        styles["Body"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Sincerely,", styles["Body"]))
    story.append(Spacer(1, 22))
    story.append(field_grid([
        ("Signature", "_______________________"),
        ("Printed Name", "_______________________"),
        ("Claim ID Number", "_______________________"),
        ("Date Signed", "_______________________"),
        ("Phone", "_______________________"),
        ("Mailing Address", "_______________________"),
    ], styles, cols=2))

    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=0.5, color="#cbd5e1"))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "<b>Citation:</b> NY Labor Law §621 — appeal must be filed within 30 days of the determination notice.",
        styles["Citation"]))
    story.append(Paragraph(
        f"Prepared by Safety Net on {today}.",
        styles["Citation"]))

    doc.build(story)
    return buf.getvalue()
