# FounderScope — Methodology

**India-first founder intelligence and outreach workspace**
Submission for the Proofr Founding Full-Stack Tech Internship · December 2026

> All numbers in this document come from the shipped database (`data/startups_india.json`, verified 5 Dec 2026)
> and from test runs of the shipped code. Anything not built yet is labelled **future work**.

---

## 1. Approach

### The problem as we understood it

Cold outreach to founders fails for three predictable reasons:

1. **Wrong people.** Senders mass-mail lists that have nothing to do with their background, so the hit rate is near zero.
2. **Generic or false personalisation.** "Loved your recent talk!" written by a template or an LLM that never saw the talk. Founders spot it instantly, and it burns trust.
3. **Bad contact data.** Guessed `firstname@company.com` addresses bounce or reach the wrong person, and nobody can say where an address came from.

Mapped (the reference product) shows the right workflow: profile → relevant people → their background → personalised drafts →
tracking. The assignment adds a harder constraint: build your **own database of Indian startups**, honestly sourced, and keep the
whole thing frugal.

FounderScope's thesis: **a smaller list you can defend is worth more than a large list you can't.** Every recommendation should
come with a reason, and every sentence in an email with a source.

### What we built, and how we went from a minimal brief to a product

#### Workflow (all implemented)

| Step | What the user does | How FounderScope handles it |
|---|---|---|
| 1. Background | Upload a PDF/DOCX CV or fill in a form; or click **Demo mode** | Local parsing (PyMuPDF / python-docx) into an editable draft; nothing saved until the user confirms |
| 2. Discover | Search / filter founders by sector, city, stage, email availability | Deterministic five-part match score, ranked |
| 3. Inspect | Open a founder page | Sourced fields marked *Sourced*, missing ones *Not publicly available*; contacts with verification checks; every source with evidence quote and date |
| 4. Draft | Generate, regenerate, edit, preview, copy | Fact-grounded template; a **facts panel** lists every claim used and where it came from |
| 5. Test | Export a `[TEST]` `.eml` or `mailto:` to **their own** address | Server refuses any other recipient; "Send to founder" is blocked by policy |
| 6. Track | Update status, notes, follow-up dates | Lightweight CRM; dashboard figures are live database counts |

#### Adopted from Mapped
Profile-driven discovery, a person page with background, per-person drafts and an outreach pipeline.

#### Changed or improved
- **Provenance is a first-class feature.** Mapped shows contacts; FounderScope shows *where each fact came from* (source URL,
  evidence quote, date checked, reviewer notes about conflicts).
- **Explainable ranking.** The score breaks down into weighted components with the exact keywords that matched. No black-box AI score.
- **Hallucination-proof drafts.** Emails are assembled only from stored facts, and the facts are shown beside the draft.
- **Safety by construction.** The product cannot email founders. Test exports work only to the user's own saved test address,
  and are refused for any address on a startup's domain.
- **Zero-account demo.** Reviewers click one button and get an isolated workspace seeded with a fictional profile.

## 2. Data sourcing

### The database we built

#### Size (actual)

