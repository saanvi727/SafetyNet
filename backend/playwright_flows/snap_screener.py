"""NY SNAP screener flow.

Same live → clone pattern as NY UI: open mybenefits.ny.gov for the agent to demonstrate
"this is the real site" (~3 steps), then transition to our cloned screener form so the
agent can fill it from the user's profile and stop at submit. The user sees exactly
what to enter on the live site without us ever touching their account.
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from agent.computer_use_loop import run_agent
from models import AgentEvent, UserProfile

from ._browser import browser_page, resolve_url, use_cached_pages

LIVE_URL = "https://mybenefits.ny.gov/"
CACHED_FILE = "mybenefits_landing.html"
CLONE_FORM_PATH = (Path(__file__).parent / "clone_forms" / "snap_screener_clone.html").resolve()


def _facts(profile: UserProfile) -> str:
    full_name = " ".join(filter(None, [profile.applicant_first_name, profile.applicant_last_name])) or "[applicant name]"
    return "\n".join([
        f"State: NY",
        f"First name: {profile.applicant_first_name or ''}",
        f"Last name: {profile.applicant_last_name or ''}",
        f"Full name: {full_name}",
        f"Address: {profile.applicant_address or ''}",
        f"City, state, ZIP: {profile.applicant_city_state_zip or ''}",
        f"Phone: {profile.applicant_phone or ''}",
        f"Household size: {profile.household_size}",
        f"Household composition: {profile.household_composition or 'self only' if profile.household_size == 1 else 'multi-person household'}",
        f"Monthly rent: ${profile.monthly_rent}",
        f"Monthly utilities: ${profile.monthly_utilities}",
        f"Other monthly household income: ${profile.other_household_income}",
        f"Estimated UI monthly income: $0 (enter weekly × 4.33 if you have a UI estimate)",
        f"Earned income (wages this month): $0 (recently laid off)",
        f"Has chronic condition: {profile.has_chronic_condition}",
        f"Pregnancy in household: {profile.has_pregnancy}",
        f"Citizen or eligible non-citizen: yes",
        f"Job loss date: {profile.job_loss_date}",
    ])


async def run(profile: UserProfile) -> AsyncIterator[AgentEvent]:
    facts = _facts(profile)

    async with browser_page() as (_browser, _context, page):
        # ---- Live phase: brief exploration of the real mybenefits.ny.gov ----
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
                "You are showing the user the real NY mybenefits.ny.gov landing page so "
                "they recognize where the SNAP screener lives. Take 1-2 quick exploratory "
                "actions (scroll or click toward AM I ELIGIBLE / SNAP) to demonstrate the "
                "real site, then use stop_for_handoff. The user will be transitioned to a "
                "demo form to see the actual field-fill."
            )
            async for ev in run_agent(page, live_objective, facts, max_steps=3):
                yield ev
                if ev.kind in ("handoff", "error"):
                    break

        # ---- Handoff phase: cloned screener form (this is where the actual fill happens) ----
        clone_url = f"file://{CLONE_FORM_PATH}"
        yield AgentEvent(
            kind="navigate",
            message="DEMO ENVIRONMENT — In production, this lives at mybenefits.ny.gov. "
                    "Loading our cloned screener so the agent can demonstrate field-fill.",
            url=clone_url,
        )
        await page.goto(clone_url, wait_until="domcontentloaded")

        clone_objective = (
            "Fill every visible field in this NY SNAP eligibility screener using only "
            "values from the FACTS. For radio buttons, click the option that matches "
            "(yes/no). Scroll as needed to see all fields. After filling everything, "
            "use stop_for_handoff when you reach the 'See if I'm eligible' button. "
            "Do NOT click that submit button — the user will review and click."
        )
        async for ev in run_agent(page, clone_objective, facts, max_steps=20):
            yield ev
            if ev.kind in ("handoff", "done", "error"):
                break

        # Final explicit handoff (in case the agent ended on 'done' without flagging)
        yield AgentEvent(
            kind="handoff",
            message="Review every field. When you're satisfied, click 'See if I'm eligible'. "
                    "We never submit on your behalf.",
            url=page.url,
        )
