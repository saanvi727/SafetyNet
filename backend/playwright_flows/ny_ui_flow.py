"""NY Unemployment Insurance flow.

Live phase: navigate the real https://unemployment.labor.ny.gov site as far as the
NY.gov / ID.me login wall, with Claude computer use deciding each click.

Handoff phase: once the wall is hit (or USE_CACHED_PAGES=true), we open our cloned
post-login form (clone_forms/ny_ui_clone.html) and the agent fills it from the
profile. We stop one step before Submit and yield a 'handoff' event. The user clicks.
"""
from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from agent.computer_use_loop import run_agent
from models import AgentEvent, UserProfile

from ._browser import browser_page, resolve_url, use_cached_pages

LIVE_URL = "https://unemployment.labor.ny.gov/"
CACHED_FILE = "ny_ui_landing.html"
CLONE_FORM_PATH = (Path(__file__).parent / "clone_forms" / "ny_ui_clone.html").resolve()


def _facts(profile: UserProfile) -> str:
    return "\n".join([
        f"Full name: (placeholder — collect on triage)",
        f"State of residence: NY",
        f"Last day worked: {profile.last_day_worked}",
        f"Job loss date: {profile.job_loss_date}",
        f"Separation type: {profile.separation_type}",
        f"Employer name: {profile.employer_name}",
        f"Employer address: {profile.employer_address}",
        f"Employer EIN: {profile.employer_ein}",
        f"Severance: type={profile.severance_type}, amount=${profile.severance_amount}, weeks={profile.severance_weeks}",
        f"Pay frequency: {profile.pay_frequency}",
        f"Quarterly wages: {profile.quarterly_wages}",
        f"Already filed UI: {profile.already_filed_ui}",
    ])


async def run(profile: UserProfile) -> AsyncIterator[AgentEvent]:
    facts = _facts(profile)

    async with browser_page() as (_browser, _context, page):
        # ---- Live phase (real NY DOL site, or cached snapshot if USE_CACHED_PAGES=true) ----
        nav_url = resolve_url(LIVE_URL, CACHED_FILE)
        from_cache = nav_url != LIVE_URL
        if not use_cached_pages() or from_cache:
            yield AgentEvent(
                kind="navigate",
                message=f"{'Replaying cached snapshot' if from_cache else 'Opening'} {nav_url}",
                url=nav_url,
            )
            try:
                await page.goto(nav_url, wait_until="domcontentloaded", timeout=20000)
            except Exception as e:
                yield AgentEvent(kind="error", message=f"Page load failed: {e}. Falling back to clone.")
            else:
                live_objective = (
                    "Navigate the NY DOL public site toward filing a UI claim. "
                    "Click 'File a Claim' or equivalent. Walk through any pre-login screens, "
                    "filling answers from the facts when asked. STOP when you hit the NY.gov "
                    "or ID.me identity-verification wall. Do not attempt to log in."
                )
                async for ev in run_agent(page, live_objective, facts, max_steps=12):
                    yield ev
                    if ev.kind in ("handoff", "error"):
                        break
        else:
            yield AgentEvent(
                kind="navigate",
                message="USE_CACHED_PAGES=true — skipping live site, going straight to clone form.",
            )

        # ---- Handoff phase (cloned post-login form) ----
        clone_url = f"file://{CLONE_FORM_PATH}"
        yield AgentEvent(
            kind="navigate",
            message="DEMO ENVIRONMENT — In production, this step requires NY's ID.me identity verification. "
                    "Loading our cloned form so the agent can demonstrate field-fill.",
            url=clone_url,
        )
        await page.goto(clone_url, wait_until="domcontentloaded")

        clone_objective = (
            "Fill every field in this NY UI claim form using only values from the facts. "
            "If a field has no fact, leave it blank and call it out in your text. "
            "Scroll as needed to see all fields. After filling everything, STOP without "
            "clicking the Submit button — the user will review and click."
        )
        async for ev in run_agent(page, clone_objective, facts, max_steps=20):
            yield ev
            if ev.kind in ("handoff", "done", "error"):
                break

        # Final explicit handoff (in case agent ended on 'done' without flagging it).
        yield AgentEvent(
            kind="handoff",
            message="Review every field. When you're satisfied, click Submit. "
                    "We never submit on your behalf.",
            url=page.url,
        )