| Metric | Count |
|---|---|
| Startups | **39** |
| Founders (each with a citation) | **91** |
| Source rows | **288** (129 startup-level + 91 founder citations + 68 founder-background citations), across **71** distinct domains |
| Founders with a self-published email | **2** (2%) |
| Startups with an official company inbox | **25** |
| Contact addresses total | **38**: **36 company inboxes** (shared `hello@`/`contact@`-style addresses, never presented as a founder's email) and **2 founder-published** addresses |
| Founders with LinkedIn URL *linked from an official page* | **16** |
| Founders with a sourced professional background | **85** of 91 (45 from the first research pass, 40 added on 7 Dec 2026) |

#### Founder background research (7 Dec 2026)
The first pass gave 45 of 91 founders a background. A second pass researched the other 46 from free public pages, in order of
preference: the startup's own pages (leadership pages, author bios, company blog), investor pages, interviews and reputable
publications. LinkedIn, Crunchbase-style aggregators and paywalled pages were not used. Every new background:
- cites at least one page with a **verbatim quote**, stored as a source row linked to that founder (68 such rows);
- was **machine-checked**: the quote had to appear on the live page after normalising whitespace and entities (73 quotes checked,
  2 rejected because the page text did not match; those founders kept another verified quote);
- says only what its quotes state (past roles in past tense; reviewer edits removed words the quotes did not support).

Result: **40 added, 85/91 covered.** Six founders stay *Not publicly documented*: two had only aggregator or LinkedIn-derived pages,
two had nothing beyond their name and title, one source named no employer or role, and one candidate page could not be tied to
the right person. No background was written for them.

#### How we chose startups we would want to work at
- Technology companies founded in India or with a substantial Indian founding team and Indian base.
- Focus on segments useful to a technical job-seeker or builder: AI, AI infrastructure, conversational AI, developer tools, B2B SaaS,
  enterprise software, fintech infrastructure, plus martech, HR tech and one deep-tech company.
- A mix of early (Seed / Series A) and established companies, because early-stage companies are where cold outreach works best
  and established ones anchor recognisability.
- **Inclusion rule:** a company is kept only if at least one fetched public page names its founders. Smallest.ai was researched
  and **dropped** because no source stated an Indian headquarters.

#### Distribution (actual)

**By sector:** Developer Tools 8 · Fintech Infrastructure 8 · Enterprise Software 4 · Conversational AI 4 · AI / ML 4 ·
Marketing Tech 3 · AI Infrastructure 3 · B2B SaaS 2 · HR Tech 2 · Deep Tech 1

**By city (normalised):** Bengaluru 21 · Mumbai 6 · Chennai 4 · Hyderabad 4 · Delhi NCR 3 · Pune 1

**By stage:** Unknown (not sourced) 14 · Series C+ 12 · Series B 6 · Series A 3 · Seed 2 · Public 1 · Bootstrapped 1

Several companies run a US head office alongside their Indian base (e.g. Postman, TestMu AI/LambdaTest, ToolJet, CleverTap).
The `headquarters` field stores what the source says, e.g. *"San Francisco (India offices: Noida, Bengaluru)"*. For filtering,
the first Indian city mentioned is used, and a reviewer note on the source records the ambiguity.

#### Data model

```
startups(id, name, slug, website, domain UNIQUE, description, sector, stage, headquarters, profile_url, source_url, last_verified)
founders(id, startup_id→startups, name, name_key, designation, background, linkedin_url, other_links, source_url, evidence, last_verified)
          UNIQUE(startup_id, name_key)
founder_contacts(id, startup_id→startups, founder_id→founders NULL for company inbox, email UNIQUE, contact_type,
          source_url, evidence, verification_status, confidence, checks JSON, last_verified)
sources(id, startup_id→startups, founder_id→founders NULL, source_name, url, supports, evidence, date_checked, notes)
```

User-workspace tables: `profiles`, `saved_founders`, `email_drafts`, `outreach`, `activities`.

### How the startups and founders were sourced

#### Sources, in priority order
1. Official company websites (about, team, leadership, contact pages): **78 of 129** startup-level citations (60%).
2. Accelerator / investor portfolio pages (Y Combinator company pages, Accel, Kalaari, Insight Partners, Blackstone).
3. Reputable Indian and global business press: Inc42 (14), TechCrunch (10), YourStory (4), Entrepreneur India (4),
   Venture Intelligence, Analytics India Magazine, The News Minute.
4. Wikipedia, only as a secondary source (4 citations), never as the sole source for an email.

#### Process (as actually run)
1. **Seed list** of ~40 candidate companies across target sectors and cities.
2. **Parallel research passes** (three batches of 13–14 companies). For every claim the researcher fetched a public page and
   recorded the URL plus a **verbatim evidence quote of 25 words or fewer**. Rules:
   - No login-walled or blocked sites (LinkedIn and Crunchbase were never fetched). Sites that refused automated access were skipped in favour of other sources.
   - LinkedIn URLs are recorded **only if an official page links to them**. None were constructed.
   - Funding stage is recorded only if a fetched page states the latest round; otherwise `Unknown`.
   - Emails are recorded only if printed on an official page; never inferred from a pattern.
3. **Merge and curate** (`backend/scripts/build_dataset.py`). Duplicates are merged (Darwinbox was researched twice).
   Every manual decision is written in code with its reason, for example:
   - Whatfix co-founder Khadim Batti appears on the official page *In Memoriam*, so he is **excluded as an outreach target**.
   - `ankit@signoz.io` is printed on the page, but its `mailto:` link points to `pranay@signoz.io` (re-checked on 5 Dec 2026), so its status is downgraded to *Public source, unconfirmed* and its confidence to *medium*, with the review note shown in the UI.
   - 21 startup-level notes on conflicts: renamed companies or products (LambdaTest → TestMu AI; Hasura, whose cited page says PromptQL is built by the Hasura team), dual HQs, disputed founder counts (DeepTek), ambiguous titles (Skyroot), subsidiaries (Setu/Pine Labs).
4. **Validated import** (`app/importer.py`). A Pydantic schema enforces a source URL on every startup and founder, known sectors and stages,
   and `linkedin.com` hosts for LinkedIn fields. Duplicate detection checks website domain, normalised company name, founder within startup and email.
5. **Independent audit (sample, not the full dataset).** A separate reviewer re-fetched a random sample of **26 claims**: 14 founder claims and 12 email claims.
   Result: **25 supported, 1 partial (the SigNoz address already flagged), 0 unsupported** (`data/AUDIT.md`). The audit covers that sample only.
   Separately, an automated completeness check confirms that all 39 startups and all 91 founders carry a source URL and a verbatim evidence quote.

#### Missing, outdated and conflicting records
- **Missing** values are stored as `NULL` and shown in the UI as *Not publicly available*. Nothing is filled in to look complete.
- **Outdated:** every record carries `last_verified`. Stages are the most perishable field, so 14 of 39 are deliberately `Unknown`.
- **Conflicting:** where sources disagree, the more official source wins, and the conflict is recorded as a note on the source and shown on the founder page.

## 3. Email-finding method

### What we publish and how we found it

**What we publish:** only addresses that appear on an official page, typed as either
- `founder_public`: a founder's own address published by the company or the founder (2 in the dataset, both on SigNoz's About page), or
- `company_general`: `hello@`, `contact@`, `sales@`, `support@` and similar from an official contact page (36). These are shared
  company inboxes. The UI labels them *Company inbox only* on cards and *Company general inbox: not this founder's personal email*
  on founder pages, and never counts them as founder emails. Discover filters separately on *Founder-published email* (2 founders)
  and *Company inbox only* (63 founders across 25 startups).

