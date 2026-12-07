# FounderScope — Test evidence (6 Dec 2026)

Everything below was actually executed during this audit. Synthetic data only; all test workspaces created in production were deleted
(read-only DB check afterwards: `profiles = 0`). No email was sent. No secret, token or connection string is recorded here.

Environment: Windows 11, Python 3.14.0 locally (production runs 3.12.7), Node/Next 15, uvicorn 0.47.0. Production: Render free
(`756c6a0` live), Vercel Hobby, Supabase Free (Postgres 17.12, us-west-2).

## 1. Automated suites

| Suite | Command | main (`7b2ea83`) | branch `audit/final-fixes` |
|---|---|---|---|
| Backend | `cd backend && python -m pytest -q` | **76 passed** | **90 passed** (+6 audit regressions, +8 client-IP/rate-limit) — final run 6 Dec on `c1e15fe` |
| Regression tests without the fixes | `git stash; pytest tests/test_audit_regressions.py` | — | 4 failed, 2 passed (the 2 are guards for unchanged behaviour) — proves the tests catch the defects |
| Frontend unit | `cd frontend && npm test` | **14 passed** | **14 passed** (final run) |
| Type check | `npx tsc --noEmit` | clean | clean |
| Lint | `npx eslint src` | clean | clean |
| Production build | `npm run build` | success (first-load JS 103–118 kB per route) | success (final run; `/discover` 6.63 kB, 115 kB first load) |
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

## 11. Remediation and release-gate checks (6 Dec 2026, branch `audit/final-fixes`)

**Rate limit (`10dde99`).** Production responses: `Server: cloudflare`, `CF-RAY` present (Cloudflare in front of Render); the production log
had recorded the caller-supplied `203.0.113.77` as the client, so the left-most XFF entry is caller-controlled. New keying walks XFF from the
right, skipping non-public hops and Cloudflare's published ranges. `tests/test_client_ip.py` (8 tests) pass. Local uvicorn with
`--proxy-headers --forwarded-allow-ips=*`, limit 2, simulated chain `client, CF, internal`: client A `[201, 201, 429]`; client A with rotating
spoofed left entries `[201, 201, 429]` (previously `[201, 201, 201]`); client C `201`. Logged shape `internal < proxy < client` (no addresses).
Production behaviour: see §12 (observed after the deploy).

**Keepalive (`6c45ba8`).** YAML parses (`schedule: 17 6 */3 * *`, `workflow_dispatch`), `permissions: {}`, no `secrets.`/token references,
8-minute timeout, output only `ok` / `API did not answer`. Run step executed locally: `ok` in 1.1 s. `workflow_dispatch` **not executed**
(GitHub runs workflows only from the default branch; the file is not on `main`).

**Production re-check.** Health `{"status":"ok"}`; stats 39/91/220/55 domains/38 contacts; probe 43/44 — the failure is again the probe's
case-sensitive header lookup; `curl -I` shows `x-content-type-options: nosniff`, `x-frame-options: DENY`, `Cache-Control: no-store`,
`referrer-policy: no-referrer`. Founder send 403; test export to own address 200, other address 403; both synthetic workspaces deleted (204).
Read-only DB check afterwards: TLSv1.3, Postgres 17.12, 12 MB, rows 39/91/38/220, **profiles, saved_founders, email_drafts, outreach,
activities all 0**, RLS 9/9, no anon/authenticated grants. The connection used the rotated credential (local, never printed); production
queries succeed while the pre-rotation password was rejected earlier, so production uses the rotated credential.

**Vercel.** Project `proofr-founderscope`, Hobby; Root Directory `frontend`; preset Next.js; latest Production deployment `756c6a0` (main)
Ready; https://proofr-founderscope.vercel.app → 200.

**Mobile, 390 px same-origin iframe (`scrollWidth` vs `clientWidth`).** Production: `/` 375/375, `/discover` **621/375**, `/saved` 390/390,
`/emails` 390/390, `/profile` 375/375. Branch build (`next start`, local API on SQLite): `/` 360/360, `/discover` **360/360**, `/saved`
390/390, `/emails` 390/390, `/profile` 360/360.

