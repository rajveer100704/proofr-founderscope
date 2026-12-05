"""Shared helpers used by several routers."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .config import DATA_DIR
from .matching import score_match
from .models import Activity, Founder, Outreach, Profile, SavedFounder, Startup


def get_profile(db: Session, profile_id: int | None, token: str | None) -> Profile:
    """Load a workspace profile, enforcing that the caller holds its token (see auth.py)."""
    from .auth import authorize
    return authorize(db, profile_id, token)


def get_founder(db: Session, founder_id: int) -> Founder:
    f = db.scalar(select(Founder).where(Founder.id == founder_id)
                  .options(selectinload(Founder.startup).selectinload(Startup.contacts)))
    if not f:
        raise HTTPException(404, f"Founder {founder_id} not found")
    return f


def log(db: Session, profile_id: int, kind: str, message: str, founder_id: int | None = None) -> None:
    db.add(Activity(profile_id=profile_id, founder_id=founder_id, kind=kind, message=message))


def upsert_outreach(db: Session, profile_id: int, founder: Founder, status: str | None = None,
                    only_if_earlier: bool = True, **fields) -> Outreach:
    """Create or advance the outreach record for (profile, founder)."""
    from .schemas import OUTREACH_STATUSES

    o = db.scalar(select(Outreach).where(Outreach.profile_id == profile_id, Outreach.founder_id == founder.id))
    if o is None:
        o = Outreach(profile_id=profile_id, founder_id=founder.id, status=status or "saved")
        db.add(o)
    elif status:
        cur = OUTREACH_STATUSES.index(o.status) if o.status in OUTREACH_STATUSES else 0
        new = OUTREACH_STATUSES.index(status)
        if not only_if_earlier or new > cur:
            o.status = status
    for k, v in fields.items():
        setattr(o, k, v)
    o.last_activity = datetime.now(timezone.utc)
    return o


def founder_card(f: Founder, profile: Profile | None, saved_ids: set[int], match: dict | None = None) -> dict:
    contacts = f.startup.contacts
    return {
        **{k: getattr(f, k) for k in ("id", "name", "designation", "background", "linkedin_url", "other_links",
                                      "source_url", "evidence", "last_verified")},
        "startup": f.startup,
        "has_public_email": any(c.founder_id == f.id for c in contacts),
        "has_company_email": any(c.founder_id is None for c in contacts),
        "saved": f.id in saved_ids,
        "match": match if match is not None else (score_match(profile, f, f.startup) if profile else None),
    }


def saved_ids_for(db: Session, profile_id: int | None) -> set[int]:
    if not profile_id:
        return set()
    return set(db.scalars(select(SavedFounder.founder_id).where(SavedFounder.profile_id == profile_id)))


def load_demo_profile() -> dict:
    data = json.loads((DATA_DIR / "demo_profile.json").read_text(encoding="utf-8"))
    data.pop("_note", None)
    return data
