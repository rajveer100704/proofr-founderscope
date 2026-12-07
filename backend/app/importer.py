"""Validated JSON/CSV import of the startup + founder dataset.

    python -m app.importer ../data/startups_india.json            # import, skip duplicates
    python -m app.importer ../data/startups_india.json --dry-run  # validate only

Every startup and founder must carry a source URL. Records failing validation are rejected
with a reason; duplicates (same website domain or same normalised name, same founder within a
startup, same email) are skipped and reported.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .contact_validation import CONTACT_TYPES, domain_of, validate_contact
from .models import Founder, FounderContact, Source, Startup
from .vocabulary import SECTORS, STAGES

TODAY = date(2026, 12, 5)
RANK = {"low": 0, "medium": 1, "high": 2}


def normalize_key(value: str) -> str:
    v = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    v = re.sub(r"\((.*?)\)", " ", v)                      # "Mad Street Den (Vue.ai)" -> "mad street den"
    v = re.sub(r"\b(pvt|private|ltd|limited|inc|technologies|technology|labs|payments)\b", " ", v)
    v = re.sub(r"\.(ai|io|com|so|in)\b", " ", v)
    return re.sub(r"[^a-z0-9]+", "", v)


def slugify(value: str) -> str:
    v = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", v).strip("-")


class SourceIn(BaseModel):
    url: HttpUrl
    source_name: str = Field(min_length=1)
    supports: str | None = None
    evidence: str | None = None
    date_checked: date | None = None
    notes: str | None = None


class FounderIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    designation: str | None = None
    background: str | None = None
    linkedin_url: HttpUrl | None = None
    other_links: list[str] = []
    source_url: HttpUrl
    evidence: str | None = None
    # Citations for `background`, recorded as source rows linked to this founder.
    background_sources: list[SourceIn] = []

    @field_validator("linkedin_url")
    @classmethod
    def linkedin_host(cls, v):
        if v is not None and "linkedin.com" not in (v.host or ""):
            raise ValueError("linkedin_url must point to linkedin.com")
        return v


class ContactIn(BaseModel):
    founder_name: str | None = None
    email: str
    contact_type: str
    source_url: HttpUrl
    evidence: str | None = None
    confidence_override: str | None = None   # curation may only LOWER confidence
    review_note: str | None = None

    @field_validator("contact_type")
    @classmethod
    def ctype(cls, v):
        if v not in CONTACT_TYPES:
            raise ValueError(f"contact_type must be one of {sorted(CONTACT_TYPES)}")
        return v


class StartupIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    website: HttpUrl | None = None
    description: str | None = None
    sector: str
    stage: str = "Unknown"
    headquarters: str | None = None
    profile_url: HttpUrl | None = None
    source_url: HttpUrl
    founders: list[FounderIn] = []
    contacts: list[ContactIn] = []
    sources: list[SourceIn] = []

    @field_validator("sector")
    @classmethod
    def sector_known(cls, v):
        if v not in SECTORS:
            raise ValueError(f"unknown sector '{v}'; expected one of {SECTORS}")
        return v

    @field_validator("stage", mode="before")
    @classmethod
    def stage_known(cls, v):
        v = (v or "Unknown").strip()
        if v not in STAGES:
            raise ValueError(f"unknown stage '{v}'; expected one of {STAGES}")
        return v


class ImportReport(BaseModel):
    startups_added: int = 0
    founders_added: int = 0
    contacts_added: int = 0
    sources_added: int = 0
    duplicates: list[str] = []
    rejected: list[str] = []
    warnings: list[str] = []


def load_records(path: Path) -> list[dict]:
    if path.suffix.lower() == ".csv":
        return _load_csv(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "startups" in data:
        data = data["startups"]
    if not isinstance(data, list):
        raise ValueError("dataset must be a JSON array of startups (or {\"startups\": [...]})")
    return data


def _load_csv(path: Path) -> list[dict]:
    """Flat CSV: one row per founder. Startup columns repeat; rows are grouped by startup name."""
    grouped: dict[str, dict] = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            name = (row.get("startup_name") or "").strip()
            if not name:
                continue
            rec = grouped.setdefault(name, {
                "name": name, "website": row.get("website") or None, "description": row.get("description") or None,
                "sector": row.get("sector", ""), "stage": row.get("stage") or "Unknown",
                "headquarters": row.get("headquarters") or None, "profile_url": row.get("profile_url") or None,
                "source_url": row.get("startup_source_url", ""), "founders": [], "contacts": [], "sources": [],
            })
            if row.get("founder_name"):
                rec["founders"].append({
                    "name": row["founder_name"], "designation": row.get("designation") or None,
                    "background": row.get("background") or None, "linkedin_url": row.get("linkedin_url") or None,
                    "source_url": row.get("founder_source_url") or rec["source_url"], "evidence": row.get("evidence") or None,
                })
            if row.get("email"):
                rec["contacts"].append({
                    "founder_name": row.get("founder_name") or None, "email": row["email"],
                    "contact_type": row.get("contact_type") or "founder_public",
                    "source_url": row.get("email_source_url") or "", "evidence": row.get("email_evidence") or None,
                })
    return list(grouped.values())


def import_records(db: Session, records: list[dict], dry_run: bool = False) -> ImportReport:
    rep = ImportReport()
    existing_domains = {d for (d,) in db.execute(select(Startup.domain)) if d}
    existing_keys = {normalize_key(n) for (n,) in db.execute(select(Startup.name))}
    existing_emails = {e for (e,) in db.execute(select(FounderContact.email))}

    for idx, raw in enumerate(records):
        label = raw.get("name") if isinstance(raw, dict) else f"record #{idx}"
        try:
            rec = StartupIn.model_validate(raw)
        except ValidationError as exc:
            errs = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:4])
            rep.rejected.append(f"{label}: {errs}")
            continue

        domain = domain_of(str(rec.website)) if rec.website else None
        key = normalize_key(rec.name)
        if (domain and domain in existing_domains) or key in existing_keys:
            rep.duplicates.append(f"startup '{rec.name}' (domain={domain})")
            continue
        existing_keys.add(key)
        if domain:
            existing_domains.add(domain)

        startup = Startup(
            name=rec.name.strip(), slug=slugify(rec.name), website=str(rec.website) if rec.website else None,
            domain=domain, description=rec.description, sector=rec.sector, stage=rec.stage,
            headquarters=rec.headquarters, profile_url=str(rec.profile_url) if rec.profile_url else None,
            source_url=str(rec.source_url), last_verified=TODAY,
        )
        if not rec.founders:
            rep.warnings.append(f"{rec.name}: no sourced founders")
        seen_founders: dict[str, Founder] = {}
        background_citations: list[tuple[Founder, list[SourceIn]]] = []
        for f in rec.founders:
            fk = normalize_key(f.name)
            if fk in seen_founders:
                rep.duplicates.append(f"founder '{f.name}' at {rec.name}")
                continue
            founder = Founder(
                name=f.name.strip(), name_key=fk, designation=f.designation, background=f.background,
                linkedin_url=str(f.linkedin_url) if f.linkedin_url else None, other_links=f.other_links,
                source_url=str(f.source_url), evidence=f.evidence, last_verified=TODAY,
            )
            seen_founders[fk] = founder
            background_citations.append((founder, f.background_sources))
            startup.founders.append(founder)
            rep.founders_added += 1

        for c in rec.contacts:
            v = validate_contact(c.email, c.contact_type, str(c.source_url), str(rec.website) if rec.website else None)
            if v["status"] == "invalid":
                rep.rejected.append(f"contact {c.email} at {rec.name}: failed validation {v['checks']}")
                continue
            if v["email"] in existing_emails:
                rep.duplicates.append(f"email {v['email']}")
                continue
            founder = seen_founders.get(normalize_key(c.founder_name)) if c.founder_name else None
            if c.contact_type == "founder_public" and founder is None:
                rep.rejected.append(f"contact {c.email}: founder_public but founder '{c.founder_name}' not in record")
                continue
            existing_emails.add(v["email"])
            confidence = v["confidence"]
            if c.confidence_override and RANK.get(c.confidence_override, 9) < RANK[confidence]:
                confidence = c.confidence_override
            checks = dict(v["checks"], review_note=c.review_note) if c.review_note else v["checks"]
            status = v["status"]
            if c.review_note and status == "verified_public_source":
                status = "sourced_unconfirmed"   # a recorded conflict means the address is not cleanly confirmed
            startup.contacts.append(FounderContact(
                founder=founder, email=v["email"], contact_type=c.contact_type, source_url=str(c.source_url),
                evidence=c.evidence, verification_status=status, confidence=confidence,
                checks=checks, last_verified=TODAY,
            ))
            rep.contacts_added += 1

        for s in rec.sources:
            startup.sources.append(Source(
                source_name=s.source_name, url=str(s.url), supports=s.supports, evidence=s.evidence,
                date_checked=s.date_checked or TODAY, notes=s.notes,
            ))
            rep.sources_added += 1
        # Each founder's own citation is also recorded as a source row linked to the founder.
        for founder in seen_founders.values():
            startup.sources.append(Source(
                founder=founder, source_name="Founder citation", url=founder.source_url,
                supports=f"{founder.name} — {founder.designation or 'founder'}", evidence=founder.evidence,
                date_checked=TODAY,
            ))
            rep.sources_added += 1
        # Background citations: one source row per cited page, linked to the founder it describes.
        for founder, cites in background_citations:
            for s in cites:
                startup.sources.append(Source(
                    founder=founder, source_name=s.source_name, url=str(s.url),
                    supports=s.supports or f"{founder.name} — background", evidence=s.evidence,
                    date_checked=s.date_checked or TODAY, notes=s.notes,
                ))
                rep.sources_added += 1

        if not dry_run:
            db.add(startup)
        rep.startups_added += 1

    if dry_run:
        db.rollback()
    else:
        db.commit()
    return rep


def main(argv: list[str] | None = None) -> int:
    from .db import SessionLocal, init_db

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    init_db()
    with SessionLocal() as db:
        rep = import_records(db, load_records(args.path), dry_run=args.dry_run)
    print(rep.model_dump_json(indent=2))
    return 1 if rep.rejected else 0


if __name__ == "__main__":
    sys.exit(main())
