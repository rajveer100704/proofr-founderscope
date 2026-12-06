# FounderScope — Final assignment audit

**Date:** 6 Dec 2026 · **Deadline:** Mon 7 Dec 2026, 6 PM IST
**Audited:** `main` at `7b2ea83` (docs) with backend `756c6a0` live on Render, the Vercel production site, the Supabase database, the
public Google Doc, and the local `SUBMISSION.md`.
**Fixes:** local branch `audit/final-fixes` (3 commits on top of `7b2ea83`). **Not pushed, merged or deployed.**
Companion files: `ASSIGNMENT_REQUIREMENT_MATRIX.csv`, `LIMITATIONS_REGISTER.md`, `TEST_EVIDENCE.md`.

## 1. Executive assessment

The product works end to end in production. A fresh visitor can run the whole Mapped-style workflow: create a profile (demo, form, or
PDF/DOCX CV), get a ranked list of Indian founders with an explained score, open a sourced founder page, draft and edit an email,
export a test, and track the outreach. The engineering is careful and isolation works:
- workspace isolation held under 23 cross-workspace attempts (5 in production, 18 in the existing tests);
- the production database is clean and locked down;
- dependencies show no known vulnerabilities;
- founder sending is blocked in both the API and the UI.

The dataset is genuinely sourced. A fresh random re-check found **0 unsupported claims in 30**.

This audit found problems that matter for grading:

1. **The methodology doesn't follow the brief's structure.** The brief says "Use these headings, in this order" (nine headings). The live
   Google Doc and repo use 14 different section titles. The content is mostly there, but under the wrong headings. Its numbered lists
   also keep counting across sections (4.–7., 8.–12.).
2. **Two explicit email questions are only partly answered:** *how you would check that addresses work*, and *what that costs per 1,000
   founders*.
3. **A draft stated something untrue.** The first demo draft said Appsmith's space is "AWS". AWS was only an implied concept from the
   startup's sector, not something its sourced text says. That cuts against the product's core claim of only saying what it can source.
4. **The demo test export fails silently.** It returns 400 because the demo profile has no test address, and the error renders off-screen.
5. **The Discover page overflows on phones.**
6. **The CV parser has false positives.** "Education" is detected as an interest on almost every CV, and two one-line jobs merge into one.
7. **The free Supabase project will pause after about a week without database activity,** which takes the whole app down. Nothing keeps
   it awake today.
8. **The rate limit can be bypassed** by sending a fake `X-Forwarded-For` header (abuse control only; no data exposure).
9. **The submission form isn't ready.** Your personal fields in `SUBMISSION.md` are still unfilled.

Items 1–7 are fixed or mitigated on the branch, with 6 regression tests. Merging and deploying them, and updating the Google Doc, need
your approval.

## 2. Original assignment requirements

Source: the Proofr brief Google Doc (`1JuEJyxv…`, read via its public export; the original build prompt in this workspace links it).
Explicit requirements:
- **Workflow:** add your background (CV or profile plus answers; extract education, past companies, skills, interests) → ranked people
  with role, company and reason → profile view with experience and background → short personalised email from what the user and the
  person have in common, which the user reviews, edits and then sends (a test send to yourself is enough) → track outreach.
- **Data:** your own database of Indian startups you would want to work at, sourced yourself. Explain how you would find founder emails,
  how you would check that they work, and what that would cost per 1,000 founders. A real sample matters more than size.
- **Constraints:** no API keys needed; open-source or free tools; frugal; no keys in the repo; respect site terms; don't email real
  founders; the work must be your own.
- **Deliverables:** a hosted link or GitHub with setup steps; a repo with a README; a Google Doc open to anyone with the link, using
  **nine headings in a fixed order**; a short database note; optional beyond-the-product ideas; personal details and hours.
- **Evaluation:** a working tool end to end, judgment (the Doc), data and founder emails, engineering and frugality, plus brownie points
  for product thinking and UI/UX.

## 3. Requirement-by-requirement status (summary; full matrix in the CSV)

