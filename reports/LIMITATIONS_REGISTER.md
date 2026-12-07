# FounderScope — Limitations register (audit of 6 Dec 2026)

Severity: **Critical** (must fix before submission) · **High** (materially affects the assignment) · **Medium** (should be disclosed) · **Low** (future improvement).
"Branch" = fixed on branch `audit/final-fixes`, **released to production in `bd3d726` on 6 Dec 2026** (post-deployment checks passed). Updated after remediation, 6 Dec 2026: a **Status** line follows the table.

| # | Limitation | Severity | Evaluator impact | Probability | Evidence | Mitigation | Acceptable? |
|---|---|---|---|---|---|---|---|
| L1 | Methodology does not use the brief's nine required headings in the required order (live Google Doc and repo) | **Critical** | The brief says "Use these headings, in this order"; reviewers judging *Judgment* read this doc first | Certain | Heading comparison (brief vs Google Doc export) | Branch restructures METHODOLOGY.md/.docx; the Google Doc must then be updated | Not until the Doc is updated |
| L2 | Personal fields in SUBMISSION.md are unfilled ([YOU]: hours, personal details) | **Critical** | Form cannot be completed | Certain | Local SUBMISSION.md | Only you can fill them | Not until filled |
| L3 | A draft stated an untrue company fact ("maps closely to Appsmith's space: AWS") from a sector-implied concept | **High** | Contradicts the core "only say what you can source" claim; visible in the first demo draft | High (demo profile) | Prod draft for founder 1, 6 Dec 2026 | Branch fix + 2 regression tests | After deploy |
| L4 | Email-check method ("how you would check that they work") and cost per 1,000 founders not stated explicitly | **High** | Explicit brief questions; graded under *Data and founder emails* | Certain | Deployed METHODOLOGY §5/§10 | Branch adds both sections | After Doc update |
| L5 | Test export in demo mode fails silently (400; error box rendered ~430 px above the viewport) | **High** | Reviewer clicks "Export test .eml", nothing visible happens | High for demo users | Browser repro + network log (POST test-send 400) | Branch shows the error beside the button + hint to add a test address | After deploy |
| L6 | Supabase Free pauses after ~1 week without DB activity; the API then fails until resumed | **High** | If evaluation happens >7 days after last visit, the whole app is down | Medium | Your 3 other Supabase projects are already paused; `/api/health` does not query the DB, Render health checks do not keep Supabase awake | Branch adds a free GitHub Actions job querying `/api/database/stats` every 3 days (runs only once on `main`); or open the site every few days | With keepalive or manual visits |
| L7 | Discover/Saved cards overflow on phones (page 734 px wide at 390 px) | Medium | Horizontal scrolling on mobile | High on mobile | 390 px same-origin iframe measurement; live CSS patch 734→371 px | Branch adds `grid-cols-1` | After deploy |
| L8 | CV parser: "Education" heading and "machine learning" became an Education interest; consecutive one-line jobs merged; "Tools: Spark" label kept | Medium | Wrong pre-filled interests / lost second job (editable) | High for those layouts | Synthetic CV suite | Branch fixes + 4 regression tests | After deploy |
| L9 | CV parser is heuristic: non-standard headings ("WHERE I'VE WORKED", "STUDIES", "SIDE QUESTS") extract no experience/education/projects | Medium | User must type those sections | Medium | Synthetic CV B | Disclosed; every field editable; optional alias list | Yes (disclosed) |
| L10 | Rate limit bypass: uvicorn runs with `--forwarded-allow-ips "*"` and uses the left-most, client-supplied `X-Forwarded-For` | Medium | Abuse control only; no data exposure | Low (needs intent) | Local repro (limit 2: spoofed IPs all 201); production log showed the spoofed `203.0.113.77` as the client | Not fixed: correct fix depends on Render's exact proxy chain. Confirm the chain with one header-logging deploy, then key on the right-most Render-appended entry | Yes for a demo; disclose |
| L11 | In-memory rate limits reset on restart and are per instance | Low | None for evaluators | — | auth.py | Disclosed | Yes |
| L12 | Render free cold start (~28 s measured; Render warns up to 50 s+) | Medium | First page may look stuck | High after idle | Probe: first `/api/health` 28.1 s | Disclosed in README/SUBMISSION; keepalive (L6) also wakes it every 3 days but not continuously | Yes |
| L13 | No automatic backups on Supabase Free; 500 MB / 5 GB egress limits | Low | None at current size (12 MB) | Low | DB size query | Dataset re-imports from repo; workspaces are disposable | Yes |
| L14 | Anonymous token workspaces: no login, no recovery; token in `localStorage`; 7-day inactivity deletion | Medium | Clearing storage loses the workspace | Medium | auth.py, workspace.tsx | Disclosed in README/METHODOLOGY/UI | Yes |
| L15 | Ranking is effectively per startup: 32 of 35 multi-founder startups give all founders the same score | Medium | "Ranked list of people" is coarse | Certain | Benchmark | Disclose; future: weight founder background/role | Yes (disclose) |
| L16 | Neutral preferences give full credit: empty/unrelated profiles score 9–10 for every founder | Low | Minor score floor | Certain | Benchmark | Explanation already says "limited overlap"; could scale location/role by data present | Yes |
| L17 | Mild double counting: a concept in work experience counts in skills (30%) and experience (15%) | Low | Slight inflation (probe: 20 → 24) | Certain | Benchmark | Document or dedupe | Yes |
| L18 | Ranking cost grows linearly and is recomputed per request: ~0.25 s for 91 founders and ~2.5 s for 1,001 records on a local CPU; prod `/api/founders` with profile took 1.6 s for 91 | Medium (at 1,000 founders) | Slow Discover at scale on free tier | Certain at scale | Benchmark, prod timing | Cache founder concepts at import; cache per-profile scores | Yes for current size |
| L19 | Sparse founder contacts: 2/91 founder-published emails; 36 company inboxes | Medium | Honest ceiling of public data | Certain | DB | Disclosed and labelled | Yes |
| L20 | Coverage bias: Bengaluru 21/39; 4 startups with San Francisco HQ and Indian offices | Low | Debatable "Indian startup" definition for 4 | Certain | Dataset | Disclosed in METHODOLOGY | Yes |
| L21 | Only 45/91 founders have any sourced background; no structured work history per founder | Medium | Profile view thinner than Mapped's | Certain | Stats | Disclosed | Yes |
| L22 | No real sending (export .eml / mailto only) | Low | Deliberate; brief allows a test to yourself | — | emails.py | Disclosed | Yes |
| L23 | `requirements.txt` uses version ranges, not pins; local tests ran on Python 3.14, production on 3.12.7 | Low | A future Render rebuild could pull new major-compatible versions | Low | requirements.txt | Pin with a lock file | Yes |
| L24 | No CI workflow ran tests on push (only local runs) | Low | — | — | no `.github/workflows` on main | Optional test workflow | Yes |
| L25 | No CSP header on the frontend; API sets nosniff / frame-deny / no-store | Low | — | Low | curl headers | Optional `next.config` headers | Yes |
| L26 | `EmailDraft` has no unique (profile, founder) constraint; a double-click race could create two drafts | Low | Duplicate draft in list | Very low | models.py | Add unique constraint + migration | Yes |
| L27 | `mx_lookup` maps every DNS error (incl. timeout) to "no MX" | Low | Maintenance tool only | Low | contact_validation.py | Return None on timeout | Yes |

