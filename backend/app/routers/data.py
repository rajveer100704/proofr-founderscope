"""Read-only endpoints over the sourced startup/founder database."""
from __future__ import annotations

from collections import Counter
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..config import MATCH_WEIGHTS
from ..contact_validation import STATUS_LABELS
from .. import config
from ..auth import WorkspaceToken
from ..db import get_db
from ..email_gen import PURPOSES
from ..matching import profile_features, score_match
from ..models import Founder, FounderContact, Outreach, Source, Startup
from ..schemas import OUTREACH_STATUSES, FounderDetail, FounderList, StartupBrief, StartupOut
from ..services import founder_card, get_founder, get_profile, saved_ids_for
from ..vocabulary import SECTORS, STAGES, normalize_city

router = APIRouter(prefix="/api", tags=["database"])


@router.get("/meta")
def meta(db: Session = Depends(get_db)):
    cities = sorted({normalize_city(h) for (h,) in db.execute(select(Startup.headquarters)) if h})
    return {
        "sectors": SECTORS, "stages": STAGES, "locations": cities,
        "outreach_statuses": OUTREACH_STATUSES, "purposes": {k: v[0] for k, v in PURPOSES.items()},
        "match_weights": MATCH_WEIGHTS, "contact_status_labels": STATUS_LABELS,
        "demo_only": config.DEMO_ONLY, "workspace_ttl_days": config.WORKSPACE_TTL_DAYS,
    }


@router.get("/startups", response_model=list[StartupBrief])
def list_startups(q: str | None = None, sector: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Startup).order_by(Startup.name)
    if q:
        stmt = stmt.where(Startup.name.ilike(f"%{q}%"))
    if sector:
        stmt = stmt.where(Startup.sector == sector)
    return db.scalars(stmt).all()


@router.get("/startups/{startup_id}", response_model=StartupOut)
def get_startup(startup_id: int, db: Session = Depends(get_db)):
    s = db.scalar(select(Startup).where(Startup.id == startup_id)
                  .options(selectinload(Startup.founders), selectinload(Startup.contacts), selectinload(Startup.sources)))
    if not s:
        raise HTTPException(404, "Startup not found")
    return s


@router.get("/founders", response_model=FounderList)
def list_founders(
    q: str | None = Query(None, max_length=100, description="Search founder name, startup name or description"),
    sector: str | None = None,
    location: str | None = None,
    stage: str | None = None,
    profile_id: int | None = None,
    token: WorkspaceToken = None,
    saved_only: bool = False,
    email: Literal["any", "founder", "company", "none"] | None = Query(
        None, description="founder = founder-published address; company = company inbox only; any = either"),
    has_email: bool = False,
    sort: Literal["match", "name", "startup"] = "match",
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Founder).join(Founder.startup).options(
        selectinload(Founder.startup).selectinload(Startup.contacts))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Founder.name.ilike(like), Startup.name.ilike(like), Startup.description.ilike(like),
                              Founder.background.ilike(like)))
    if sector:
        stmt = stmt.where(Startup.sector == sector)
    if stage:
        stmt = stmt.where(Startup.stage == stage)
    founders = db.scalars(stmt).all()
    if location:
        loc = normalize_city(location)
        founders = [f for f in founders if normalize_city(f.startup.headquarters) == loc]
    profile = get_profile(db, profile_id, token) if profile_id else None
    saved = saved_ids_for(db, profile_id)
    if saved_only:
        founders = [f for f in founders if f.id in saved]
    if has_email and not email:
        email = "any"
    if email:
        def kind(f):
            if any(c.founder_id == f.id for c in f.startup.contacts):
                return "founder"
            return "company" if any(c.founder_id is None for c in f.startup.contacts) else "none"
        want = {"any": {"founder", "company"}, "founder": {"founder"}, "company": {"company"}, "none": {"none"}}[email]
        founders = [f for f in founders if kind(f) in want]

    pf = profile_features(profile) if profile else None
    rows = [(f, score_match(pf, f, f.startup) if pf else None) for f in founders]
    if sort == "match" and pf:
        rows.sort(key=lambda r: (-r[1]["score"], r[0].name))
    elif sort == "startup":
        rows.sort(key=lambda r: (r[0].startup.name, r[0].name))
    else:
        rows.sort(key=lambda r: r[0].name)
    page = rows[offset: offset + limit]
    return {"total": len(rows), "items": [founder_card(f, profile, saved, m) for f, m in page]}