**Google Doc.** Updated in place from `docs/METHODOLOGY.docx` (Drive revision 23, 2026-12-06T16:07:46Z; previous revision 22 retained by
Drive). Anonymous `export?format=txt` → 200; headings `1. Approach` … `9. Beyond the product` at increasing positions; "Cost per 1,000"
and "check that an address works" present; no "can be bypassed" / "64 tests"; numbered lists restart at 1; all 157 paragraphs and 95 table
cells of the DOCX present. Sharing: anyone with the link, Viewer. Temporary import doc moved to trash.

**Data audit of the 3 partial claims** (primary sources; no data modified): see `LIMITATIONS_REGISTER.md`.

**SUBMISSION.md.** Filled locally; the personal-details block is byte-identical to before (SHA-256 compared); still excluded from git
(`git status` clean; `git check-ignore` matches).

## 12. Post-deployment verification (release `bd3d726`, 6 Dec 2026)

Pre-release gate rerun on `bd3d726`: backend **90 passed**, frontend **14 passed**, `tsc` clean, ESLint clean, `next build` compiled.
`git merge --ff-only` then `git push origin main` (`7b2ea83..bd3d726`); remote `main` = `bd3d726`.

- **Render:** events "Deploy started for bd3d726 … New commit via Auto-Deploy" (10:08 PM) and "Deploy live for bd3d726" (10:09 PM).
- **Vercel:** Production deployment from `bd3d726` (`main`) Ready.
- **A. Proxy chain:** after one synthetic `POST /api/profiles/parse-cv` (200, 1.25 s), the application log printed
  `X-Forwarded-For chain (right to left, 3 entries): internal < proxy < client`.
- **B. Rate limit:** 31 further parse requests (synthetic PDF), each with a different caller-supplied prefix
  `X-Forwarded-For: 198.51.x.y, 5.i.j.9`: 29 × 200, then 429, 429 (1 + 29 = the default 30/h limit). No workspace created.
- **C. Data:** `/api/health` 200; stats 39/91/220/38/55, 45 backgrounds, `last_verified` 2026-12-05 (unchanged); log search "seed": none in
  the last hour. Read-only DB after all cleanup: startups 39, founders 91, founder_contacts 38, sources 220, profiles 0, saved_founders 0,
  email_drafts 0, outreach 0, activities 0; RLS 9/9; no anon/authenticated grants.
- **D. Mobile:** demo workspace, 390 px same-origin iframes: `/discover` 375/375 (91 founder cards; 10 elements past the edge, all inside
  `truncate` containers with `overflow-x: hidden`), `/saved` 375/375 (3 cards), `/emails`, `/dashboard`, `/outreach`, `/profile` 375/375.
- **E. Export UX:** hint visible next to the disabled export button, linking to `/profile`; with a typed `example.com` address the red
  error "Add your own test email address to your profile before exporting a test message." appears beside the export section.
- **F. Truthfulness:** demo drafts for founders 1–3 (Appsmith): no `AWS` in subject, body or facts; no "maps closely" sentence. Facts:
  founder designation (source), "Appsmith's public description mentions: open-source, developers", "Appsmith is categorised as Developer
  Tools", and the sample profile's headline, experience and project.
- **G. Safety:** synthetic custom profile: test export to its own `example.com` address 200 (`mode=test-only`), to another address 403,
  founder send 403. `git grep` on `main` for smtplib/sendmail/nodemailer/resend/sendgrid/mailgun/postmark/aiosmtp: no matches.
- **H. Keepalive:** `gh workflow run keepalive.yml --ref main` → run 47675235784, event `workflow_dispatch`, head `bd3d726`, conclusion
  **success**, step output `ok`.
- **Cleanup:** 3 synthetic workspaces deleted (204) and confirmed gone (404).
- **Google Doc:** revision 23 (unchanged), permissions anyoneWithLink reader, anonymous export 200.

Totals: F + G script 21/21; all checks A–H PASS. No email sent, no paid service, no setting or data changed.

## 13. Data corrections (Hasura, Fractal), 6 Dec 2026