| Requirement | Status | Key evidence |
|---|---|---|
| Working cold-email tool, end to end | PASS | Production walkthrough; 44/44 API checks |
| CV/profile input | PASS | Production PDF/DOCX parse 200; custom profile 201 |
| Extracts education, companies, skills, interests | PARTIAL | False "Education" interest; one-line jobs merged (fixed on branch); unusual headings not parsed |
| Ranked people with role, company, reason | PASS | Points sum to the score 91/91; benchmark ranks are sensible |
| Profile view: experience and background | PARTIAL | Background sourced for 45/91 founders only |
| Personalised email from common ground | PARTIAL | Untrue sector-implied "AWS" sentence (fixed on branch) |
| Review and edit | PASS | Edits persist and re-read |
| Send / test send to yourself | PARTIAL | Server policy correct; .eml/mailto by design; demo export fails silently (fixed on branch) |
| Track outreach | PASS | Status, notes, follow-ups persist |
| Own database of Indian startups | PASS | 39/91/220/38; 0 orphans or duplicates; 30-claim re-check: 24 supported, 3 partial, 0 unsupported, 3 unavailable |
| How to find emails | PASS | Clear hierarchy, no guessing |
| How to check they work | PARTIAL | Not explicit in the live Doc (added on branch) |
| Cost per 1,000 founders | PARTIAL | Hours given, no explicit per-1,000 line (added on branch) |
| No API keys; free tools; frugal | PASS | ₹0; no runtime API calls |
| No keys in repo | PASS | Full history scan clean |
| No emailing founders / respect terms | PASS | 403 in API and UI; no SMTP code |
| Hosted + README | PASS | All links 200; cold start 28 s |
| Google Doc open with link | PASS | Anonymous export 200 |
| **Doc uses the nine headings in order** | **FAIL** | 14 different titles (restructured on branch; the Doc itself still needs updating) |
| Beyond the product (add, scale, direction) | PARTIAL | Roadmap only; scale section added on branch; product direction is for you to write |
| Personal details / hours | NOT VERIFIED | `[YOU]` fields still unfilled |

## 4. Architecture overview

```mermaid
flowchart LR
  U[Browser] -->|HTTPS| V[Next.js 15 on Vercel<br/>static pages + client components<br/>workspace id + token in localStorage]
  V -->|JSON, X-Workspace-Token| R[FastAPI on Render free<br/>uvicorn --proxy-headers]
  subgraph API[backend/app]
    R --> RT[routers: data · profiles · emails · outreach]
    RT --> AU[auth.py: SHA-256 token check, TTL purge, in-memory rate limit]
    RT --> MA[matching.py: 5-part score over a 47-concept vocabulary]
    RT --> EG[email_gen.py: fact-grounded template + facts list]
    RT --> CV[cv_parser.py: PyMuPDF / python-docx, in memory]
    RT --> IM[importer.py: validated import + dedupe]
  end
  RT -->|SQLAlchemy, pool 3+2, pre-ping| DB[(Supabase Postgres Free<br/>session pooler, TLS, RLS on, no anon grants)]
  DS[data/startups_india.json] -->|auto-seed when empty| IM --> DB
  R -. test-only .-> EML[.eml / mailto to the profile's own address]
```

**Token lifecycle:** `POST /api/profiles` or `/api/demo` returns the 256-bit token once; only its SHA-256 is stored. Every workspace route calls
`authorize()`, which uses a constant-time compare and returns the same 404 for a wrong id or a wrong token. A successful call refreshes
`updated_at`, so the 7-day TTL measures inactivity. Expired workspaces are purged at startup and whenever a workspace is created.
`DELETE /api/profiles/{id}` removes all rows.

**Code health:**
- No TODO or FIXME markers.
- The two `pass` statements are a class body and a deliberate 404 mapping.
- Silent failure: `mx_lookup` reports a DNS timeout as "no MX" (maintenance-only path).
- `requirements.txt` uses version ranges, not pins.
- No CI workflow on `main`.
- No dead routes found. Data-returning routes use a Pydantic `response_model`, except `/meta`, `/database/stats`, `/database/export`,
  `/dashboard` and save/unsave, which return plain dicts (deletes return 204).

## 5. Backend test results

- Backend tests: 76/76 on `main`, 82/82 on the branch.
- The 6 new regression tests fail 4/6 without the fixes; the other 2 guard existing behaviour.
- Error and edge outcomes verified live (details in `TEST_EVIDENCE.md`):
  - 400 for a missing test address; 403 for another or founder recipient and for founder send; 404 for unknown ids and foreign or missing tokens;
  - 413, 415 and 422 for uploads; 422 for bad JSON, missing fields and invalid status; 429 locally.
- Transaction behaviour:
  - Each route commits once at the end; a mid-route error leaves the SQLAlchemy session uncommitted, so it rolls back on close.
  - The foreign-key rollback was verified during the earlier staging run (cited in METHODOLOGY), **not re-run in this audit**.
- Timezones: timestamps are `timestamptz`; TTL arithmetic uses UTC (covered by the existing expiry tests).

## 6. Frontend test results

- `npm test` 14/14; `tsc` and ESLint clean; build succeeds.
- **Desktop:** no console errors in the flow.
- **Mobile (390 px):** six of seven pages fit; Discover overflowed (fixed on branch).
- **Defect:** the demo export error rendered off-screen (fixed on branch).
- No automated E2E or visual tests exist. The two UI fixes were verified in the browser (the grid fix by applying the same CSS live), not by
  unit tests.