@router.get("/founders/{founder_id}", response_model=FounderDetail)
def founder_detail(founder_id: int, profile_id: int | None = None, token: WorkspaceToken = None,
                   db: Session = Depends(get_db)):
    f = get_founder(db, founder_id)
    profile = get_profile(db, profile_id, token) if profile_id else None
    card = founder_card(f, profile, saved_ids_for(db, profile_id))
    sources = db.scalars(select(Source).where(Source.startup_id == f.startup_id)
                         .where(or_(Source.founder_id == f.id, Source.founder_id.is_(None)))).all()
    status = None
    if profile_id:
        status = db.scalar(select(Outreach.status).where(Outreach.profile_id == profile_id, Outreach.founder_id == f.id))
    return {
        **card,
        "contacts": [c for c in f.startup.contacts if c.founder_id == f.id],
        "company_contacts": [c for c in f.startup.contacts if c.founder_id is None],
        "sources": sources,
        "outreach_status": status,
    }


@router.get("/database/stats")
def database_stats(db: Session = Depends(get_db)):
    startups = db.scalars(select(Startup).options(selectinload(Startup.founders), selectinload(Startup.contacts))).all()
    founders = [f for s in startups for f in s.founders]
    contacts = [c for s in startups for c in s.contacts]
    return {
        "startups": len(startups),
        "founders": len(founders),
        "sources": db.scalar(select(func.count(Source.id))) or 0,
        "distinct_source_domains": len({(u or "").split("/")[2] for (u,) in db.execute(select(Source.url)) if u and "//" in u}),
        "founders_with_public_email": len({c.founder_id for c in contacts if c.founder_id}),
        "startups_with_company_email": len({c.startup_id for c in contacts if c.founder_id is None}),
        "founders_with_linkedin": sum(1 for f in founders if f.linkedin_url),
        "founders_with_background": sum(1 for f in founders if f.background),
        "contacts": len(contacts),
        "contacts_by_status": dict(Counter(c.verification_status for c in contacts)),
        "by_sector": dict(Counter(s.sector for s in startups).most_common()),
        "by_city": dict(Counter(normalize_city(s.headquarters) or "Unknown" for s in startups).most_common()),
        "by_stage": dict(Counter(s.stage for s in startups).most_common()),
        "last_verified": max((s.last_verified for s in startups if s.last_verified), default=None),
    }


@router.get("/database/export")
def export_dataset(db: Session = Depends(get_db)):
    """Full dataset with provenance, in the same shape the importer accepts."""
    out = []
    for s in db.scalars(select(Startup).order_by(Startup.name).options(
            selectinload(Startup.founders), selectinload(Startup.contacts).selectinload(FounderContact.founder),
            selectinload(Startup.sources))):
        out.append({
            "name": s.name, "website": s.website, "description": s.description, "sector": s.sector, "stage": s.stage,
            "headquarters": s.headquarters, "profile_url": s.profile_url, "source_url": s.source_url,
            "founders": [{"name": f.name, "designation": f.designation, "background": f.background,
                          "linkedin_url": f.linkedin_url, "other_links": f.other_links, "source_url": f.source_url,
                          "evidence": f.evidence} for f in s.founders],
            "contacts": [{"founder_name": c.founder.name if c.founder else None, "email": c.email,
                          "contact_type": c.contact_type, "source_url": c.source_url, "evidence": c.evidence,
                          "verification_status": c.verification_status} for c in s.contacts],
            "sources": [{"url": x.url, "source_name": x.source_name, "supports": x.supports, "evidence": x.evidence,
                         "date_checked": x.date_checked.isoformat() if x.date_checked else None, "notes": x.notes}
                        for x in s.sources if x.founder_id is None],
        })
    return out
