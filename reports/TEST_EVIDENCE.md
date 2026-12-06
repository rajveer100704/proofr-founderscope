# FounderScope — Test evidence (6 Dec 2026)

Everything below was actually executed during this audit. Synthetic data only; all test workspaces created in production were deleted
(read-only DB check afterwards: `profiles = 0`). No email was sent. No secret, token or connection string is recorded here.

Environment: Windows 11, Python 3.14.0 locally (production runs 3.12.7), Node/Next 15, uvicorn 0.47.0. Production: Render free
(`756c6a0` live), Vercel Hobby, Supabase Free (Postgres 17.12, us-west-2).

## 1. Automated suites

| Suite | Command | main (`7b2ea83`) | branch `audit/final-fixes` |
|---|---|---|---|
| Backend | `cd backend && python -m pytest -q` | **76 passed** | **82 passed** (+6 audit regressions) |
| Regression tests without the fixes | `git stash; pytest tests/test_audit_regressions.py` | — | 4 failed, 2 passed (the 2 are guards for unchanged behaviour) — proves the tests catch the defects |
| Frontend unit | `cd frontend && npm test` | **14 passed** | **14 passed** |
| Type check | `npx tsc --noEmit` | clean | clean |
| Lint | `npx eslint src` | clean | clean |
| Production build | `npm run build` | success (first-load JS 103–118 kB per route) | success |
| npm audit | `npm audit` / `--omit=dev` | 0 vulnerabilities | — |
| pip-audit | `pip-audit -r backend/requirements.txt` (scratch venv) | no known vulnerabilities | — |
| bandit | `python -m bandit -q -r app` | 1 low (B105 false positive: header name `X-Workspace-Token`) | — |

No automated test was added for the frontend export-error placement or the mobile grid; both were verified in the browser
(see §5) and by build/type-check/lint. This is a gap.

## 2. Production API probe (`prod_probe.py`, sequential, n = 1 synthetic custom workspace + 1 demo workspace)

44/44 checks passed. (The probe first reported a security-header failure; that was a bug in the probe's case-sensitive header lookup.
`curl -D -` confirmed `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`.)

Checked: health; stats 39/91/220/55 domains; meta; unknown founder → 404; non-integer id → 422; invalid JSON → 422; missing fields → 422;
missing token → 404; forged token → 404; `limit=501` → 422; CORS preflight allowed for `https://proofr-founderscope.vercel.app`, refused
(400, no ACAO) for another origin; custom profile 201; profile without token 404; token never echoed on read; ranked founders with match;
**component points sum = score**; weights sum to 1; save 201; generate draft (7 facts); draft uses profile; regenerate → variant 1; edit
persisted and re-read; test export to own address 200 (`mode=test-only`); other address 403; malformed 422; **founder send 403**; tracker
status `test_prepared`; PATCH status/notes/follow-up; bad status 422; 5 cross-workspace attempts → 404; delete draft 204 → 404 after;
delete workspace 204 → **cannot be reopened (404)**.

CV upload in production (synthetic files): PDF 200 (2.7 s), DOCX 200 (2.2 s), fake PDF 422, 5 MB+ file 413, `.txt` 415.

## 3. Timings (production, sequential, n = 5 each after warm-up, from Windows client in India to Render us-west-2)

| Endpoint | median | min | max |
|---|---|---|---|
| first `/api/health` after idle (cold start) | 28,107 ms (n = 1) | | |
| `/api/health` | 410 ms | 361 | 843 |
| `/api/database/stats` | 381 ms | 374 | 626 |
| `/api/founders?q=ai&limit=20` (no profile) | 390 ms | 381 | 421 |
| `/api/founders/1` | 391 ms | 379 | 423 |
| `/api/startups` | 382 ms | 379 | 399 |
| `/api/founders` ranked for a profile (n = 1) | 1,594 ms | | |
| generate draft (n = 1) | 501 ms | | |

~370 ms of each is network round-trip (health has no work). These are small-sample observations, not a load test. No load test was run against production.

## 4. Rate-limit spoofing

Local: `uvicorn app.main:app --proxy-headers --forwarded-allow-ips=*` with `RATE_LIMIT_CREATES_PER_HOUR=2`:
no XFF → `[201, 201, 429]`; spoofed XFF → `[201, 201, 201]`; spoofed + appended proxy IP → `[201, 201, 201]`.
Production: one `POST /api/demo` with `X-Forwarded-For: 203.0.113.77`; Render's log recorded `203.0.113.77:0 - "POST /api/demo" 201`
(the workspace was deleted immediately). The real client IP is not recorded here.

## 5. Browser (Chrome, empty localStorage for the site, desktop 1280 px)

Landing (live counts 39/91/220/6) → **Explore in demo mode** (~10 s incl. warm-up) → dashboard (3 saved, best matches) → Discover (91) →
founder page (5-component breakdown summing to 80, sourced vs *Not publicly available*, company inbox labelled, 5 citations with quotes)
→ Draft email (facts panel) → **Export test .eml without a profile test address: request 400, error rendered 427 px above the viewport, nothing
visible** → **Send to founder: blocked message shown** → no console errors.

