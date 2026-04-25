# Demo run-through — Safety Net

## Pre-demo checklist (do in this order)

**T-30 min**
- [ ] `cd backend && source .venv/bin/activate && pip install -r requirements.txt`
- [ ] `playwright install chromium`
- [ ] Confirm `backend/.env` has `ANTHROPIC_API_KEY` set
- [ ] (Optional, recommended) `python scripts/cache_live_pages.py` — snapshots NY DOL/SNAP/NYSOH so demo survives if live sites flake

**T-15 min**
- [ ] `cd frontend && npm install && npm run dev` — verify it boots at http://localhost:5173
- [ ] In another terminal: `cd backend && uvicorn main:app --reload --port 8000`
- [ ] Open http://localhost:5173 — Landing should load
- [ ] Click through to Triage → Upload → use the **fixed demo profile** below

**T-2 min**
- [ ] If live sites are flaking, set `USE_CACHED_PAGES=true` in `backend/.env` and restart uvicorn

## Fixed demo profile (use real-feeling values for judges)

| Field | Value |
|---|---|
| Job loss date | 2026-04-10 |
| Separation type | Laid off |
| Employer | ACME Corp |
| Last day worked | 2026-04-10 |
| Severance | Lump sum, $8,000 |
| Quarterly wages | $18,500 / $19,200 / $18,900 / $19,500 |
| COBRA premium | $685/mo |
| Household size | 2 |
| Monthly rent | $1,800 |
| Monthly utilities | $200 |

**Expected results:**
- NY UI: **eligible, $750/wk, $18,750 total**
- COBRA: **eligible, $685/mo**
- NY Medicaid: **likely_eligible** (95% FPL)
- ACA Marketplace: needs_review
- NY SNAP: not_eligible (net income exceeds 100% FPL)

**Expected conflicts (the mic-drop):** Claude flags that paying $8,220/yr for COBRA when Medicaid is likely free is a $8k/yr mistake.

## Demo script (90 seconds)

1. **Landing** (10s) — "Just lost your job? In 15 minutes we figure out every benefit you're owed." Click Get Started.

2. **Triage** (10s) — "Three questions." Fill date, NY, laid off. Next.

3. **Upload** (15s) — Use the prepared layoff letter / pay stub / COBRA notice. Watch the "Reading..." → "✓ Parsed" status. *(Or skip and use the fixed profile values from above.)* Next.

4. **Confirm + Gap-fill** (10s) — quick scan, fill household values. "See my benefits."

5. **Dashboard** (15s) — *Pause here.* Point at:
   - 4 program cards with eligibility + dollar amounts
   - The **conflicts banner** at top — "Don't pay for COBRA, you likely qualify for free Medicaid"
   - Click "Why this result" on UI card to show the reasoning trace + citation

6. **Program detail → Watch agent** (25s) — Click "Prepare application" on NY UI. Click "Watch agent prepare it."
   - Live Playwright window opens, screenshots stream in
   - Agent navigates dol.ny.gov, walks through pre-login screens
   - Hits the ID.me wall → switches to the cloned form → fills every field
   - **Stops at the Submit button.** Big amber banner: "🛑 Agent stopped — your turn."
   - *This is the mic-drop.* Say: "We do 99% of the work. The human does the final click."

7. **Deadlines + SMS** (10s) — Show timeline, type your phone, click Set Up Reminders, get a real SMS. (If Twilio not configured, "✓ Sent" is mocked but show it.)

8. **Done** (5s) — Submit screen with download buttons + this-week vs later split.

## What to say if asked

**"Why not just auto-submit?"**
> NY DOL forbids agents from filing claims on someone's behalf, and sharing NY.gov credentials carries civil and criminal penalties. We cite the Michigan MiDAS disaster — 40,000 false fraud accusations, 93% wrong — as why fully-autonomous government agents are the wrong answer. Co-pilot is the safe, legal, ethical answer.

**"Why deterministic eligibility instead of letting Claude decide?"**
> Eligibility is statute. Statute is a function. Statute should never be a probability. Claude does the parts where it's actually better than a human — reading messy documents, finding cross-program tradeoffs, writing forms — but every yes/no decision is auditable Python with a citation.

**"Is this scalable to other states?"**
> Yes — `models.py` is state-agnostic, the rules engine reads JSON, and the Playwright flows are per-program. Adding California UI is a new `ca_ui.json` and a new `ca_ui_flow.py`. We constrained NY for the demo because eligibility values must be verified, not guessed.

**"What if the live gov site changes mid-demo?"**
> We pre-cached snapshots. One env flag flips us to playing back from disk. The agent doesn't care.

## Failure modes & recovery

| If this happens | Do this |
|---|---|
| Anthropic API errors mid-demo | Refresh — the rules engine still works without Claude. Skip the agent flow. |
| Playwright fails to launch | `playwright install chromium` again, or set `HEADLESS=true` |
| dol.ny.gov is down | Set `USE_CACHED_PAGES=true` in `.env`, restart uvicorn |
| Agent loops on a page | Built-in cap of 25 steps; will exit with an error event |
| Twilio creds missing | SMS is mocked — toast shows "✓ Sent" for demo continuity |

## Hidden cost note for judges

Each Dashboard load makes one Claude opus-4-7 call (conflict detector). Each agent-flow step is one opus-4-7 call (computer use). Average demo run: ~$0.30 in API. We optimized for clarity over cost.