**What we never do:** guess `firstname@domain` patterns, use paid enrichment APIs, run SMTP mailbox probes against real servers, or scrape
login-protected platforms.

**Missing contacts** are explicit. 89 of 91 founders have no personal address in the database, and the UI says so plainly:
*"No email address is published on the sources we checked. FounderScope never guesses addresses."*

**Technical checks applied** (`app/contact_validation.py`), stored per contact in `checks`:
| Check | Purpose |
|---|---|
| Syntax (RFC-style regex) | Rejects malformed addresses at import |
| Email domain matches the startup website (registrable-domain aware, e.g. `co.in`) | Catches look-alike or third-party domains |
| Published on the startup's own site | Distinguishes official from third-party sources |
| Source URL + evidence quote present | Provenance |
| Optional MX lookup (`mx_lookup`, dnspython) | Offline maintenance check only |

Status describes the **address and its source**, not the person: **verified_public_source** (*Published on official source*) when it is
published on the official site with a matching domain and no recorded conflict (36/38), and **sourced_unconfirmed** (*Public source,
unconfirmed*) otherwise (2/38: `sales@madstreetden.com`, whose domain differs from the product site, and `ankit@signoz.io`, whose page
link conflicts). Confidence levels are high, medium or low. No status means "this founder reads this inbox".

### How we would check that an address works

**What the checks cannot guarantee:** that a mailbox exists, that a founder personally reads it, or that a message will be delivered.
**An MX record only shows that the domain accepts mail; it says nothing about deliverability to a specific address.** Markup-only
addresses (e.g. inside schema.org JSON) need raw-HTML re-checks, which the audit confirmed.

**Checking that an address actually works.** No free, ethical check proves a specific mailbox is read. Before any real outreach we would
verify in increasing order of cost and certainty, stopping as soon as an address fails:
1. **Static checks (built):** syntax, domain matches the startup's site, published on an official page with an evidence quote.
2. **Domain check (built, optional):** an MX lookup confirms the domain accepts mail. It says nothing about the mailbox.
3. **Freshness check (future work):** re-fetch the source page and confirm the address is still printed there; drop it if it has gone.
4. **Delivery check on the first real send (future work):** the user sends from their own mailbox, one message per founder, and FounderScope would record
   hard bounces (5xx) as *invalid* and remove the address. A reply is the only proof that a person reads it. We do not use SMTP
   `RCPT TO` probing: many servers accept all addresses, it can look like abuse, and it is not reliable.
