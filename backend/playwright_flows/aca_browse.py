"""ACA / Medicaid plan browse flow.

Same live → clone pattern as NY UI/SNAP: brief look at the real nystateofhealth.ny.gov
landing, then transition to a cloned plan-browse form for the agent to fill in.
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import date, timedelta
from pathlib import Path

from agent.computer_use_loop import run_agent
from models import AgentEvent, UserProfile

from ._browser import browser_page, resolve_url

LIVE_URL = "https://nystateofhealth.ny.gov/"
CACHED_FILE = "nysoh_landing.html"
CLONE_FORM_PATH = (Path(__file__).parent / "clone_forms" / "aca_browse_clone.html").resolve()


def _facts(profile: UserProfile, projected_annual_income: float) -> str:
    # ZIP code is best-effort — extract trailing 5 digits from city_state_zip if present.
    zip_code = ""
    if profile.applicant_city_state_zip:
        for token in profile.applicant_city_state_zip.split():
            if token.isdigit() and len(token) == 5:
                zip_code = token
                break
    age = ""
    if profile.applicant_dob:
        years = (date.today() - profile.applicant_dob).days // 365
        age = str(years)
    coverage_start = (date.today() + timedelta(days=15)).isoformat()

    return "\n".join([
        f"State: NY",
        f"ZIP code: {zip_code}",
        f"County: (leave blank if unknown)",
        f"Household size: {profile.household_size}",
        f"Adults seeking coverage: {min(profile.household_size, 2)}",
        f"Children seeking coverage: {max(0, profile.household_size - 2)}",
        f"Pregnancy in household: {profile.has_pregnancy}",
        f"Estimated household annual income: ${projected_annual_income:,.0f}",
        f"Primary applicant age: {age}",
        f"Tobacco user: no",
        f"Metal tier preference: silver",
        f"Desired coverage start date: {coverage_start}",
    ])


async def run(profile: UserProfile, projected_annual_income: float = 0) -> AsyncIterator[AgentEvent]:
    facts = _facts(profile, projected_annual_income)

    async with browser_page() as (_browser, _context, page):
        # ---- Live phase: brief look at the real NY State of Health ----
        nav_url = resolve_url(LIVE_URL, CACHED_FILE)
        from_cache = nav_url != LIVE_URL
        yield AgentEvent(
            kind="navigate",
            message=f"{'Replaying cached snapshot' if from_cache else 'Opening'} {nav_url}",
            url=nav_url,
        )
        try:
            await page.goto(nav_url, wait_until="domcontentloaded", timeout=20000)
        except Exception as e:
            yield AgentEvent(kind="error", message=f"Live site failed: {e}. Falling back to clone.")
        else:
            live_objective = (
                "You are showing the user the real NY State of Health landing page so they "
                "recognize where Marketplace plans are browsed. Take 1-2 quick exploratory "
                "actions (scroll or click toward 'Browse plans' / 'Window shop') to "
                "demonstrate the real site, then use stop_for_handoff. The user will be "
                "transitioned to a demo form to see the actual field-fill."
            )
            async for ev in run_agent(page, live_objective, facts, max_steps=3):
                yield ev
                if ev.kind in ("handoff", "error"):
                    break

        # ---- Handoff phase: cloned browse-plans form ----
        clone_url = f"file://{CLONE_FORM_PATH}"
        yield AgentEvent(
            kind="navigate",
            message="DEMO ENVIRONMENT — In production, this lives at nystateofhealth.ny.gov. "
                    "Loading our cloned browse-plans form.",
            url=clone_url,
        )
        await page.goto(clone_url, wait_until="domcontentloaded")

        clone_objective = (
            "Fill every visible field in this NY State of Health 'Browse Plans' form using "
            "only values from the FACTS. For radio buttons, click yes/no. For selects "
            "(metal_tier, tobacco), pick the matching option. Scroll as needed. After "
            "filling everything, use stop_for_handoff when you reach the 'Show available "
            "plans' button. Do NOT click submit — the user will review and click."
        )
        async for ev in run_agent(page, clone_objective, facts, max_steps=20):
            yield ev
            if ev.kind in ("handoff", "done", "error"):
                break

        yield AgentEvent(
            kind="handoff",
            message="Review every field. When you're satisfied, click 'Show available plans'. "
                    "We never submit on your behalf.",
            url=page.url,
        )
