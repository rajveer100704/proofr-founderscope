# FounderScope

**India-first founder intelligence and outreach workspace.** FounderScope finds relevant Indian startup founders for your background, shows
*why* each one matches, drafts outreach that only states sourced facts, and tracks what happens next, with no paid APIs.

> Built for the Proofr Founding Full-Stack Tech Internship. Full write-up: **[METHODOLOGY.md](METHODOLOGY.md)**.

![Landing](docs/screenshots/01-landing.png)

## The problem
Cold outreach fails when it targets the wrong people, flatters with invented details, or uses guessed email addresses.
Mapped shows the right workflow. FounderScope rebuilds it around a **hand-sourced database of Indian startups** where every claim has a
source, plus **explainable matching** and **hallucination-proof drafting**.

## Features
| Module | What works |
|---|---|
| Landing & demo mode | One click creates an isolated workspace with a clearly labelled **fictional** sample profile. No account needed. |
| Dashboard | Live database counts: startups, founders, saved, drafts, outreach, follow-ups due, top matches, recent activity |
| Profile & CV | PDF/DOCX upload parsed locally (PyMuPDF / python-docx) into an **editable** draft; manual entry; type, size and magic-byte validation; files never stored |
| Discover | Search founder/startup/keyword; filter by sector, city, stage, email availability; sort by match/name/startup; save founders |
| Founder page | "Why this founder matches your profile" breakdown; sourced vs. *not publicly available* fields; contacts with verification checks; every source with evidence quote, date and reviewer notes |
| Matching engine | Deterministic: 30% skills · 25% domain · 20% product · 15% experience · 10% location/role, with matched keywords per component |
| Email workspace | Generate, regenerate (variants), edit, preview, save, copy; **facts-used panel**; export a `[TEST]` `.eml`/`mailto:` to *your own* address only; founder sending is blocked |
| Outreach tracker | Statuses (Saved → Draft → Test prepared → Test sent → Contacted (manual) → Replied → Follow-up → Closed), notes, follow-up dates, search and filters |
| Database & sources | Distribution by sector/city/stage, honest contact-coverage numbers, startup table with primary sources, full JSON export |

| Discover | Founder profile |
|---|---|
| ![Discover](docs/screenshots/03-discover.png) | ![Founder](docs/screenshots/04-founder-profile.png) |
| **Email workspace** | **Outreach tracker** |
| ![Email](docs/screenshots/05-email-workspace.png) | ![Tracker](docs/screenshots/06-outreach-tracker.png) |
| **Dashboard** | **Database & sources** |
| ![Dashboard](docs/screenshots/02-dashboard.png) | ![Database](docs/screenshots/07-database.png) |

*Screenshots are of the running production build, in demo mode with the fictional sample profile.*

## The data
**39 Indian startups · 91 founders · 220 citations across 55 domains · 38 published contact addresses** (36 company inboxes, 2 founder-published).
Every startup and founder has a source URL and an evidence quote. Unknown values stay blank. No email address was guessed.
An independent re-check of a random sample found 25 of 26 claims fully supported and 1 partially supported (already flagged): see [data/AUDIT.md](data/AUDIT.md).

| Path | Contents |
|---|---|
| `data/research/batch_*.json` | Raw research output (per-claim URLs + evidence) |
| `backend/scripts/build_dataset.py` | Merge + documented curation decisions (exclusions, conflict notes, confidence overrides) |
| `data/startups_india.json` | The published dataset (importer format) |
| `data/demo_profile.json` | Fictional demo profile |

## Tech stack
- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS 4, lucide-react
- **Backend:** Python, FastAPI, Pydantic 2, SQLAlchemy 2, PyMuPDF, python-docx
- **Database:** SQLite by default (zero config); any SQLAlchemy URL, e.g. Supabase Postgres, via `DATABASE_URL`
- **Tests:** pytest (backend), Vitest + Testing Library (frontend)
- **No LLM, no paid API at runtime.**

## Architecture
```
Next.js (Vercel) ──JSON──▶ FastAPI (Render) ──SQLAlchemy──▶ SQLite | Postgres
                              ├─ matching.py        explainable score
                              ├─ email_gen.py       fact-grounded drafts + .eml
                              ├─ cv_parser.py       local PDF/DOCX parsing
                              ├─ contact_validation.py
                              └─ importer.py        validated JSON/CSV import + dedupe  ◀── data/startups_india.json (auto-seed)
```

## Database design
`startups` 1─* `founders` 1─* `founder_contacts` (founder_id NULL = company inbox) · `sources` (per startup, optionally per founder)
· workspace tables `profiles`, `saved_founders`, `email_drafts`, `outreach`, `activities`. Full field list in
[METHODOLOGY.md §3](METHODOLOGY.md#3-india-startup-database) and `backend/app/models.py`.

## Local setup
Requirements: Python 3.12+ and Node 20+.

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000              # creates founderscope.db and seeds 39 startups on first run
# API docs: http://localhost:8000/docs

# 2. Frontend (new terminal)
cd frontend
cp .env.example .env.local                             # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev                                            # http://localhost:3000 → "Explore in demo mode"
```

### Environment variables
See [.env.example](.env.example).
| Variable | Where | Default |
|---|---|---|
| `DATABASE_URL` | backend | `sqlite:///backend/founderscope.db` |
| `CORS_ORIGINS` | backend | `http://localhost:3000,http://127.0.0.1:3000` (`*.vercel.app` is always allowed) |
| `AUTO_SEED` | backend | `true`: import the dataset when the DB is empty |
| `MAX_UPLOAD_BYTES` | backend | `5242880` |
| `NEXT_PUBLIC_API_URL` | frontend | `http://localhost:8000` |

### Data commands
```bash
cd backend
python scripts/build_dataset.py                         # rebuild data/startups_india.json from data/research/
python -m app.importer ../data/startups_india.json --dry-run   # validate only
python -m app.importer path/to/new_batch.json           # add records (JSON or CSV); duplicates skipped and reported
```
To reset the local database, delete `backend/founderscope.db` and restart the API.

## Tests
```bash
cd backend  && python -m pytest -q        # 36 tests: matching, data validation, dedupe, contacts, email, API, CV upload
cd frontend && npm test                   # 11 tests: API client + components
cd frontend && npm run build              # type-check + lint + production build
```

## Deployment (free tiers)
1. **Backend on Render:** New → Blueprint → this repo (uses [`render.yaml`](render.yaml)). After the first deploy, set `CORS_ORIGINS`
   to your Vercel URL. Optional: set `DATABASE_URL` to a free Supabase Postgres connection string so user workspaces survive restarts
   (the seed data reloads automatically either way).
2. **Frontend on Vercel:** import the repo, set **Root Directory = `frontend`**, add `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com`, deploy.
3. Open the Vercel URL and click **Explore in demo mode**. The free Render service may take 30–60 s to wake up.

## Safety and privacy
- FounderScope **cannot email founders.** Test exports go only to the test address saved in your own profile, and addresses belonging to
  startups in the database (or on their domains) are refused server-side.
- Uploaded CVs are parsed in memory and discarded. Only the fields you confirm are stored.
- Research used public pages only. No LinkedIn or login-walled scraping, no pattern-guessed emails.

## Known limitations
Contacts are sparse (2% of founders have a self-published email). Coverage skews to Bengaluru and well-documented companies.
Matching is keyword/concept based. Drafts are templated rather than LLM-fluent. There is no authentication (workspace id in localStorage).
The free-tier backend sleeps and has an ephemeral disk. Details and roadmap: [METHODOLOGY.md §11–12](METHODOLOGY.md#11-limitations-and-trade-offs).
