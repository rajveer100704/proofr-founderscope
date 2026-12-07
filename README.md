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
| Discover | Search founder/startup/keyword; filter by sector, city, stage and email type (founder-published vs company inbox only); sort by match/name/startup; save founders |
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
**39 Indian startups · 91 founders (85 with a sourced background) · 288 citations across 71 domains · 38 published contact addresses.**
Of those addresses, **36 are shared company inboxes** (e.g. `hello@`, `contact@`) and only **2 are founder-published** (both SigNoz).
A company inbox is always labelled *Company inbox only* and never presented as a founder's email. One of the two founder addresses
(`ankit@signoz.io`) is marked *Public source, unconfirmed* because the page's link points to a different address.
Every startup and founder has a source URL and an evidence quote (checked automatically). Unknown values stay blank. No email address was guessed.
An independent re-check of a **random sample of 26 claims** (not the whole dataset) found 25 supported and 1 partially supported (already flagged): see [data/AUDIT.md](data/AUDIT.md).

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
[METHODOLOGY.md §2](METHODOLOGY.md#2-data-sourcing) and `backend/app/models.py`.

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
| `CORS_ORIGINS` | backend | `http://localhost:3000,http://127.0.0.1:3000` (exact origins) |
| `CORS_ORIGIN_REGEX` | backend | unset (optional extra origins, e.g. your own Vercel previews) |
| `DEMO_ONLY` | backend | `false` (`true` disables custom profiles and CV upload; for deployments without a persistent database) |
| `WORKSPACE_TTL_DAYS` | backend | `0` = keep (public deployment: `7`) |
| `RATE_LIMIT_CREATES_PER_HOUR` / `RATE_LIMIT_PARSES_PER_HOUR` | backend | `30` / `30` per IP |
| `TRUSTED_PROXY_CIDRS` | backend | Cloudflare's published ranges: proxy hops skipped (with non-public hops) when reading the client IP from `X-Forwarded-For`; `none` = non-public hops only |
| `MAX_PDF_PAGES` | backend | `15` |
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
cd backend  && python -m pytest -q        # 92 tests: matching, data validation, background citations, dedupe, contacts, email, API, CV upload, workspace isolation, expiry, rate-limit client IP
cd frontend && npm test                   # 14 tests: API client + components
cd frontend && npm run build              # type-check + lint + production build
```

## Deployment (free tiers)
1. **Backend on Render:** New → Blueprint → this repo (uses [`render.yaml`](render.yaml), free plan). Set `CORS_ORIGINS` to the exact
   Vercel URL (no trailing slash).
   - **Database:** workspaces need PostgreSQL, because the free Render disk is ephemeral. Production uses a free Supabase project through
     its IPv4 **session pooler** (port 5432, `sslmode=require`). Set `DATABASE_URL` in the Render dashboard only; it is never committed.
     Tested live: workspaces survive restarts, and a 7-day inactivity TTL purges idle ones.
   - **Dataset:** the founder dataset is in the repo and is imported automatically whenever the database is empty.
   - **`DEMO_ONLY`:** production runs `false` (custom profiles and CV upload). Use `true` on any deployment without a persistent database.
2. **Frontend on Vercel:** import the repo, set **Root Directory = `frontend`** (framework preset Next.js, default build command), add
   `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com` *before* the first build (it is baked in at build time), deploy.
3. Open the Vercel URL and click **Explore in demo mode**. The free Render service may take 30–60 s to wake up.

## Safety and privacy
- FounderScope **cannot email founders.** Test exports go only to the test address saved in your own profile, and addresses belonging to
  startups in the database (or on their domains) are refused server-side.
- Uploaded CVs are parsed in memory and discarded. Only the fields you confirm are stored.
- **Workspace isolation without accounts:** each workspace gets a secret token (shown to the browser once, stored server-side only as a
  SHA-256 hash). Every workspace endpoint checks it, and other workspaces' ids return 404. You can delete your workspace from *My profile*.
  This isolates anonymous workspaces; it is not a login system. Workspaces inactive for 7 days are deleted automatically.
- Research used public pages only. No LinkedIn or login-walled scraping, no pattern-guessed emails.

## Known limitations
Contacts are sparse (2% of founders have a self-published email). Coverage skews to Bengaluru and well-documented companies.
Matching is keyword/concept based. Drafts are templated rather than LLM-fluent. There are no user accounts (token-isolated anonymous workspaces).
The free-tier backend sleeps when idle, and a free Supabase project pauses after a week without database activity. Details and roadmap: [METHODOLOGY.md §8–9](METHODOLOGY.md#8-limitations-and-trade-offs).