## 7. Production test results

- 44/44 API checks.
- Production CV upload: PDF and DOCX parse; fake, oversize and `.txt` files are rejected.
- Cold start took 28 s.
- All synthetic workspaces were deleted afterwards, and the database shows 0 profiles.
- Persistence across a real backend restart was verified in the previous session on 6 Dec (documented). **This audit did not restart
  production again**, to keep it available.
- The Render log loaded in the dashboard shows no errors in its recent window (partial view).

## 8. CV parsing results

A local heuristic parser (rules and regexes over the extracted text), not AI understanding.
- **Standard layouts:** every field is extracted correctly.
- **Fixed on branch:**
  - a false "Education" interest from the section heading and from "machine learning";
  - consecutive one-line jobs merging into one;
  - labelled skills such as "Tools: Spark" keeping their label.
- **Remaining:** headings it doesn't know ("WHERE I'VE WORKED", "STUDIES") extract nothing for those sections.
- **Rejections:** all 9 malicious or invalid inputs are rejected with clear messages, including encrypted files, a 16-page PDF and a 60 MB
  decompression bomb.
- **No persistence:** files never touch disk and nothing is logged.

## 9. Matching-engine evaluation

- **Correctness:** weights sum to 1, and the UI shows the backend's own components, so the explanation always matches the score.
- **Behaviour:** rankings follow the profile.
- **Weaknesses:**
  - Missing preferences get full location and stage credit, so even empty profiles score 9–10.
  - 32/35 multi-founder startups give their founders identical scores, so ranking is effectively per startup.
  - A concept in your work experience counts in both skills and experience (the probe moved from 20 to 24).
  - Ranking recomputes every founder on each request: about 2.5 s per 1,000 founder records on a local CPU.
- None of these were "fixed" by tuning scores. They are disclosed in the limitations register.

## 10. Dataset quality audit

**Production database:** 39 startups, 91 founders, 220 sources, 38 contacts, 55 source domains. Integrity checks:
- 0 orphans and 0 cross-startup contact mismatches;
- 0 duplicate founders or emails (case-insensitive) and 0 duplicate startup domains;
- every founder has a source URL and an evidence quote;
- contact types are consistent: no company inbox is tied to a founder, and every founder address is.

**Fresh random re-check** (seed 20261206, 30 of 258 eligible claims, each cited page fetched): **24 supported, 3 partially supported,
0 unsupported, 3 source unavailable (HTTP 403)**. All 5 sampled contact addresses appear on their pages. Two of them (an M2P newsletter
address and a Plane blog mailto) are weak evidence for a "company inbox" label.

**No guessed emails:** both founder addresses are printed on SigNoz's official page, and the other 36 are generic inboxes.

Proposed corrections are listed in the register. None were applied.

## 11. Email-safety audit

**Founder send is blocked.** `send_to_founder` always returns 403 and logs the attempt. The UI button shows the policy message, and the
codebase has no SMTP library, mail provider or credential.

**Test export goes only to your own address.** The address must equal the profile's test address (case-insensitive). It is refused if it
matches any database contact or a startup's registrable domain.

**Facts panel:** every draft lists the facts it used.

**Truthfulness defect (fixed on branch):** concepts implied only by the startup's sector could appear as company facts. The remaining
phrasing issue ("your work on open-source and developers") is awkward, not false.

## 12. Security findings

**Strong:**
- 256-bit tokens, stored hashed and compared in constant time;
- identical 404s, so ids cannot be enumerated;
- exact-origin CORS without credentials;
- `nosniff`, `X-Frame-Options: DENY`, `no-store` and `no-referrer` headers on the API;
- SQL built with the SQLAlchemy ORM and bound parameters (no string-built SQL);
- React escapes rendered text, and there is no `dangerouslySetInnerHTML` in the app;
- upload limits: size, magic bytes, page count and decompressed size;
- database RLS on, with no anon or authenticated grants;
- no secrets in git history.

**CSRF:** not applicable in the usual sense. The token travels in a custom header, not a cookie, and CORS blocks other origins from
sending it.

**Findings:**
- **Rate limits can be bypassed** with a spoofed `X-Forwarded-For` (confirmed locally and in the production log).
- **Rate limits are in memory,** so they reset on restart.
- **The frontend has no CSP.**
- **Anyone holding a token controls that workspace,** and there is no recovery (by design, and disclosed).

**Not done:** no penetration test or load test was performed.

## 13. Database and deployment verification

- **Supabase:**
  - Free organisation; `founderscope-db` active (NANO, us-west-2).
  - TLS 1.3; 12 MB of 500 MB.
  - RLS on 9/9 tables; anon and authenticated roles have no grants.
  - 34 indexes and 14 foreign keys; pool of 3 + 2 against `max_connections` 60.