5. **Paid verification APIs** are possible but were deliberately not used (no paid APIs in the brief); they also only estimate
   deliverability.

### Cost per 1,000 founders

| Cost item | Per 1,000 founders | Basis |
|---|---|---|
| Software, APIs, hosting | **₹0** | Public pages, free tiers, no enrichment or verification API |
| Research time to identify founders and find published emails | **70–110 researcher-hours** (~430 startups at 10–15 min each) | Estimate for a human researcher, not measured at scale (see Costs) |
| Audit time (10% sample per batch) | **~10 hours** | Projection |
| Money, if research time is paid | **hours × hourly rate** — e.g. at an *illustrative* ₹250–₹500/hour, roughly **₹20,000–₹60,000** | Rate is an assumption, not a quote |
| Expected yield | On this sample, **2% of founders** had a self-published address and **64% of startups** an official company inbox (25/39) | Measured on 91 founders / 39 startups; may differ at scale |

So the honest answer is that 1,000 founders cost **time, not software**, and most of them will be reachable only through a company
inbox or a warm introduction, because few founders publish a personal address.

## 4. Matching and personalisation

### How we match and rank people

Free text (CV, startup description, founder bio) is mapped to a controlled vocabulary of **47 concepts** (31 skills, 16 domains),
each with synonyms (`app/vocabulary.py`). Matching compares concept sets, so every point traces to a keyword in stored data.

```
score = 100 × ( 0.30·Skills + 0.25·Domain + 0.20·Product + 0.15·Experience + 0.10·LocationRole )      each component ∈ [0,1]

Skills       = |user skill concepts ∩ startup/founder skill concepts| / min(3, |startup skill concepts|)
Domain       = max( |interest concepts ∩ startup domain concepts| / min(2, |domain concepts|),  0.75 if sector ∈ user interests )
Product      = |concepts in user projects+achievements ∩ concepts literally in startup description| / min(3, |description concepts|)
Experience   = |concepts in user work experience ∩ all startup concepts| / min(3, |startup concepts|)
LocationRole = 0.5·location (1 if HQ city preferred or no preference/remote)
             + 0.3·stage    (1 preferred, 0.5 if stage Unknown, 0 otherwise)
             + 0.2·role     (1 technical founder & technical user, 0.75 founder/CEO, 0.5 other)
```

**Why these weights.** Skills (30%) come first because the user's capabilities are what the founder is buying. Domain interest (25%)
predicts whether the user will be credible and motivated. Product/project overlap (20%) gives the strongest personalisation hook.
Experience (15%) is weighted below skills because students have little of it. Location and stage (10%) are mostly preferences, not fit.
Weights live in one dict (`app/config.py → MATCH_WEIGHTS`) and are normalised if changed.

**Design choices.** Overlaps divide by a small cap rather than the full set, so a long description doesn't dilute the score.
Sector-implied concepts (e.g. "Fintech Infrastructure" implies *APIs*) are allowed but **labelled as implied** in the UI. An unknown
stage is treated as neutral (0.5), not as a mismatch.

**Interpretability.** Each card shows the score, a one-sentence explanation and matched keywords. The founder page shows every
component as *weight × score = points*, with its matched keywords and a plain-language detail line.

**Sanity check (actual output):** the AI/infra demo profile ranks Simplismart and Sarvam AI founders at 93, TrueFoundry at 86 and
Skyroot Aerospace at 8. A different CV (frontend / low-code / dev-tools) puts Appsmith at 94 and Postman at 84. Rankings follow the profile.

### How we keep each email true and personal

`app/email_gen.py` builds a draft from five inputs: the user's profile, the founder's sourced designation, the startup's sourced
description, the match result and the user's outreach purpose.

Structure: personalised subject → opening that cites the startup's focus *using words that literally appear in its sourced description*
→ why this founder (their sourced title) → connection to the user's most relevant experience and project (chosen by concept overlap)
→ overlapping skills phrased in the user's own words → one small ask → signature.

**How hallucination is avoided**
- Every factual sentence comes from a `fact()` record with its source type (*founder source*, *startup source*, *your profile*,
  *match engine*) and URL. The list is returned with the draft and shown in the UI.
