"""Deterministic, explainable founder-matching engine.

score = 100 * sum(weight_i * component_i), every component in [0, 1]

  skills         30%  user skill concepts  ∩  startup/founder skill concepts
  domain         25%  user industry interests  vs  startup sector + domain concepts
  product        20%  concepts in user's projects/achievements/purpose  ∩  concepts in startup description
  experience     15%  concepts in user's work experience  ∩  all startup/founder concepts
  location_role  10%  preferred city (50%), preferred stage (30%), founder role fit (20%)

Each overlap is divided by a small cap (not by the full set size) so a startup with a long
description is not penalised: matching 3 of a startup's 3+ key skills is a full skills score.
No randomness and no model calls: identical inputs always give identical outputs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .config import MATCH_WEIGHTS
from .vocabulary import (
    ANYWHERE,
    INTEREST_TO_SECTORS,
    SECTOR_CONCEPTS,
    concept_kind,
    extract_concepts,
    normalize_city,
)

SKILL_CAP = 3
DOMAIN_CAP = 2
PRODUCT_CAP = 3
EXPERIENCE_CAP = 3

COMPONENT_LABELS = {
    "skills": "Skills match",
    "domain": "Domain match",
    "product": "Product / interest match",
    "experience": "Experience match",
    "location_role": "Location & role fit",
}


@dataclass
class ProfileFeatures:
    skills: dict[str, str]
    interests: dict[str, str]
    interest_sectors: set[str]
    product: dict[str, str]
    experience: dict[str, str]
    locations: set[str]
    any_location: bool
    stages: set[str]
    technical: bool


@dataclass
class TargetFeatures:
    sector: str
    stage: str
    city: str | None
    designation: str
    text_concepts: dict[str, str]           # found literally in description/background
    implied: set[str] = field(default_factory=set)  # implied by sector only

    @property
    def all_concepts(self) -> set[str]:
        return set(self.text_concepts) | self.implied

    def skills(self) -> set[str]:
        return {c for c in self.all_concepts if concept_kind(c) == "skill"}

    def domains(self) -> set[str]:
        return {c for c in self.all_concepts if concept_kind(c) == "domain"}


def _get(obj: Any, key: str, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _join(items) -> str:
    parts = []
    for it in items or []:
        if isinstance(it, dict):
            parts.append(" ".join(str(v) for v in it.values() if v))
        elif it:
            parts.append(str(it))
    return " . ".join(parts)


def profile_features(profile: Any) -> ProfileFeatures:
    skills_text = _join(_get(profile, "skills"))
    exp_text = _join(_get(profile, "experience"))
    proj_text = " . ".join([_join(_get(profile, "projects")), _join(_get(profile, "achievements")),
                            _get(profile, "outreach_note") or ""])
    interests = [str(i) for i in (_get(profile, "interests") or [])]

    skills = extract_concepts(" . ".join([skills_text, exp_text, proj_text, _get(profile, "summary") or ""]), "skill")
    # Explicitly listed skills take precedence for the keyword shown
    skills.update(extract_concepts(skills_text, "skill"))

    interest_sectors: set[str] = set()
    for i in interests:
        key = i.strip().lower()
        interest_sectors.update(INTEREST_TO_SECTORS.get(key, []))
        for sector in SECTOR_CONCEPTS:
            if sector.lower() == key:
                interest_sectors.add(sector)
    interest_concepts = extract_concepts(" . ".join(interests))
    for s in interest_sectors:
        for c in SECTOR_CONCEPTS[s]:
            if concept_kind(c) == "domain":
                interest_concepts.setdefault(c, s)

    locs = {normalize_city(l) for l in (_get(profile, "preferred_locations") or []) if l}
    any_loc = not locs or any((l or "").lower() in ANYWHERE for l in locs)
    technical = any(c in skills for c in ("Python", "JavaScript/TypeScript", "Machine Learning", "Java/JVM", "Go",
                                          "Cloud & DevOps", "React/Frontend", "Data Engineering", "LLMs / GenAI"))
    return ProfileFeatures(
        skills=skills,
        interests=interest_concepts,
        interest_sectors=interest_sectors,
        product=extract_concepts(proj_text),
        experience=extract_concepts(exp_text),
        locations={l for l in locs if l},
        any_location=any_loc,
        stages={s for s in (_get(profile, "preferred_stages") or []) if s},
        technical=technical,
    )


def target_features(founder: Any, startup: Any) -> TargetFeatures:
    text = " . ".join(filter(None, [_get(startup, "description"), _get(founder, "background")]))
    sector = _get(startup, "sector") or ""
    text_concepts = extract_concepts(text)
    implied = set(SECTOR_CONCEPTS.get(sector, [])) - set(text_concepts)
    return TargetFeatures(
        sector=sector,
        stage=_get(startup, "stage") or "Unknown",
        city=normalize_city(_get(startup, "headquarters")),
        designation=_get(founder, "designation") or "",
        text_concepts=text_concepts,
        implied=implied,
    )


def _ratio(n: int, cap: int, available: int) -> float:
    denom = min(cap, available) if available else cap
    return min(1.0, n / denom) if denom else 0.0


def score_match(profile: Any, founder: Any, startup: Any, weights: dict[str, float] | None = None) -> dict:
    w = dict(weights or MATCH_WEIGHTS)
    total_w = sum(w.values()) or 1.0
    w = {k: v / total_w for k, v in w.items()}

    p = profile_features(profile) if not isinstance(profile, ProfileFeatures) else profile
    t = target_features(founder, startup)
    comps: dict[str, dict] = {}

    # ---- skills
    t_sk = t.skills()
    hit = set(p.skills) & t_sk
    comps["skills"] = {
        "score": _ratio(len(hit), SKILL_CAP, len(t_sk)),
        "matched": sorted(hit),
        "detail": (f"Your skills overlap with {len(hit)} of the startup's key skill areas"
                   if hit else "No overlap between your listed skills and this startup's skill areas"),
    }

    # ---- domain
    t_dom = t.domains()
    dhit = set(p.interests) & t_dom
    sector_hit = t.sector in p.interest_sectors
    dscore = _ratio(len(dhit), DOMAIN_CAP, len(t_dom))
    if sector_hit:
        dscore = max(dscore, 0.75)
    comps["domain"] = {
        "score": dscore,
        "matched": sorted(dhit | ({t.sector} if sector_hit else set())),
        "detail": (f"{t.sector} is one of your stated interests" if sector_hit else
                   ("Related industry themes: " + ", ".join(sorted(dhit)) if dhit else
                    f"{t.sector or 'This sector'} is not among your stated interests")),
    }

    # ---- product / interest relevance (only literal description concepts, not sector-implied ones)
    lit = set(t.text_concepts)
    phit = set(p.product) & lit
    comps["product"] = {
        "score": _ratio(len(phit), PRODUCT_CAP, len(lit)),
        "matched": sorted(phit),
        "detail": ("Your projects/achievements mention " + ", ".join(sorted(phit)) + ", which appear in the startup's description"
                   if phit else "None of your project themes appear in the startup's description"),
    }

    # ---- experience
    ehit = set(p.experience) & t.all_concepts
    comps["experience"] = {
        "score": _ratio(len(ehit), EXPERIENCE_CAP, len(t.all_concepts)),
        "matched": sorted(ehit),
        "detail": ("Your work experience covers " + ", ".join(sorted(ehit))
                   if ehit else "Your listed work experience does not overlap with this startup's focus"),
    }

    # ---- location (50%) + stage (30%) + role (20%)
    if p.any_location:
        loc, loc_note = 1.0, "no location constraint"
    elif t.city and t.city in p.locations:
        loc, loc_note = 1.0, f"based in {t.city}, a preferred location"
    else:
        loc, loc_note = 0.0, f"based in {t.city or 'an unknown location'}, outside your preferred locations"
    if not p.stages:
        stg, stg_note = 1.0, "no stage preference"
    elif t.stage == "Unknown":
        stg, stg_note = 0.5, "stage not publicly sourced (neutral)"
    elif t.stage in p.stages:
        stg, stg_note = 1.0, f"{t.stage} matches your preferred stage"
    else:
        stg, stg_note = 0.0, f"{t.stage} is not a preferred stage"
    d = t.designation.lower()
    is_tech_founder = any(x in d for x in ("cto", "technology", "engineering", "chief architect"))
    if p.technical and is_tech_founder:
        role, role_note = 1.0, "technical founder and you have a technical profile"
    elif "ceo" in d or "founder" in d:
        role, role_note = 0.75, "founder/CEO — the usual decision maker for early hires and partnerships"
    else:
        role, role_note = 0.5, "role relevance unclear"
    comps["location_role"] = {
        "score": 0.5 * loc + 0.3 * stg + 0.2 * role,
        "matched": [x for x in [t.city if loc == 1.0 and not p.any_location else None,
                                t.stage if stg == 1.0 and p.stages else None] if x],
        "detail": f"{loc_note.capitalize()}; {stg_note}; {role_note}",
    }

    total = 0.0
    breakdown = []
    for key, c in comps.items():
        weighted = w.get(key, 0) * c["score"]
        total += weighted
        breakdown.append({
            "key": key,
            "label": COMPONENT_LABELS[key],
            "weight": round(w.get(key, 0), 4),
            "score": round(c["score"] * 100),
            "points": round(weighted * 100, 1),
            "matched": c["matched"],
            "detail": c["detail"],
        })

    keywords = sorted(set().union(*(set(c["matched"]) for k, c in comps.items() if k != "location_role")))
    implied_used = sorted((hit | ehit) & t.implied)
    return {
        "score": round(total * 100),
        "components": breakdown,
        "matched_keywords": keywords,
        "implied_by_sector": implied_used,
        "explanation": _explain(comps, t, startup),
    }


def _explain(comps: dict, t: TargetFeatures, startup: Any) -> str:
    name = _get(startup, "name") or "This startup"
    bits = []
    if comps["skills"]["matched"]:
        bits.append("your skills in " + ", ".join(comps["skills"]["matched"][:3]))
    if comps["domain"]["matched"]:
        bits.append("your interest in " + ", ".join(comps["domain"]["matched"][:2]))
    if comps["product"]["matched"]:
        bits.append("project work on " + ", ".join(comps["product"]["matched"][:2]))
    if not bits:
        return f"{name} has limited overlap with your current profile; it is shown for completeness."
    sector = f" ({t.sector})" if t.sector else ""
    return f"{name}{sector} lines up with " + "; ".join(bits) + "."


def rank(profile: Any, founders: list, weights: dict[str, float] | None = None) -> list[tuple[Any, dict]]:
    pf = profile_features(profile)
    scored = [(f, score_match(pf, f, f.startup, weights)) for f in founders]
    scored.sort(key=lambda x: (-x[1]["score"], _get(x[0], "name") or ""))
    return scored
