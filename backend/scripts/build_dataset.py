"""Merge research batches into data/startups_india.json and apply documented curation decisions.

    python scripts/build_dataset.py

Every manual decision is listed below with its reason, so the published dataset is reproducible
from the raw research files in data/research/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.importer import normalize_key  # noqa: E402

RESEARCH = ROOT / "data" / "research"
OUT = ROOT / "data" / "startups_india.json"

# (startup, founder) -> reason.  Excluded people are never offered as outreach targets.
EXCLUDE_FOUNDERS = {
    ("Whatfix", "Khadim Batti"): "Official About page lists him 'In Memoriam' (1975–2026). Excluded from outreach targets.",
}

# email -> (forced confidence, review note)
CONTACT_REVIEW = {
    "ankit@signoz.io": ("medium", "Page text reads 'ankit at signoz dot io' but the underlying mailto link points to "
                                  "pranay@; recorded as published text, confidence lowered."),
}

# startup -> verification note attached to its primary source (conflicts / ambiguities found during research)
STARTUP_NOTES = {
    "Postman": "Official page: headquartered in San Francisco, founded in Bangalore.",
    "TestMu AI (formerly LambdaTest)": "Renamed from LambdaTest on 12 Jan 2026 per official page; global HQ San Francisco, India offices Noida and Bengaluru.",
    "Hasura (now PromptQL)": "hasura.io about page now redirects to promptql.io.",
    "ToolJet": "Official site lists San Francisco and Bengaluru; no source found for a Kochi office.",
    "SigNoz": "Venture Intelligence lists Bengaluru; YC company page lists San Francisco.",
    "Keploy": "HQ (New Delhi) and co-founder Shubham Jain sourced from Inc42 only; official site names Neha Gupta.",
    "Wingify (VWO)": "'Bootstrapped' per TechCrunch (no outside funding); Everstone acquired a majority stake in 2025.",
    "Darwinbox": "2025–26 rounds have inconsistent round labels across sources; stage recorded as Series C+ from the 2022 Series D.",
    "Yellow.ai": "First address listed on the official site is San Mateo (US); Bengaluru is the Indian office.",
    "TrueFoundry": "Described as 'Bengaluru and San Francisco-based'. An unverified aggregator claim about a 2026 merger was not used.",
    "Atomicwork": "Official site spells a co-founder's name two ways; 'Vijayasankar' (bio section) used.",
    "Mad Street Den (Vue.ai)": "YourStory calls it California-headquartered; Chennai is its Indian base. Unverified acquisition claims not used.",
    "Fractal Analytics": "Global HQ New York per official site; Mumbai per Wikipedia. Only founders with sourced current roles listed.",
    "Neysa": "Mumbai is the first office on the contact page, not an explicitly stated HQ.",
    "DeepTek": "Sources disagree on founding year (2017 vs 2018) and number of founders (2 vs 3).",
    "CleverTap": "Site labels San Francisco 'Global HQ'; Mumbai is the Indian office with a listed address.",
    "Chargebee": "YourStory: 'San Francisco and Chennai-based'; Thiyagarajan T as co-founder sourced from Entrepreneur India only.",
    "Setu": "Wholly owned subsidiary of Pine Labs since 2022; stage therefore Unknown.",
    "Keka HR": "Series A (Nov 2022, Inc42); later rounds could not be confirmed.",
    "Skyroot Aerospace": "Official page gives Naga Bharath Daka two titles (CTO and COO); COO recorded.",
    "IDfy": "Founder surname and HQ from Inc42 (Feb 2026); official story page gives first names only.",
}


def main() -> None:
    merged: dict[str, dict] = {}
    log: list[str] = []
    for path in sorted(RESEARCH.glob("batch_*.json")):
        for rec in json.loads(path.read_text(encoding="utf-8")):
            key = normalize_key(rec["name"])
            if key in merged:
                base = merged[key]
                known_urls = {s["url"] for s in base["sources"]}
                base["sources"] += [s for s in rec.get("sources", []) if s["url"] not in known_urls]
                known_emails = {c["email"].lower() for c in base["contacts"]}
                base["contacts"] += [c for c in rec.get("contacts", []) if c["email"].lower() not in known_emails]
                log.append(f"merged duplicate '{rec['name']}' from {path.name}")
                continue
            merged[key] = rec

    for rec in merged.values():
        kept = []
        for f in rec["founders"]:
            reason = EXCLUDE_FOUNDERS.get((rec["name"], f["name"]))
            if reason:
                log.append(f"excluded founder {f['name']} ({rec['name']}): {reason}")
                rec["sources"].append({"url": f["source_url"], "source_name": "Curation note",
                                       "supports": f"Exclusion of {f['name']}", "evidence": f.get("evidence"),
                                       "date_checked": "2026-12-05", "notes": reason})
                continue
            kept.append(f)
        rec["founders"] = kept
        for c in rec["contacts"]:
            if c["email"].lower() in CONTACT_REVIEW:
                conf, note = CONTACT_REVIEW[c["email"].lower()]
                c["confidence_override"] = conf
                c["review_note"] = note
        note = STARTUP_NOTES.get(rec["name"])
        if note:
            if rec["sources"]:
                rec["sources"][0]["notes"] = note
            else:
                rec["sources"].append({"url": rec["source_url"], "source_name": "Primary source", "notes": note,
                                       "date_checked": "2026-12-05"})

    data = sorted(merged.values(), key=lambda r: r["name"].lower())
    unused = set(STARTUP_NOTES) - {r["name"] for r in data}
    if unused:
        raise SystemExit(f"curation notes reference unknown startups: {unused}")
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(data)} startups, {sum(len(r['founders']) for r in data)} founders, "
          f"{sum(len(r['contacts']) for r in data)} contacts")
    for line in log:
        print(" -", line)


if __name__ == "__main__":
    main()