- Founder biographies are **not** used in prose, to avoid creepy or wrong flattery. Only the sourced designation is used.
- When data is thin the draft gets *more generic*. With no profile experience it inserts a visible placeholder asking the user to
  add one, rather than inventing a connection.
- A unit test asserts that drafts never contain stock fabrications ("congratulations on your funding", "loved your talk", "met you").
- Concepts implied only by a startup's sector are a ranking aid and are labelled as such; drafts never present them as facts
  about the company.
- **Regenerate** cycles deterministic variants of the opening, subject and ask. The facts never change.

## 5. Tools and AI used

| Category | Tool | Role |
|---|---|---|
| **Runtime** (what the app needs) | Python 3.12+, FastAPI, Pydantic 2, SQLAlchemy 2, PostgreSQL (Supabase Free, production) or SQLite (local default), PyMuPDF, python-docx, email-validator, dnspython (optional) | API, data, parsing |
| | Next.js 15, React 19, TypeScript, Tailwind CSS 4, lucide-react | Frontend |
| | **No LLM or paid API at runtime.** Matching and drafting are deterministic Python. | |
| **Development** | Claude Code (Anthropic's AI coding agent, Claude Opus 5.5) | Wrote code, ran tests, drove the browser for end-to-end checks |
| | Claude research sub-agents with web search and web fetch | Parallel public-source research of startups and founders, plus the independent audit |
| | pytest, Vitest, Testing Library, Chrome (via automation) | Testing |

## 6. Tech stack and architecture

```
 Browser ── Next.js 15 (Vercel, static + client components) ──HTTPS/JSON──▶ FastAPI (Render free tier)
                                                                          │  routers: database, profile, emails, outreach
                                                                          │  services: matching · email_gen · cv_parser · contact_validation
                                                                          ▼
                                                             SQLAlchemy ─▶ PostgreSQL on Supabase (production) | SQLite (local)
                                                                          ▲
                        data/research/batch_*.json ─▶ scripts/build_dataset.py ─▶ data/startups_india.json ─▶ importer (auto-seed)
```

- **Frontend:** App Router pages for Landing, Dashboard, Profile, Discover, Founder, Saved, Email Workspace, Outreach Tracker and
  Database. A typed API client handles loading, error and empty states throughout. The workspace id and its secret token live in `localStorage`.
- **Backend:** 30 REST endpoints, Swagger at `/docs`. CV files are parsed in memory and never written to disk (5 MB limit,
  type and magic-byte checks, 15-page PDF limit, DOCX decompression-size guard).
- **Workspace isolation (no accounts):** creating a profile or demo returns a random 256-bit **workspace token** once; the server stores
  only its SHA-256 hash. Every endpoint that touches workspace data (profile, saved founders, drafts, test export, tracker, activity,
  dashboard, personalised founder views) requires the token in `X-Workspace-Token` and checks that the profile, draft or outreach record
  belongs to it. A wrong or missing token gets the same 404 as a non-existent id, so ids cannot be enumerated. 18 automated
  cross-workspace attack cases cover this. Users can delete their workspace (all rows) from the profile page.
- **Public-deployment controls:** `WORKSPACE_TTL_DAYS` (set to 7) deletes workspaces after 7 days of inactivity (any authorised use of a
  workspace resets the timer; the purge runs at startup and whenever a workspace is created); per-IP hourly rate limits on workspace
  creation and CV parsing; CORS allows only the exact production origin (no wildcard) and the `Content-Type` and token headers; API
  responses are `no-store` with `nosniff` and frame denial. A `DEMO_ONLY=true` switch disables custom profiles and CV upload entirely;
  it is **off in production** and intended for deployments without a persistent database.
- **What this is not:** a user-account system or an authenticated SaaS. Workspaces are anonymous and token-protected: there is no
  login, password, email verification or **account recovery**. Whoever holds a workspace token controls that workspace, and a lost
  token (cleared browser storage, another device) means the workspace cannot be reopened; it is then deleted by the TTL. It isolates
  anonymous workspaces from each other; it has not been penetration-tested.
- **Deployment (see README):** `render.yaml` describes the API service: Render free plan (`DEMO_ONLY=false`, 7-day inactivity TTL)
  backed by a free Supabase PostgreSQL database through its IPv4 session pooler (`sslmode=require`; SSL enforced; Supabase Data API
  disabled and API roles revoked, so only the backend can reach the tables). The frontend runs on Vercel. **Persistence:** the founder
  dataset ships in the repository and is re-imported automatically whenever the database is empty, so it survives every restart
  (verified by simulating a wiped disk: 39 / 91 / 220 / 38 re-seeded, no duplicates on a normal restart). **Workspaces persist across
  restarts and redeploys (tested live on 6 Dec 2026). Any workspace use resets the 7-day inactivity timer.**
- **Production behaviour (live since 6 Dec 2026):** anyone can create a custom profile by hand or from a **PDF or DOCX CV**. CVs are parsed
  in memory (PyMuPDF / python-docx) into an editable draft and the file is never stored; only the fields the user saves are persisted.
  Demo mode remains available. **Sending email to founders stays disabled**: the only outbound path is a `[TEST]` `.eml` / `mailto:`
  export addressed to the user's own saved test address, and the server refuses every other recipient. No mail provider is connected.

## 7. Costs

### Actual costs to date
| Item | Cost |
|---|---|
| Runtime APIs / LLMs | ₹0 (none used) |
| Hosting (Vercel Hobby, Render free, Supabase Free) | ₹0 within free-tier limits |
| Data acquisition | ₹0 (public pages only) |
| AI coding assistant | Existing subscription; no incremental spend tracked for this project |

### Free-tier assumptions
Render free services sleep after inactivity (~30–60 s cold start) and have ephemeral disks, which is why workspaces live in Supabase.
Supabase Free provides a 500 MB database and 5 GB of monthly egress, has no automatic backups, and pauses a project after about a week
without database activity. Vercel Hobby is for non-commercial use. All are adequate for a demo, not for production.

### Projected: researching and maintaining 1,000 founders (hypothetical)
Our data averages **2.3 founders per startup** (91/39), so 1,000 founders means about **430 startups**.

**Process (reproducible and ethical):**
1. *Candidate discovery:* public accelerator and investor portfolio pages (YC, Surge, Antler India, 100X.VC, Accel, Peak XV,
   Blume, Kalaari), Startup India / DPIIT recognitions, Inc42/YourStory funding round-ups, and GitHub organisations of Indian
   devtools companies. Shortlist by sector and stage.
2. *Founder identification:* official about/team page first, then a portfolio page, then press. Require a **title on an official page or
   two independent reputable sources** before a person enters as a founder. Record title exactly as stated.
3. *Email discovery:* official contact/team pages, founders' own blogs/personal sites, GitHub profile pages where the founder chose to
   publish an address, and conference speaker pages. **Never pattern-guess.** If nothing is published, store `NULL` and route outreach via
   the company inbox or a warm intro.
4. *Validation:* syntax, domain match, provenance, optional MX (domain level only). Then sample **10% of records** for independent re-check
   per batch, and block the batch if more than 2% of sampled claims are unsupported.
5. *Organisation:* the current schema already supports this. Batches arrive as JSON/CSV and go through the same validated importer,
   with duplicate detection by domain and normalised name.
6. *Maintenance:* refresh stage and title fields quarterly. Re-fetch each `source_url` and diff the evidence quote (**future work**: an
   automated change detector). Flag 404s and changed titles for review.

**Effort estimate (projection, not measured at scale):** our assisted pipeline produced 39 startups / 91 founders with sources in
5–13 minutes of agent wall-clock per batch of 13–14 companies (three batches ran in parallel), plus a curation and audit pass. A careful human researcher with
tooling might take **10–15 minutes per startup**, so 430 startups ≈ **70–110 researcher-hours**, plus about **10 hours** of audit sampling.
Quarterly maintenance is roughly 25% of that. Software and service costs stay **₹0 on free tiers** up to a few thousand records. A paid
Postgres plus an always-on API would be the first real cost, at an order of magnitude of USD 15–30/month on mainstream hosts
(**assumption; check current pricing**).

## 8. Limitations and trade-offs

- **Contacts are sparse by design.** 2% of founders have a self-published address. This is the honest public-web ceiling without paid
  enrichment, and the product leans on company inboxes and clear labelling instead.
- **Coverage skews to well-known companies** with good public pages, and to Bengaluru (21/39). Seed-stage companies are under-represented
  because they publish less.
- **Staleness.** Stages and titles change. 14 stages are `Unknown` rather than guessed.
- **Matching is lexical.** A 47-concept vocabulary misses synonyms it doesn't know and can't judge seniority or quality. Sector-implied
  concepts are a heuristic, though it is labelled in the UI.
- **Drafts are templated.** They are honest but less fluent than an LLM. The trade-off was intentional: no paid API, no hallucination.
- **CV parsing is heuristic.** It works well on standard single-column resumes but may mis-split multi-column layouts or scanned PDFs
  (scanned PDFs are rejected with a clear message). Every field is editable for this reason.
- **No user accounts and no account recovery.** Workspaces are anonymous and isolated by an unguessable per-workspace token, not by login. Clearing browser storage or switching device loses access to a workspace for good (it is then purged by the TTL). The in-memory rate limiter is per instance, resets on restart, and keys on the client address. Because Cloudflare and Render append to `X-Forwarded-For`, the limiter walks that header from
  the right and skips non-public hops and Cloudflare's published ranges, so a caller-supplied value is never used (fixed after the
  final audit; the production proxy chain is confirmed from a one-line, address-free log after deploy). Rate limiting is an abuse
  brake, not an identity control. Deployments without a persistent database should run `DEMO_ONLY=true`.
