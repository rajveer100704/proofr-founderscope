# Independent spot-check of the dataset (2026-12-05)

A random sample (seed 7) of 14 founder claims and 12 email claims from `startups_india.json` was re-checked
against the cited `source_url` by a separate reviewer pass that did not take part in the original research.

| Claim type | Checked | Supported | Partial | Not supported | Unreachable |
|---|---|---|---|---|---|
| Founder name + role at startup | 14 | 14 | 0 | 0 | 0 |
| Published email address | 12 | 11 | 1 | 0 | 0 |
| **Total** | **26** | **25** | **1** | **0** | **0** |

**Partial:** `ankit@signoz.io` — page text reads "ankit at signoz dot io" but its `mailto:` link points to
`pranay@signoz.io`. Already flagged in `backend/scripts/build_dataset.py` (`CONTACT_REVIEW`), so its confidence is
lowered to *medium* with a review note.

**Observations**
- `info@deeptek.ai` and `hello@gnani.ai` appear only in schema.org markup (not in visible text). Re-verification
  must read raw HTML; text-only fetchers miss them.
- Two evidence quotes (Kissflow, Sarvam AI) were weaker than the page itself; the claims are still supported.

Founders checked: Juspay/Vimal Kumar, CoRover/Manav Gandotra, Vue.ai/Ashwini Asokan, TrueFoundry/Abhishek Choudhary,
BrowserStack/Ritesh Arora, Cashfree/Reeju Datta, SigNoz/Pranay Prateek, Chargebee/Saravanan KP,
Kissflow/Suresh Sambandam, Simplismart/Devansh Ghatak, BrowserStack/Nakul Aggarwal, Sarvam AI/Vivek Raghavan,
DeepTek/Aniruddha Pant, Atomicwork/Kiran Darisi.
