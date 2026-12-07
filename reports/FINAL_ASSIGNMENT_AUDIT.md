# FounderScope — Final assignment audit

## FINAL STATE (7 Dec 2026) — read this first

**Deployed:** `main` = `6ff24c4` (Render `founderscope-api` live; Vercel Production Ready). Database: 39 startups, 91 founders,
288 sources (71 domains), 38 contacts, 85/91 founders with a sourced background, 0 workspace rows.
**Result: 23/23 requirements PASS** (authoritative checklist: `ASSIGNMENT_REQUIREMENT_MATRIX.csv`, final columns).
**Recommendation: READY TO SUBMIT WITH DISCLOSED LIMITATIONS** (limitations: `LIMITATIONS_REGISTER.md`).
Everything below this section is the historical audit record of 6 Dec 2026 (pre-remediation findings, the first release and its
checks). Where it conflicts with this section, this section is current.

| ID | Requirement (brief) | Final | Evidence |
|---|---|---|---|
| A1 | Build your own cold-emailing tool; Mapped as workflow reference only | **PASS** | Prod probe 7 Dec 43/44 (the 1 is the probe's case-sensitive header lookup; curl shows all 4 headers); F/G 21/21; 390 px sweep of 97 pages |
| C1 | User uploads a CV or adds a profile and a few answers | **PASS** | Prod PDF/DOCX parse 200; custom profile 201; profile edit persists |
| C2 | Tool extracts the facts it will use: education, past companies, skills, interests | **PASS** | 437b54f deployed; 4 regression tests; synthetic CV suite |
| D1 | Ranked list of people with role, company and the reason each is relevant | **PASS** | Points sum to score 91/91; benchmark of 7 profiles |
| E1 | Profile view: each person's experience and background | **PASS** | 85/91 founders with sourced background (40 added 7 Dec, 68 founder-linked citations, 73 quotes machine-checked on live pages, 2 rejected); all 91 founder pages 200 and fit 390 px; 6 labelled 'Not publicly documented' |
| F1 | Short personalised email built from what the user and the person have in common | **PASS** | Appsmith drafts 7 Dec: no sector-implied 'AWS'; facts panel lists only sourced/profile facts |
| F2 | User reviews and edits it | **PASS** | Probe: edit persists and re-reads; regenerate gives variant |
| F3 | Then sends it; a test send to yourself is enough | **PASS** | Test export to own address 200 (test-only), other address 403; hint/error visible beside export |
| G1 | Track outreach: who was contacted and what happened next | **PASS** | Probe: status/notes/follow-up persist; invalid status 422 |
| B1 | Your own database of startups in India you would want to work at; source it yourself | **PASS** | Prod 39/91/288/38, 71 domains; 0 orphans/duplicates; Hasura and Fractal corrections applied |
| I1 | Explain how you would find the founder emails | **PASS** | Doc §3 email-finding hierarchy, no guessing |
| I2 | How you would check that they work | **PASS** | Doc §3 'How we would check that an address works' (built vs future, no SMTP probing) |
| I3 | What that would cost per 1,000 founders | **PASS** | Doc §7 'Cost per 1,000 founders' with labelled assumptions |
| J1 | A working approach on a real sample matters more than a big database | **PASS** | Real 39-startup sample with provenance; 30-claim random re-check: 0 unsupported |
| K1 | No API keys needed; open-source/free tools only; frugal | **PASS** | No paid APIs or services; keepalive is free on a public repo |
| K2 | Never put API keys in your repository | **PASS** | Release diffs scanned: no keys, tokens, connection strings or personal data |
| K3 | Respect site terms; do not scrape against rules; do not email real founders | **PASS** | Founder send 403 (7 Dec); no SMTP/mail-provider code |
| L1 | Hosted link or GitHub link with clear setup steps | **PASS** | Render live 6ff24c4; Vercel Production Ready 6ff24c4; /docs 200; keepalive dispatch run success |
| L2 | GitHub repository with source code and a short README | **PASS** | README counts and test numbers match the deployed version (92 + 14 tests; 288 sources) |
| M1 | Methodology Google Doc open to anyone with the link | **PASS** | Anyone with link: Viewer; anonymous export 200 |
| M2 | Methodology uses the required headings in this order: Approach; Data sourcing; Email-findi… | **PASS** | Nine headings in order in anonymous export (7 Dec); 209/209 DOCX paragraphs present |
| M3 | Beyond the product: what you would add, how you would engineer it to scale, how you would … | **PASS** | §9 covers additions (roadmap), scale ('Engineering it to scale') and direction ('Product direction', from the paragraph you approved 7 Dec) |
| N1 | Submission form: personal details, portfolio, hours spent | **PASS** | SUBMISSION.md (local, git-ignored): all fields present, approved direction paragraph, no placeholders; personal block unchanged (hash) |

### What changed on 7 Dec 2026
- **E1 founder backgrounds** (`8d8e7ac`): 46 founders without a background were researched from free public pages (official
  pages, investor pages, interviews, reputable press; no LinkedIn or aggregators). 73 evidence quotes were machine-checked against
  the live page text (2 failed and were dropped); each background was reviewed so it states only what its quotes say. **40 added**
  (45 → 85 of 91), with **68 founder-linked citations**. Excluded on review: 2 (identity not confirmed; no employer or role named).
  Not found: 4 (only aggregator/LinkedIn-derived pages, or name and title only). Production: one transaction, dry run first,
  40 single-row updates + 68 inserts; counts asserted (sources 220 → 288; founders, startups, contacts unchanged).
- **Founder page:** background shows its citation and evidence quotes; missing backgrounds say *Not publicly documented in the
  sources we checked*; first-pass backgrounds without a single linked page say so; long "Other links" wrap at 390 px.
- **M3 product direction** (`6ff24c4`): "Product direction" subsection added to §9 of the methodology from the paragraph you
  approved; DOCX regenerated; Google Doc updated in place and verified anonymously.
- **Tests:** backend 92 passed (+2: background citations), frontend 14 passed, `tsc` and ESLint clean, `next build` succeeds.

### Remaining limitations (not removed)
Sparse public biographies for 6 founders; no structured work-history fields; ranking effectively per startup; CV parser misses
unusual headings; free-tier cold starts and Supabase pause risk (keepalive mitigates, does not guarantee); in-memory rate limits reset
on restart; no real email sending (by design); no CSP on the frontend; no load or penetration test.

---

# Historical record (6 Dec 2026)

**Date:** 6 Dec 2026 · **Deadline:** Mon 7 Dec 2026, 6 PM IST
**Audited:** `main` at `7b2ea83` (docs) with backend `756c6a0` live on Render, the Vercel production site (deployment `756c6a0`, Ready),
the Supabase database, the public Google Doc, and the local `SUBMISSION.md`.
**Fixes:** branch `audit/final-fixes`, 7 commits on top of `7b2ea83`. **Released 6 Dec 2026 with your approval:** `main` fast-forwarded to
`bd3d726` and pushed (no force, no rebase). Render (`founderscope-api`) and Vercel Production both run `bd3d726`. Post-deployment checks
A–H all passed (§0). Sections 1–19 keep the pre-release audit record; where they say "after release", that state is now live.
Companion files: `ASSIGNMENT_REQUIREMENT_MATRIX.csv`, `LIMITATIONS_REGISTER.md`, `TEST_EVIDENCE.md`.

## 0. Release and post-deployment verification (6 Dec 2026)

| Item | Result |
|---|---|
| Pre-release gate | 7 commits in order after `7b2ea83`; `origin/main` still `7b2ea83`; clean tree (`SUBMISSION.md` ignored); backend 90, frontend 14, `tsc`, ESLint, `next build` all pass |
| Merge / push | `git merge --ff-only audit/final-fixes`; `git push origin main` `7b2ea83..bd3d726`; remote `main` = `bd3d726` |
| Render | `founderscope-api`, Free, Blueprint-managed; auto-deploy "New commit via Auto-Deploy" started 10:08 PM, **Live** on `bd3d726` 10:09 PM; no settings or environment variables changed |
| Vercel | Production deployment from `bd3d726` on `main`: **Ready**; https://proofr-founderscope.vercel.app; Hobby, root `frontend`, no settings changed |
| A. Proxy chain | **PASS.** Render log: `X-Forwarded-For chain (right to left, 3 entries): internal < proxy < client`; no public non-Cloudflare hop; `TRUSTED_PROXY_CIDRS` not set |
| B. Rate limit in production | **PASS.** `POST /api/profiles/parse-cv` (limit 30/h, default; no override in Render), synthetic CV, a different spoofed XFF prefix on every request: 1 earlier + 29 → 200, then 429, 429. Spoofed values do not create new identities. Distinct real clients could not be tested from one network; covered by 8 tests and the local proxy-chain run |
| C. Health and data | **PASS.** Health 200; stats 39 / 91 / 220 / 38 contacts / 55 domains; 45/91 backgrounds; data unchanged across the deploy restart; no seed lines in the log; workspace tables 0 after cleanup |
| D. Mobile 390 px | **PASS.** `scrollWidth` = `clientWidth` (375) on `/discover` (91 cards; was 621), `/saved` (3 cards), `/emails`, `/dashboard`, `/outreach`, `/profile`. The only elements past the edge are designations inside `truncate` (overflow hidden) |
| E. Demo export UX | **PASS.** No test address: the hint "Your profile has no test address yet. Add one in My Profile, then export." (link `/profile`) shows beside the disabled export button; with a typed reserved `example.com` address, the error box appears visibly beside the export section. Nothing sent |
| F. Appsmith drafts | **PASS.** Fresh demo drafts for all three Appsmith founders: no "AWS", no "maps closely to … space" sentence; facts are the founder source, Appsmith's sourced description and sector, and the sample profile |
| G. Email safety | **PASS.** Founder send 403; test export to the profile's own `example.com` address 200 (`test-only`); another address 403; no SMTP/mail-provider code on `main` |
| H. Keepalive | **PASS.** On `main`, active; manual `workflow_dispatch` run https://github.com/rajveer100704/proofr-founderscope/actions/runs/47675235784: **success** (head `bd3d726`, printed `ok`). One manual run does not guarantee scheduled runs or Supabase availability |
| Cleanup | 3 synthetic workspaces created (browser demo, API demo, API custom) and deleted (204, then 404); read-only DB check: profiles, saved_founders, email_drafts, outreach, activities all 0 |
| Google Doc | Unchanged at revision 23; anyone with the link: Viewer; anonymous export 200 |
| Not done | No paid service, billing or plan change; no email sent; no Proofr submission; no database or credential change |

**Decision: READY TO SUBMIT WITH DISCLOSED LIMITATIONS.** Remaining for you: rewrite the draft product-direction paragraph in
`SUBMISSION.md` in your own words.

## 1. Executive assessment

The product works end to end in production. A fresh visitor can run the whole Mapped-style workflow:
- create a profile (demo, form, or PDF/DOCX CV);
- get a ranked list of Indian founders, each with an explained score;
- open a sourced founder page;
- draft and edit an email, then export a test;
- track the outreach.

Workspace isolation, the database lock-down, dependency hygiene and the founder-send block all hold. A fresh random re-check of the
dataset found **0 unsupported claims in 30**.

The first audit pass found nine problems that matter for grading. Their state now:

| # | Finding | Severity | State |
|---|---|---|---|
| 1 | Methodology not under the brief's nine headings, in order | Critical | **Fixed.** The Google Doc was updated in place (revision 23) and verified anonymously. Repo files are on the branch. |
| 2 | "How to check addresses work" and "cost per 1,000" only implicit | High | **Fixed in the Doc** (live now); repo copy on the branch |
| 3 | A draft stated an untrue company fact (sector-implied "AWS") | High | Fixed on the branch with 2 regression tests. **Live after release.** |
| 4 | Demo test export failed silently | High | Fixed on the branch (verified in the browser). **Live after release.** |
| 5 | Discover overflows on phones | Medium | Fixed on the branch (branch build at 390 px: 360 = 360). Production still shows 621 px. **Live after release.** |
| 6 | CV parser false positives | Medium | Fixed on the branch with 4 regression tests. **Live after release.** |
| 7 | Supabase Free pauses after about a week idle | High | Keepalive workflow on the branch (validated; runs only once it is on `main`). A mitigation, not a guarantee. |
| 8 | Rate limit bypassable with a spoofed `X-Forwarded-For` | Medium | Fixed on the branch with 8 tests and a local proxy-chain test. **The production chain shape must be confirmed after deploy.** |
| 9 | Submission form unfilled | Critical | **Filled locally** (git-ignored). The future-direction paragraph is a marked draft for you to rewrite. |

**Recommendation: READY TO SUBMIT WITH DISCLOSED LIMITATIONS.** The release was approved and deployed, and the post-deploy checks in §0
passed; findings 3–8 are fixed in production (finding 7 mitigated, not guaranteed).

## 2. Original assignment requirements

Source: the Proofr brief Google Doc (`1JuEJyxv…`, read via its public export).
- **Workflow:**
  - add your background (CV or profile plus answers);
  - extract education, past companies, skills and interests;
  - show ranked people with role, company and reason;
  - a profile view with experience and background;
  - a short personalised email built on common ground, which the user reviews and edits, then sends (a test send to yourself is enough);
  - track outreach.
- **Data:**
  - your own sourced database of Indian startups;
  - explain how you would find founder emails, how you would check they work, and the cost per 1,000 founders.
- **Constraints:**
  - no API keys; free tools; frugal;
  - no keys in the repo;
  - respect site terms;
  - don't email real founders;
  - the work must be your own.
- **Deliverables:**
  - a hosted link or GitHub with setup steps;
  - a repo with a README;
  - a public Google Doc with **nine headings in a fixed order**;
  - optional "beyond the product" ideas;
  - personal details and hours spent.

## 3. Requirement status

The full matrix is in the CSV. "Deployed" means what production shows today. "After release" means once the branch is merged and
redeployed.

| Requirement | Deployed | After release | Key evidence |
|---|---|---|---|
| Working cold-email tool, end to end | PASS | PASS | Production walkthrough; probe re-run 6 Dec: all functional checks pass |
| CV/profile input | PASS | PASS | Production PDF/DOCX parse 200; custom profile 201 |
| Extracts education, companies, skills, interests | PARTIAL | PASS (heuristic; unusual headings disclosed) | 4 regression tests; synthetic CV suite |
| Ranked people with role, company, reason | PASS | PASS | Points sum to the score for 91/91 founders |
| Profile view: experience and background | PARTIAL | PARTIAL | Background sourced for 45/91 founders (disclosed; not padded) |
| Personalised email from common ground | PARTIAL | PASS | Implied concepts excluded from drafts; 2 regression tests |
| Review and edit | PASS | PASS | Edits persist |
| Send / test send to yourself | PARTIAL | PASS | Errors now shown beside the button, with a hint to add a test address |
| Track outreach | PASS | PASS | Status, notes, follow-ups persist |
| Own database of Indian startups | PASS | PASS | 39/91/220/38; 30-claim re-check: 0 unsupported; 2 wording corrections applied 6 Dec |
| How to find emails | PASS | PASS | Source hierarchy, no guessing |
| How to check they work | PASS (Doc updated) | PASS | Doc §3 "How we would check that an address works" |
| Cost per 1,000 founders | PASS (Doc updated) | PASS | Doc §7 "Cost per 1,000 founders" |
| No API keys; free tools; frugal | PASS | PASS | ₹0; no runtime API calls |
| No keys in repo | PASS | PASS | History scan clean; branch diff adds none |
| No emailing founders / respect terms | PASS | PASS | Founder send 403 (re-verified 6 Dec) |
| Hosted + README | PASS | PASS | Vercel and Render 200; README fixes are on the branch |
| Google Doc open with link | PASS | PASS | Anonymous export 200; anyoneWithLink reader |
| Doc uses the nine headings in order | **PASS** (Doc updated) | PASS | All 9 headings, in order, in the anonymous export |
| Beyond the product (add, scale, direction) | PARTIAL | PARTIAL until you write the direction | "Engineering it to scale" added; direction is a draft for you |
| Personal details / hours | PASS (local) | PASS | `SUBMISSION.md` filled; not committed |

## 4. Architecture overview

```mermaid
flowchart LR
  U[Browser] -->|HTTPS| V[Next.js 15 on Vercel<br/>static pages + client components<br/>workspace id + token in localStorage]
  V -->|JSON, X-Workspace-Token| CF[Cloudflare edge] --> LB[Render load balancer] --> R[FastAPI on Render free]
  subgraph API[backend/app]
    R --> RT[routers: data · profiles · emails · outreach]
    RT --> AU[auth.py: SHA-256 token check, TTL purge,<br/>rate limit keyed on right-most untrusted XFF hop]
    RT --> MA[matching.py: 5-part score over a 47-concept vocabulary]
    RT --> EG[email_gen.py: fact-grounded template + facts list]
    RT --> CV[cv_parser.py: PyMuPDF / python-docx, in memory]
    RT --> IM[importer.py: validated import + dedupe]
  end
  RT -->|SQLAlchemy, pool 3+2, pre-ping| DB[(Supabase Postgres Free<br/>session pooler, TLS 1.3, RLS on, no anon grants)]
  GA[GitHub Actions keepalive<br/>every 3 days] -. GET /api/database/stats .-> CF
  R -. test-only .-> EML[.eml / mailto to the profile's own address]
```

**Token lifecycle:**
- `POST /api/profiles` or `/api/demo` returns the 256-bit token once; only its SHA-256 hash is stored.
- `authorize()` compares in constant time and returns the same 404 for a wrong id or a wrong token.
- Each successful call refreshes `updated_at`, so the 7-day TTL measures inactivity.
- `DELETE /api/profiles/{id}` removes all of that workspace's rows.

## 5. Backend test results

- **90/90 on the branch** (76 on `main`):
  - +6 audit regressions;
  - +8 client-IP / rate-limit tests.
- Without the fixes, the 6 audit regressions fail 4/6 (the other 2 guard behaviour that was already correct).
- The rate-limit tests reproduce the bypass against the old keying and pass against the new keying.
- Error and edge outcomes were verified live; details in `TEST_EVIDENCE.md`.
- The foreign-key rollback was verified during the earlier staging run, not re-run here.

## 6. Frontend test results

- On the final branch: `npm test` 14/14, `tsc` clean, ESLint clean, `next build` succeeds.
- **Mobile, 390 px (same-origin iframe):**

  | Build | `/` | `/discover` | `/saved` | `/emails` | `/profile` |
  |---|---|---|---|---|---|
  | Production today | fits | **621 px wide in a 375 px viewport (overflow)** | fits | fits | fits |
  | Branch build (local) | fits | **360 = 360 (fits)** | fits | fits | fits |

- The export-error fix was verified in the browser.
- **Gap:** no automated E2E or visual tests exist.

## 7. Production test results (re-run 6 Dec)

- **Health:** 200.
- **Stats:** 39 / 91 / 220 / 55 domains / 38 contacts.
- **Probe script:** 43/44.
  - The one failure is the probe's case-sensitive header lookup.
  - `curl -I` shows `nosniff`, `DENY`, `no-store` and `no-referrer` all present, as in the first run.
- **Founder send:** 403.
- **Test export:**
  - own address 200;
  - any other address 403.
- **Cross-workspace access:** 404.
- **Cleanup:** both synthetic workspaces were deleted (204), and a read-only DB check afterwards shows **profiles = 0** and all workspace
  tables at 0.
- **Restart persistence:**
  - Verified in the earlier session on 6 Dec. Render events show "Service restarted by you, Dec 6 6:14 PM", followed by deploys, and the
    database rows persisted across them.
  - Not repeated, to keep production available.
  - The release deploy will act as a second restart. §17 checks the counts afterwards.

## 8. CV parsing results

- Heuristic parser.
- **Fixed on the branch:**
  - the false "Education" interest;
  - one-line jobs merging into one;
  - labels kept inside skill lists ("Tools: Spark").
- **Remaining:** unknown headings ("WHERE I'VE WORKED", "STUDIES") extract nothing. This is disclosed, and every field is editable.
- **Rejections:** 9/9 malicious or invalid files rejected.
- Files stay in memory only, and nothing from them is logged.

## 9. Matching-engine evaluation

- Weights sum to 1, and the UI shows the backend's own components.
- **Disclosed weaknesses:**
  - neutral-preference floor of 9–10;
  - founders of the same startup score identically in 32/35 multi-founder startups;
  - mild double counting (a concept in work experience counts in two components);
  - about 2.5 s per 1,000 founder records.
- Rankings are unchanged by the branch fixes.

## 10. Dataset quality audit

- 0 orphans, 0 duplicates; every founder has a source and a quote.
- **Random re-check** (seed 20261206, 30 claims): 24 supported, 3 partially supported, 0 unsupported, 3 source unavailable.
- **The 3 partial claims, investigated against primary sources:**

| Claim | Evidence found | Correction (applied 6 Dec 2026) |
|---|---|---|
| Startup recorded as "Hasura (now PromptQL)"; source promptql.io/about | The page says "PromptQL is built by the team at Hasura". Hasura's own blog ("From GraphQL to PromptQL: A New Chapter Begins") presents PromptQL as a new product. No primary source states a corporate rename. | Rename to "Hasura (maker of PromptQL)" and reword the source's `supports` to "built by the Hasura team". METHODOLOGY already uses this wording. |
| Srikanth Velamakanni's Fractal title, cited to Wikipedia | Fractal's own leadership page (fractal.ai/about-us/leadership-team/srikanth-velamakanni/) names him Whole-time Director, Group Chief Executive and Executive Vice-Chairman of Fractal. | Change the founder's source URL and quote to the Fractal page. |
| Yellow.ai contact on the about-us page | The address is Cloudflare-obfuscated (`data-cfemail`) in the raw HTML and decodes exactly to the stored contact address. | **Supported. No change.** |

- **Contact caveats:**
  - M2P's address is offered for newsletter sign-up;
  - Plane's address is an unlabelled mailto in a blog post.
  - Proposal: add notes or downgrade confidence.
- **Corrections applied** (6 Dec 2026, at your request): Applied 6 Dec 2026 at your request: in `backend/scripts/build_dataset.py` (documented curation entries; `data/startups_india.json` regenerated) and in production by one transaction (4 rows updated, counts unchanged, 45/91 backgrounds preserved). The Fractal page does not call him a Fractal co-founder, so the Wikipedia startup source still supports "Co-founder". **The 45/91 background figure is unchanged.**

## 11. Email-safety audit

- Founder send returns 403 in the API (re-verified 6 Dec) and shows a policy message in the UI.
- The codebase has no SMTP library, mail provider or credential.
- Test export goes only to the profile's own test address, and never to a known contact or a startup domain.
- Drafts list the facts they used. On the branch, sector-implied concepts no longer appear as company facts.

## 12. Security findings

**Strong:**
- hashed 256-bit tokens with identical 404s;
- exact-origin CORS;
- API security headers;
- ORM-built SQL;
- no `dangerouslySetInnerHTML`;
- upload limits;
- RLS with no anon or authenticated grants;
- no secrets in git history.

**Rate limit, fixed on the branch** (`10dde99`):
- **Proxy chain, established without a hardcoded IP:**
  - Production responses carry `Server: cloudflare` and a `CF-RAY` header.
  - Render documents and community reports say its proxies append to `X-Forwarded-For` rather than strip it.
  - The production log recorded the spoofed `203.0.113.77` as the client.
  - So the **left-most XFF entry is caller-controlled** and must not be trusted.
- **New keying:**
  - Walk `X-Forwarded-For` from the right.
  - Skip non-public hops (the platform's internal LB) and Cloudflare's published ranges (cloudflare.com/ips, retrieved 6 Dec 2026,
    documented in `config.py`, overridable with `TRUSTED_PROXY_CIDRS`).
  - The first remaining address is the client.
  - Anything a caller prepends sits further left and is never reached.
- **Tests:**
  - 8 unit/API tests;
  - a local uvicorn run with a simulated CF + LB chain: client A gives `[201, 201, 429]`; client A plus spoofed headers gives
    `[201, 201, 429]`; client C gives 201.
- **Residual risk:**
  - If Render's LB appends a *public* address outside Cloudflare's ranges, all users would share one bucket. That is over-limiting, not a
    bypass.
  - The deployed code logs the chain shape once per process, without addresses, so this can be checked after the deploy.
  - If it happens, add that documented range via `TRUSTED_PROXY_CIDRS` (no code change).
- **Unchanged:** uvicorn access logs still print the left-most address, because the start command is unchanged.

**Other findings:**
- in-memory limits reset on restart;
- no CSP on the frontend;
- token holder = workspace owner, with no recovery (disclosed).

**Not done:** no penetration test or load test.

## 13. Database and deployment verification

- **Supabase:**
  - Free plan; TLS 1.3; Postgres 17.12; 12 MB;
  - RLS on 9/9 tables; no anon or authenticated grants;
  - row counts 39/91/38/220; workspace tables 0.
- **Rotated credential:**
  - Production queries succeed.
  - The pre-rotation password was rejected in the earlier session.
  - So production can only be using the rotated credential. The value was never read or printed.
- **Render:**
  - Free plan, Blueprint-managed, `756c6a0` live, `rootDir: backend`;
  - health 200.
- **Vercel:**
  - Hobby plan, project `proofr-founderscope`;
  - Root Directory `frontend`, Framework Preset Next.js;
  - skip-unchanged-deployments on;
  - latest Production deployment `756c6a0` on `main`, **Ready**;
  - URL https://proofr-founderscope.vercel.app (200).
  - The site's API calls go to `founderscope-api.onrender.com` (observed in network requests). The `NEXT_PUBLIC_API_URL` value itself was
    not read from the dashboard.
- **Keepalive (`6c45ba8`):**
  - The YAML parses: schedule `17 6 */3 * *` plus `workflow_dispatch`.
  - `permissions: {}`; no secrets or tokens; 8-minute timeout.
  - It queries `/api/database/stats`, which runs real SELECTs. Output is only "ok" or "API did not answer". Free on a public repo.
  - The gap between runs is never more than 3 days.
  - The run step was executed locally (ok in 1.1 s).
  - **`workflow_dispatch` could not be tested:** GitHub only runs workflows that exist on the default branch.
  - **Not a guarantee:**
    - GitHub can delay or skip scheduled runs, and disables them after 60 days without repository activity.
    - Supabase's exact definition of "inactivity" has not been verified.

## 14. Performance measurements

See `TEST_EVIDENCE.md` §3:
- warm endpoints take about 380–410 ms from India;
- ranked Discover takes 1.6 s;
- a cold start takes 28 s;
- CV parsing takes 2–3 s.

## 15. Limitations register

See `LIMITATIONS_REGISTER.md`: 27 items.
- No open critical items.
- 3 high items are fixed on the branch and resolve on release.
- 1 high item (Supabase pause) is mitigated.

## 16. Fixes on branch `audit/final-fixes`

| Commit | Change | Changes production? | Test |
|---|---|---|---|
| `437b54f` | Drafts exclude sector-implied concepts; "machine learning" no longer maps to Education; CV interests, one-line jobs and skill labels; export errors visible; mobile grids | **Yes: backend (Render) + frontend (Vercel)** | 6 regression tests; browser; 390 px branch build |
| `6c45ba8` | Keepalive workflow | Adds a scheduled GitHub job, no app change | YAML parse; local run step |
| `13e33e2` | METHODOLOGY under the nine headings; email-check method; cost per 1,000; scale; DOCX numbering; README count and DEMO_ONLY fixes | No (docs) | Doc export verified |
| `48fc257` | Audit reports | No | — |
| `10dde99` | Rate-limit client IP from the right-most untrusted XFF hop; `TRUSTED_PROXY_CIDRS` | **Yes: backend (Render)** | 8 tests; local proxy-chain run |
| `c1e15fe` | Docs: rate-limit fix, test counts, Hasura wording | No | — |
| final | These updated reports | No | — |

**Not fixed:**
- per-startup ranking granularity;
- the CV parser's unknown headings;
- (data corrections: applied 6 Dec 2026, see §10);
- no CSP.

## 17. Release plan (approved and executed 6 Dec 2026; results in §0)

- **Merge:**
  - Fast-forward `main` from `7b2ea83` to the head of `audit/final-fixes`.
  - All 7 commits; 20+ files.
  - No conflicts: `main` has not moved.
- **Render:**
  - The push to `main` changes `backend/`, so Render auto-deploys.
  - `render.yaml` is unchanged, so the Blueprint config and environment variables stay as they are.
  - Expect a build of a few minutes and one cold start.
  - The database is untouched: no migration, and AUTO_SEED skips seeding because the tables are not empty.
- **Vercel:** `frontend/` changed, so a Production build of `main` runs.
- **Keepalive:** active from the first scheduled time after the merge.
- **Post-deploy checks:**
  1. Render log shows `X-Forwarded-For chain (right to left, N entries): internal < proxy < client` or similar. Confirm that the "client"
     hop is reached. If the shape shows a public non-Cloudflare hop, set `TRUSTED_PROXY_CIDRS`.
  2. A production rate-limit check with a spoofed XFF, limit as configured, using a throwaway demo workspace that is deleted afterwards.
  3. Health 200, stats 39/91/220/38, profiles 0.
  4. `/discover` at 390 px fits; the demo export shows its hint.
  5. `gh workflow run keepalive.yml`, then confirm the run succeeded.
  6. A demo draft for Appsmith no longer says "AWS".
- **Rollback:** if a check fails, revert by redeploying `756c6a0` in Render ("Rollback") and promoting the previous Vercel deployment.
  The data is unaffected.

## 18. Documentation consistency (branch)

- README, METHODOLOGY and the DOCX agree on:
  - 90 backend tests + 14 frontend tests;
  - the nine headings;
  - the rate limit described as fixed;
  - Hasura wording ("PromptQL is built by the Hasura team").
- The Google Doc matches the DOCX: all 157 paragraphs and 95 table cells present; lists restart at 1.
- **Stale in production until release:**
  - the README test count;
  - METHODOLOGY.md's mobile claim (Discover still overflows in production).
- `SUBMISSION.md`:
  - says "104 (90 + 14) once released; 90 (76 + 14) on deployed";
  - describes the email check and the cost per 1,000;
  - holds the marked draft paragraph on product direction.

## 19. Submission-readiness decision (pre-release record; superseded by §0)

- **Today (production unchanged): READY TO SUBMIT WITH DISCLOSED LIMITATIONS**, conditional on release.
- **Not recommended to submit before release.** Production still shows:
  - the untrue "AWS" draft sentence;
  - the silent demo export;
  - the mobile overflow.
- **Recommended:** approve the release, run §17's checks, then submit.

*Internal estimate, not a prediction of Proofr's grade:* about 85/100 after release. The Doc structure is already fixed; the remaining
weaknesses are the disclosed ones.

**Verified vs assumed:**
- Every status above comes from something actually run on 6 Dec 2026.
- **Not re-run:** restart persistence and the staging foreign-key rollback.
- **Not read from the dashboards:**
  - the values of Render's TTL and AUTO_SEED (inferred from Blueprint sync);
  - Vercel's `NEXT_PUBLIC_API_URL` (inferred from network requests).
- **Production rate-limit behaviour:** observed after the deploy (§0 A–B).