- **Free-tier infrastructure:** the Render API sleeps after inactivity (~30–60 s cold start). A free Supabase project pauses after about
  a week without database activity (the API then fails until it is resumed from the Supabase dashboard), is capped at 500 MB of storage
  and 5 GB of egress per month, and has no automatic backups, so a database loss would lose workspaces (the founder dataset re-imports
  from the repository).

## 9. Beyond the product

### Roadmap (future work)

1. **Change detection on sources.** Nightly re-fetch of every `source_url`, diffing the stored evidence quote. Alerts like *"X is no
   longer listed as CTO"* or *"Y announced a Series A"* keep the data alive and create timely, legitimate reasons to write.
2. **Warm-path finder.** Map shared colleges, ex-employers and accelerator cohorts between the user's CV and the founder's sourced
   background, then suggest an intro path before a cold email.
3. **Optional local LLM polish.** Run an open-weight model (e.g. via Ollama) to smooth the template, constrained to rewrite *only* the
   facts list and with a verifier that rejects any sentence not entailed by a fact.
4. **Semantic matching.** Add open-source sentence embeddings alongside the keyword engine, keeping the per-component explanation.
5. **Community contributions with review.** Users submit a founder or correction with a URL. It enters a moderation queue and goes through the same importer.
6. **Hiring-signal layer.** Parse public careers pages to show *"currently hiring for backend roles"* as a sourced fact.
7. **Relationship CRM.** Gmail/Outlook OAuth (user-initiated) to log real replies automatically, with reminders for follow-ups.
8. **Ethics and compliance.** Honour opt-out requests from founders, keep data minimisation in line with India's DPDP Act 2023, and add per-source licence notes.


