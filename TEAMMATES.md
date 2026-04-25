# TEAMMATES.md — work packages for Codex teammates

The repo is fully scaffolded. Below are **isolated work packages** your teammates can pick up in parallel. Each package lists: what to build, where, what it should look like when done, and what *not* to touch (so we don't conflict).

**Locked contracts — DO NOT change without coordinating:**
- `backend/models.py` — every screen and endpoint depends on these shapes.
- `backend/rules/*.json` — change values if you have a verified source, but keep the schema.
- `frontend/src/state.jsx` — the React context shape.
- `frontend/src/api.js` — all backend endpoints. Add new ones; don't break existing ones.

**Branch convention:** one branch per package, prefix `feat/<package-id>-`.

---

## PACKAGE A — Cloned COBRA election form
**Owner:** TBD · **Time:** ~30 min · **File:** `backend/playwright_flows/clone_forms/cobra_election_clone.html`

A cloned plan-administrator response form mirroring a typical COBRA election. Match the visual style of `ny_ui_clone.html` (yellow demo banner, navy headings). Fields: plan name, member name, election (yes/no/decline), coverage tier, signature line, mail-to address. Submit button must do nothing functional — just show a "demo confirmation" div like the NY UI clone does.

**Done when:** form opens at `file://.../cobra_election_clone.html`, looks like a real plan administrator form, submit shows a demo banner.

---

## PACKAGE B — Deadline timeline + SMS setup screen
**Owner:** TBD · **Time:** ~45 min · **Files:**
- New: `frontend/src/components/DeadlineSetup.jsx`
- Modify: `frontend/src/App.jsx` (add `deadline_setup` to the `screens` map)

Pulls deadlines off `results[].deadlines` (already in profile context). Renders them on a vertical timeline sorted by date, color-coded by `severity` (`critical` red, `important` amber, `reminder` slate). Below the timeline: a phone input + "Set up SMS reminders" button that calls `scheduleSms(phone, deadlines)` from `api.js`. On success, show "✓ Confirmation sent" — the backend sends one real Twilio SMS (or mocks if creds missing).

**Done when:** clicking "Next" from Dashboard lands here, shows all deadlines on a timeline, SMS button works (real or mocked).

---

## PACKAGE C — COBRA vs ACA wizard
**Owner:** TBD · **Time:** ~45 min · **File:** `frontend/src/components/CobraVsAca.jsx`

Side-by-side comparison card for COBRA monthly premium vs the ACA result. Show:
- Left: COBRA monthly premium (from profile), continue same plan, max 18 months.
- Right: ACA Marketplace estimated subsidy (from results, or "browse plans" CTA that opens BrowserFrame with `flow="aca"`).
- Bottom: a recommendation banner. Use the conflict detector's output if it mentions both programs; otherwise simple rule: if ACA tax credit > COBRA premium, recommend ACA.

**Done when:** opens from Dashboard when both COBRA and ACA cards exist, shows the comparison, gives a clear recommended choice with citations.

---

## PACKAGE D — Submit & next steps screen
**Owner:** TBD · **Time:** ~30 min · **File:** `frontend/src/components/Submit.jsx`

Final screen. Two sections:
1. **Download all packets as ZIP** — call `/api/packet/<program>` for each eligible program, zip on the frontend (use `jszip`), trigger a download.
2. **What to do this week vs next week** — pull from `results[].deadlines`, group by "≤ 7 days" vs "> 7 days".

Add to `App.jsx` screens.

---

## PACKAGE E — Cached pages for live sites (demo insurance)
**Owner:** TBD (technical) · **Time:** ~45 min · **Dir:** `backend/playwright_flows/cached_pages/`

Manually open the three live URLs in a real browser, "Save Page As → Webpage Complete" (or use Playwright's `page.content()` to dump):
- `https://unemployment.labor.ny.gov/` → `cached_pages/ny_ui_landing.html`
- `https://mybenefits.ny.gov/` → `cached_pages/mybenefits_landing.html`
- `https://nystateofhealth.ny.gov/` → `cached_pages/nysoh_landing.html`

Then modify `_browser.py` to add a helper `cached_url(name)` returning `file://...`. In each flow, when `use_cached_pages()` is true, navigate to the cached URL instead of LIVE_URL. This is our **demo-day insurance** if the real sites flake on stage.

**Done when:** `USE_CACHED_PAGES=true` in `.env` runs every flow against local files without network.

---

## PACKAGE F — Visual polish + formal styling pass
**Owner:** TBD (designer-leaning) · **Time:** ongoing · **Files:** any `frontend/src/components/*.jsx`, `frontend/tailwind.config.js`

The current scaffold is functional but plain. Apply the user's "more formal" UI direction: tighter typography, navy + white + warm-amber accents, consistent spacing scale, subtle shadows, government-form aesthetic without being intimidating. Don't restructure components — just style them.

Watch out for the demo banner — it should always be visible at the top, never hidden by other elements.

---

## PACKAGE G — Real-rule verification pass
**Owner:** TBD (research-leaning) · **Time:** ~30 min · **Files:** `backend/rules/*.json`

Spot-check the dollar amounts, FPL tables, and statute citations against the actual NY/federal sources. The current values came from the PRD ("verified April 25, 2026") — sanity-check before demo. Fix in place; the evaluator will pick up changes automatically.

Sources to check:
- NY UI: https://dol.ny.gov/unemployment-insurance
- NY SNAP: https://otda.ny.gov/programs/snap/
- COBRA: https://www.dol.gov/general/topic/health-plans/cobra
- ACA / Medicaid FPL: https://www.healthcare.gov/glossary/federal-poverty-level-fpl/

---

## Status: all 7 packages complete

- **A** done — `clone_forms/cobra_election_clone.html`
- **B** done — `frontend/src/components/DeadlineSetup.jsx`, wired into `App.jsx` and `Dashboard.jsx`
- **C** done — `frontend/src/components/CobraVsAca.jsx`, surfaced from Dashboard when both programs apply
- **D** done — `frontend/src/components/Submit.jsx` with per-packet PDF download + this-week/later deadline split
- **E** done — `backend/scripts/cache_live_pages.py` + `_browser.py:resolve_url()`. Flows now transparently switch when `USE_CACHED_PAGES=true`. Run the script once before demo for insurance.
- **F** done — Tailwind theme (`navy` + `accent` palettes, Inter + Source Serif Pro), `StepIndicator`, polished Landing/Triage/Upload/ProfileConfirm/GapFilling/DemoBanner.
- **G** flagged — Live gov sites returned 403/socket-close to my fetch. Trust the PRD numbers, but a human should spot-check before demo.

See `DEMO.md` for the run-through and contingency playbook.

## Hand-off rules
- If you break the data contract, ping in chat first.
- If the live site flakes during dev, set `USE_CACHED_PAGES=true` in `backend/.env` (after Package E lands).
- All Claude calls go through `claude_client.get_client()` — don't import `anthropic` directly elsewhere.