## Final status (7 Dec 2026, deployed `6ff24c4`)
- **L21 (founder backgrounds): reduced to Low.** 85/91 founders now have a sourced background (40 added 7 Dec with 68 founder-linked,
  machine-checked citations). Still open: 6 founders without public biographies (labelled in the UI), no structured work-history
  fields, and 22 first-pass backgrounds without a single linked page (labelled).
- **L1, L2, L4: resolved** (Doc structure; SUBMISSION complete with your approved direction paragraph; email check and cost in Doc).
- **L3, L5, L7, L8, L10: resolved in production** (see below). **L6: mitigated** (keepalive run succeeded; not a guarantee).
- All other items unchanged and still disclosed.

## Status after remediation (6 Dec 2026) (superseded where it conflicts with the final status above)

| # | Status |
|---|---|
| L1 | **Resolved.** Google Doc updated in place (revision 23): nine headings in order, lists restart, verified via anonymous export. Repo copy on branch. |
| L2 | **Resolved locally.** SUBMISSION.md filled (git-ignored, not committed). Future-direction paragraph is a marked draft you must rewrite. |
| L3 | **Resolved in production** (`bd3d726`): fresh drafts for all three Appsmith founders contain no sector-implied company fact. |
| L4 | **Resolved** in the Google Doc (§3 check method, §7 cost per 1,000). |
| L5 | **Resolved in production:** hint and error shown beside the export button (verified in the browser after deploy). |
| L6 | **Mitigated on branch** (`6c45ba8`): free keepalive every ≤3 days, validated; active only after merge; manual `workflow_dispatch` possible only then. Not a guarantee (GitHub may delay/skip schedules and disables them after 60 days of repo inactivity; Supabase's exact inactivity rule unverified). A manual run on `main` succeeded on 6 Dec (run 47675235784); scheduled runs still unobserved, so this stays a mitigation. |
| L7 | **Resolved in production:** at 390 px, `/discover` and `/saved` 375 = 375 (was 621). |
| L8 | **Resolved in production** (`437b54f` deployed; 4 regression tests). |
| L10 | **Fixed on branch** (`10dde99`): key = right-most X-Forwarded-For entry that is neither non-public nor in Cloudflare's published ranges (configurable `TRUSTED_PROXY_CIDRS`); 8 tests; local proxy-chain run `[201,201,429]` despite spoofing. **Confirmed in production:** log shape `internal < proxy < client`; 31 requests with rotating spoofed XFF hit 429 at the limit. Residual: distinct real clients not tested from production (one network); if Render's chain ever changes, re-check the log line. Uvicorn access logs still show the left-most (spoofable) address. |
| L24 | Partly addressed: a scheduled workflow exists on branch (keepalive), still no test CI. |
| Others | Unchanged; disclosed. |

## Data corrections from the claim re-check

Hasura and Fractal: Applied 6 Dec 2026 at your request: in `backend/scripts/build_dataset.py` (documented curation entries; `data/startups_india.json` regenerated) and in production by one transaction (4 rows updated, counts unchanged, 45/91 backgrounds preserved). Others below remain proposals.
From the 30-claim random re-check (seed 20261206) of the cited pages:

| Record | Finding | Proposed change |
|---|---|---|
| Hasura (now PromptQL) — source promptql.io/about | Page: "PromptQL is built by the team at Hasura". Hasura's blog "From GraphQL to PromptQL: A New Chapter Begins" (hasura.io/blog/from-graphql-to-promptql-a-new-chapter-begins) frames PromptQL as a product; no primary source states a corporate rename | Rename display to "Hasura (maker of PromptQL)" and reword `supports` to "PromptQL is built by the Hasura team" (METHODOLOGY already uses this wording) |
| Fractal Analytics — Srikanth Velamakanni designation, cited to Wikipedia | Fractal's own page (fractal.ai/about-us/leadership-team/srikanth-velamakanni/) states he is "Whole-time Director and Group Chief Executive and Executive Vice-Chairman of Fractal" | Replace the founder's `source_url`/evidence with the Fractal page; keep the designation |
| Yellow.ai about-us | Raw HTML carries the address as a Cloudflare `data-cfemail` value that decodes exactly to the stored contact | **Supported — no change** |
| M2P Fintech `help@m2pfintech.com` | Present, but offered for newsletter sign-up, not general contact | Keep as company inbox but add a note "newsletter address" or downgrade confidence |
| Plane `squawk@plane.so` | Present only as an unlabelled mailto in a funding blog post | Downgrade to *Public source, unconfirmed* or find an official contact page |
| Plane founders (TechCrunch), Neysa (Blackstone) | Source returned HTTP 403 to the audit fetcher | Re-check in a normal browser; add an official-site citation as a second source |