### Engineering it to scale
- **Ranking cost:** every Discover and dashboard request scores all founders in Python. Measured locally, ranking 1,001 founder records
  took about 2.5 s on one CPU (91 founders: about 0.25 s); the free Render instance is slower. At 1,000+ founders, cache each founder's
  extracted concepts at import time and keep per-profile scores until the profile changes, so a request only sorts stored numbers.
- **Data pipeline:** the importer already validates, de-duplicates and reports rejections per batch; at scale it needs a review queue
  for rejected rows and a scheduled freshness re-check of every `source_url`.
- **Infrastructure:** the first paid step would be an always-on API and a backed-up Postgres; everything else fits free tiers.

### Product direction
FounderScope should stay a trust-first tool rather than become a volume mailer. Today every founder fact it shows or writes into a
draft points to a cited page, and it never sends mail itself (built). The next addition is **source freshness**: a scheduled re-check
of each cited page, so a new funding round or a changed title becomes a timely, verified reason to write and stale facts are flagged
instead of reused (future work). Scaling to 1,000+ founders means moving research and re-checks into background jobs, caching each
founder's extracted concepts at import and keeping per-profile scores until the profile changes (future work). The longer-term
direction is a place where students discover companies and founders worth working with: fewer, better-researched messages.

## Appendix A. Testing and validation