Mobile (390 × 844 same-origin iframe, because the window could not be resized): `scrollWidth` 375–390 on dashboard, founder page, emails,
outreach, profile, database (table scrolls inside its container); **Discover 734 px** (cards 718 px wide). Applying
`grid-template-columns: repeat(1, minmax(0,1fr))` live reduced it to 371 px; the same change is on the branch.

## 6. CV parsing (local, synthetic, PDF + DOCX each)

| CV | name | experience | education | projects | skills | interests (before fix) | after fix |
|---|---|---|---|---|---|---|---|
| A standard | ✓ | 2 entries, companies ✓ | ✓ | 2 ✓ | 6 ✓ | AI, **Education (false)** | AI |
| B unusual headings | ✓ | **0** | **0** | **0** | 4 (vocab fallback) | — | unchanged (limitation) |
| C missing sections | ✓ | 0 (none present) | 0 | 0 | 4 ✓ | — | — |
| D one-line jobs | ✓ | **1 (2nd job merged)** | ✓ | 0 | "Tools: Spark" | Data, **Education (false)** | 2 entries ✓, "Spark" ✓, Data only |

Rejected safely: fake PDF, fake DOCX, empty, truncated PDF, `.txt`, encrypted PDF, blank/scanned PDF, 16-page PDF, DOCX decompression bomb
(61 KB → 60 MB). Parse time 4–55 ms locally. Files are handled in memory only (`await file.read`; no disk writes in `cv_parser.py` or the route).
No logging statements exist in the parse path.

## 7. Matching benchmark (real dataset, 91 founders, synthetic profiles)

| Profile | top 3 (score) | min / median / max | distinct scores |
|---|---|---|---|
| AI-infra strong | Simplismart 93, Simplismart 93, TrueFoundry 86 | 5 / 17 / 93 | 16 |
| Frontend + dev-tools | Appsmith 73, ToolJet 67, SigNoz 55 | 10 / 10 / 73 | 14 |
| Fintech backend (Mumbai) | Cashfree 70, Cashfree 70, Razorpay 60 | 4 / 17 / 70 | 17 |
| Unrelated (chef) | all 10 | 9 / 10 / 10 | 2 |
| Empty profile | all 10 | 9 / 10 / 10 | 2 |
| Skills only: Python | DeepTek 20 … | 10 / 10 / 20 | 3 |
| Preferences only (Mumbai, Seed) | Haptik 8, Neysa 8 | 1 / 2 / 8 | 6 |

Points ≠ score in 0/91 cases. Same-startup founders identical in 32/35 multi-founder startups. Double-count probe: "Python" in skills only →
20; also in experience and projects → 24 (+5 experience). Rankings unchanged after the branch fixes. Ranking 1,001 founder records: 2,547 ms
(one run, local CPU).

## 8. Production database (read-only connection, TLS)

TLSv1.3 in use; Postgres 17.12; size 12 MB; rows startups 39, founders 91, founder_contacts 38, sources 220, all workspace tables 0;
RLS enabled on all 9 tables; **no** table grants to `anon`/`authenticated`; 34 indexes incl. `uq_founder_per_startup`, `uq_saved`,
`uq_outreach`, unique slug/domain/email; 14 foreign keys (cascade; `outreach.draft_id` SET NULL); orphans 0 on every check; duplicate
founders/emails (case-insensitive) 0; contact status: company_general 35 verified + 1 unconfirmed, founder_public 1 verified + 1 unconfirmed;
max_connections 60, 10 in use. Supabase org: Free plan; `founderscope-db` active (NANO, us-west-2); 3 other projects already paused.
Render: Free, Blueprint-managed, live `756c6a0`; env var names AUTO_SEED, CORS_ORIGINS, DATABASE_URL, DEMO_ONLY, PYTHON_VERSION,
WORKSPACE_TTL_DAYS (values not read; behaviour confirms DEMO_ONLY=false and exact CORS; TTL=7 and AUTO_SEED=true per Blueprint, which
reports in sync). Render log window loaded in the dashboard (24 h): status codes 200/201/204 only, no error lines; the viewer only renders
recent lines, so this is partial.

## 9. Dataset claim re-check (random sample, seed 20261206, 30 of 258 eligible claims)

Checked by fetching each cited page (independent sub-agent; public pages only):
**24 supported · 3 partially supported · 0 unsupported · 3 source unavailable (HTTP 403 to the fetcher)**.
Mix: 16 startup facts, 9 founder identity/designation, 5 published contacts (all 5 addresses present on the page). Details and proposed
corrections: `LIMITATIONS_REGISTER.md`. Founder-background claims without their own URL were not eligible for this sample.

## 10. Documents and links

GitHub repo, Vercel site, API `/docs`, Google Doc (edit link and anonymous `export?format=txt`): all HTTP 200 without sign-in.
Full git history scan: no secrets (only the placeholder `postgresql://USER:PASSWORD@HOST`), no phone numbers, single no-reply author identity.