Primary sources re-fetched before the change: promptql.io/about contains "PromptQL is built by the team at Hasura" and "Copyright Hasura,
Inc."; hasura.io/blog/from-graphql-to-promptql-a-new-chapter-begins is titled "From GraphQL to PromptQL: A New Chapter Begins";
fractal.ai/about-us/leadership-team/srikanth-velamakanni/ contains "Whole-time Director and Group Chief Executive and Executive Vice-Chairman
of Fractal".

- **Repo:** `RENAME_STARTUPS`, `SOURCE_FIXES`, `FOUNDER_SOURCE_FIXES` in `build_dataset.py` (the build fails if a correction matches no
  record); regenerated JSON differs in exactly 5 values. Backend tests 90 passed. Fresh SQLite import: 39/91/220/38, 55 domains, 45
  backgrounds; Hasura slug `hasura-maker-of-promptql`; Srikanth's founder citation is the Fractal page.
- **Production:** one transaction with a dry run first (rolled back), each UPDATE asserted to touch exactly 1 row: `startups` 14 (name,
  slug), `sources` 86 (PromptQL `supports`, `notes`), `founders` 29 (`source_url`, `evidence`), `sources` 68 (founder citation `url`,
  `evidence`). Counts before = after (39/91/220/38). Prior values snapshotted locally for rollback (not committed).
- **API after:** `/api/startups` lists "Hasura (maker of PromptQL)"; `/api/founders/29` cites the Fractal page; stats 39/91/220/38, 55
  domains, 45 backgrounds.

## 14. Final release `6ff24c4` (7 Dec 2026) — founder backgrounds and product direction

**Suites:** backend `python -m pytest -q` **92 passed**; frontend `npm test` **14 passed**; `npx tsc --noEmit` clean; `npx eslint src`
clean; `npm run build` compiled (`/founders/[id]` 4.6 kB).

**Research verification:** 46 founders researched; 73 quotes on 44 pages (28 domains) fetched and matched verbatim after normalising
entities, whitespace, quotes and dashes: 71 matched, 2 did not (dropped; both founders kept another verified quote). Reviewer edits
tightened or reworded 7 backgrounds to match their quotes; 2 entries excluded; 4 not found. Identity checks for speaker/guest bios: each names the
founder's company.

**Dataset:** generator rebuilt `data/startups_india.json`; fresh SQLite import: 39/91/288/38, 71 domains, 85 backgrounds, 0 orphan
founders, 0 founder sources pointing at another startup, 0 duplicate founder keys, 0 non-https URLs, 91/91 founder pages 200, Hasura
"(maker of PromptQL)" and the Fractal citation intact.

**Production data:** `apply_backgrounds.py --dry-run` then `--commit`: before (39, 91, 220, 38, 45 backgrounds) → after
(39, 91, 288, 38, 85); every founder matched exactly one row with no existing background. Public API stats equal the fresh import.

**Deploy:** Render "Deploy live for 6ff24c4"; Vercel Production `6ff24c4` Ready. Site 200, `/docs` 200, API headers `nosniff`, `DENY`,
`no-store`, `no-referrer`.

**Production checks:** probe 43/44 (header-lookup defect in the probe; curl confirms); cross-workspace 404s; founder send 403;
F/G script 21/21 (Appsmith drafts without sector-implied facts; own-address export 200, other 403). 390 px sweep in production of
6 app pages + 91 founder pages: **97/97 without horizontal overflow**; 40 pages show background evidence quotes, 6 show *Not publicly
documented*, 22 show the first-pass note. All synthetic workspaces deleted (204 → 404); read-only DB afterwards: profiles,
saved_founders, email_drafts, outreach, activities = 0; RLS 9/9; no anon/authenticated grants.

**Google Doc:** updated in place from the regenerated DOCX; anonymous export 200; nine headings in order; "Product direction",
"288", "85 of 91" present; 209/209 DOCX paragraphs present; numbered lists restart; sharing anyone-with-link Viewer; temporary
import doc trashed.

**Security:** release diff `638e34a..6ff24c4` scanned for keys, tokens, connection strings, emails and phone numbers: none. No mail
code. `SUBMISSION.md` git-ignored and uncommitted.