**Automated (all passing at submission time)**
- **Backend: 92 pytest tests.** These cover the matching engine (weights, determinism, bounds, aliases, neutral unknown stage, custom weights),
  data pipeline (validation, duplicate startups, founders and emails, rejection of unsourced founders and fake LinkedIn hosts, background citations stored as founder-linked sources,
  contact status rules, registrable-domain logic, and a test that the **real shipped dataset imports with zero rejections**), API
  (profile CRUD and validation errors, search, filters and ranking order, founder detail provenance, save and unsave, draft
  generate, edit, persist and regenerate, test-send recipient policy, blocked founder send, outreach CRUD, dashboard counts, demo isolation,
  empty database, CV upload success, 415, 422 and 413 errors), email-generator honesty, and **security** (token issued once and stored
  hashed, 18 parametrised cross-workspace attacks on every workspace endpoint, identical 404s for foreign and missing ids, workspace
  deletion, TTL purge, demo-only mode, rate limiting, CORS and security headers, PDF page limit, conflict-flagged contacts downgraded),
  and **inactivity-based expiry** (12 cases: every workspace mutation resets the 7-day timer, idle workspaces expire, wrong tokens do not refresh).
  Fourteen regression tests from the final audit cover rate-limit client identification behind proxies (spoofed
  `X-Forwarded-For` values are ignored; separate clients keep separate limits), sector-implied concepts never appearing as company facts in drafts, the
  "machine learning" ≠ education vocabulary fix, and CV parsing of education headings, one-line jobs and labelled skill lists.
- **Frontend: 14 Vitest + Testing Library tests.** These cover the API client (query building, error flattening, unreachable backend,
  multipart upload, workspace-token header, email-type filter) and components (match breakdown math, accessible score ring, founder card honesty, company inbox never shown as a founder email, tag input, chip select).
- **Production build:** `next build` passes type-checking and lint.

**Manual end-to-end (Chrome, against the production build)**
Landing (live counts) → demo mode → dashboard → search "payments" (6 results) → founder page (breakdown, sourced and missing fields,
provenance) → draft → regenerate → **send to founder: blocked** → export to non-profile address: refused → set test email in
profile → export: `[TEST]` .eml generated and tracker moved to *Test prepared* → tracker status *Replied* and note persisted after reload →
database page → leave workspace → upload a fictional CV → profile created → re-ranked results. The console showed no errors.
Mobile layout was checked at 390 px, and an overflow bug found there was fixed.
Re-run on 5 Dec 2026 after the security changes, on a freshly created database (39 / 91 / 220 / 38 seeded): demo → *Founder-published
email* filter (2 SigNoz founders) → Ankit Nayan page shows *Public source, unconfirmed* with the review note → draft → blocked founder send
(logged) → regenerate → export to a startup address refused (403) → `[TEST]` .eml to the profile address → tracker status persisted after
reload → another workspace's data returned 404 from the browser → fictional CV upload created a new workspace → *Delete this workspace*
removed it. No console errors.

**PostgreSQL migration checks (6 Dec 2026)**
- **Staging** (local API against the new Supabase database, `DEMO_ONLY=false`): 9 tables, 25 indexes and 14 foreign keys created
  idempotently; seed 39 / 91 / 220 / 38 with no duplicates on reseed; foreign-key rejection and rollback, JSON fields, `ILIKE` search
  and time-zone-aware timestamps verified; 25 API acceptance checks passed (fictional PDF and DOCX CVs, invalid / oversized / wrong-type
  uploads rejected, token isolation, test-only export, blocked founder send, tracker), and workspaces survived an API process restart.
- **Production** (public site and API, fictional data only, test workspaces deleted afterwards): 20 checks passed, including custom
  profile creation from PDF and DOCX CVs in the browser, profile update, draft and `[TEST]` export, blocked founder send, tracker,
  workspace isolation, persistence across a Render restart, inactivity expiry (an idle 8-day workspace purged, a recently used one
  kept), CORS and console clean, API error handling, and database stability (20 consecutive database-backed requests, all 200).

**Known gaps:** no automated browser E2E suite (the flows were run manually), and no load testing.

## Appendix B. Conclusion

FounderScope is a working, end-to-end cold-outreach workspace built around one principle: **only say what you can source.** It ships
a 39-startup / 91-founder Indian database where every claim links to its evidence. Its matching engine shows its arithmetic, its email
composer cannot invent facts, and its sending path is deliberately safe. It runs on free tiers with no paid APIs. The same importer, schema and audit loop that built this
dataset scale to 1,000+ founders by adding researcher hours, not infrastructure.