- **Render:**
  - Free plan, Blueprint-managed, `756c6a0` live.
  - Environment variable names match `render.yaml` (values not read).
  - DEMO_ONLY=false and exact CORS confirmed by behaviour.
- **Vercel:** the production site serves and its calls go to `founderscope-api.onrender.com`. The Vercel dashboard (deployment status,
  root directory) was **not opened** in this audit, so those settings are NOT VERIFIED here.
- **Supabase pause:** **`/api/health` does not touch the database, so Render health checks do not keep Supabase awake.**

## 14. Performance measurements

See `TEST_EVIDENCE.md` §3. Small sequential samples (n = 5), not load tests:
- warm endpoints take about 380–410 ms from India, mostly network time;
- ranked Discover takes 1.6 s;
- a cold start takes 28 s;
- CV parsing takes about 2–3 s in production;
- each route's first-load JS is 103–118 kB.

## 15. Limitations register

See `LIMITATIONS_REGISTER.md`: 27 items, 2 critical, 4 high.

## 16. Fixes made (branch `audit/final-fixes`, not deployed)

| Commit | Change | Test |
|---|---|---|
| `437b54f` | Drafts exclude sector-implied concepts from the "maps closely to … space" sentence | 2 regression tests |
| `437b54f` | Vocabulary: "machine/deep/reinforcement/federated learning" no longer maps to Education | 1 regression test |
| `437b54f` | CV: interests come from non-education sections; one-line jobs split; labels stripped inside skill lists | 3 regression tests |
| `437b54f` | Emails page: export errors shown beside the button; hint to add a test address | Browser repro; build/lint |
| `437b54f` | Discover/Saved grids `grid-cols-1` (mobile overflow) | Live CSS patch 734 → 371 px; build |
| `6c45ba8` | GitHub Actions keepalive querying `/api/database/stats` every 3 days (free; runs only from `main`) | Not run: it has no effect until merged |
| `13e33e2` | METHODOLOGY restructured under the nine required headings in order; email check method and cost per 1,000 added; scale section; DOCX numbering restarts per list and `####` headings render; stale README test count and DEMO_ONLY text fixed | DOCX headings and numbering inspected |

**Not fixed:**
- the rate-limit spoofing, which needs a confirmed view of Render's proxy chain;
- the per-startup ranking granularity;
- the parser's unknown headings;
- the proposed data corrections.

## 17. Remaining blockers

1. **Update the public Google Doc** to the restructured methodology. A re-import from `docs/METHODOLOGY.docx` or a manual heading reorder
   needs your approval. The Doc is the graded "Judgment" artifact.
2. **Fill the `[YOU]` fields** in `SUBMISSION.md` (hours, personal details) and write a few sentences of your own on product direction.
3. **Approve the merge to `main` and the deploy** of `437b54f` (truthfulness, test-export UX, mobile, CV) and of `6c45ba8` (keepalive).
   Render auto-deploys on merge.

## 18. Documentation consistency

**Agrees with production:**
- counts (39/91/220/38, 55 domains);
- hosting (Vercel, Render, Supabase);
- DEMO_ONLY=false;
- the 7-day inactivity TTL;
- the no-account wording;
- the free-tier limits.

**Disagreements:**
- **Methodology structure** doesn't follow the brief (fixed on the branch; the Google Doc still needs updating).
- **README** says "64 tests" and describes DEMO_ONLY as "used on the public deployment" (both stale; fixed on the branch).
- **METHODOLOGY's mobile claim** ("an overflow bug found there was fixed") is not true of today's Discover page in production; it becomes
  true once the branch is deployed.
- **SUBMISSION.md's test total** (90 = 76 + 14) matches `main` but becomes 96 after the merge.
- **Screenshots** show the current UI in demo mode, with no personal data.

## 19. Submission-readiness decision

**NOT READY — BLOCKING ISSUES REMAIN.**

The blockers are documentation and form items, not a broken product:
- the methodology isn't structured as the brief requires;
- two email questions are only implicitly answered;
- the personal form fields are unfilled.

With the branch approved and deployed, the Google Doc updated, and your fields filled (well under a day's work before the deadline), the
expected status becomes **READY TO SUBMIT WITH DISCLOSED LIMITATIONS**.

*Internal estimate, not a prediction of Proofr's grade:*
- about **74/100** as currently deployed (strong engineering, data and safety; weakened by the Doc structure, an untrue draft sentence,
  and demo-export and mobile friction);
- about **85/100** after the fixes above.

**Verified vs assumed:**
- Every PASS/FAIL above comes from a command, request, query or page that was actually run during this audit.
- Restart persistence and the staging foreign-key rollback come from the previous session's records and were not re-run.
- Render's TTL and AUTO_SEED values are inferred from the Blueprint sync status, not read.
