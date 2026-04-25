# Safety Net

Hackathon project: an agent that helps recently laid-off New Yorkers figure out and prepare benefit applications across NY UI, COBRA, NY SNAP, and ACA/Medicaid in ~15 minutes.

**Core principle: co-pilot, not auto-pilot.** The agent does ~99% of the work, then stops at the submit button. The human reviews and clicks. We never file on someone's behalf.

## Run

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env  # then fill in ANTHROPIC_API_KEY
uvicorn main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev  # http://localhost:5173
```

## Architecture

- **Backend** — FastAPI. Deterministic eligibility (Python). Claude only used for: doc parsing (vision), cross-program conflict reasoning, and the computer-use brain that drives Playwright on real gov sites.
- **Frontend** — React + Vite + Tailwind. No router; single-page state machine.
- **Agent** — Hybrid: Playwright drives the browser; Claude computer use returns the next action from each screenshot. Stops at the final submit; user clicks.

See `TEAMMATES.md` for parallel work packages.
