"""Saved founders, the outreach tracker (lightweight CRM) and dashboard statistics."""
from __future__ import annotations

from collections import Counter
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..auth import WorkspaceToken
from ..db import get_db
from ..matching import rank
from ..models import Activity, EmailDraft, Founder, Outreach, SavedFounder, Startup
from ..schemas import OUTREACH_STATUSES, ActivityOut, FounderCard, OutreachCreate, OutreachOut, OutreachUpdate
from ..services import founder_card, get_founder, get_profile, log, saved_ids_for, upsert_outreach

router = APIRouter(prefix="/api", tags=["outreach"])

STATUS_LABELS = {"saved": "Saved", "draft": "Draft", "test_prepared": "Test prepared", "test_sent": "Test sent",
                 "contacted": "Contacted (manual)", "replied": "Replied", "follow_up": "Follow-up required",
                 "closed": "Closed"}


class SaveIn(BaseModel):
    profile_id: int
    founder_id: int


# ------------------------------------------------------------------ saved founders
@router.get("/saved", response_model=list[FounderCard])
def list_saved(profile_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    profile = get_profile(db, profile_id, token)
    rows = db.scalars(select(SavedFounder).where(SavedFounder.profile_id == profile_id)
                      .order_by(SavedFounder.created_at.desc())
                      .options(selectinload(SavedFounder.founder).selectinload(Founder.startup)
                               .selectinload(Startup.contacts))).all()
    ids = {r.founder_id for r in rows}
    return [founder_card(r.founder, profile, ids) for r in rows]


@router.post("/saved", status_code=201)
def save_founder(body: SaveIn, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    get_profile(db, body.profile_id, token)
    f = get_founder(db, body.founder_id)
    exists = db.scalar(select(SavedFounder).where(SavedFounder.profile_id == body.profile_id,
                                                  SavedFounder.founder_id == f.id))
    if not exists:
        db.add(SavedFounder(profile_id=body.profile_id, founder_id=f.id))
        upsert_outreach(db, body.profile_id, f, "saved")
        log(db, body.profile_id, "saved", f"Saved {f.name} ({f.startup.name})", f.id)
    db.commit()   # also persists the workspace's last-used time when the founder was already saved
    return {"saved": True, "founder_id": f.id}


@router.delete("/saved/{profile_id}/{founder_id}")
def unsave_founder(profile_id: int, founder_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    get_profile(db, profile_id, token)
    row = db.scalar(select(SavedFounder).where(SavedFounder.profile_id == profile_id,
                                               SavedFounder.founder_id == founder_id))
    if not row:
        raise HTTPException(404, "Founder is not saved")
    db.delete(row)
    log(db, profile_id, "saved", "Removed a founder from saved list", founder_id)
    db.commit()
    return {"saved": False, "founder_id": founder_id}


# ------------------------------------------------------------------ outreach tracker
def _owned_outreach(db: Session, outreach_id: int, token: str | None) -> Outreach:
    o = db.get(Outreach, outreach_id)
    if o is not None:
        try:
            get_profile(db, o.profile_id, token)
            return o
        except HTTPException:
            pass
    raise HTTPException(404, "Outreach record not found")


def _o(o: Outreach) -> dict:
    return {**{c: getattr(o, c) for c in ("id", "profile_id", "founder_id", "draft_id", "subject", "status",
                                          "next_follow_up", "notes", "last_activity", "created_at")},
            "founder_name": o.founder.name, "founder_designation": o.founder.designation,
            "startup_name": o.founder.startup.name, "startup_id": o.founder.startup_id}


@router.get("/outreach", response_model=list[OutreachOut])
def list_outreach(profile_id: int, status: str | None = None, q: str | None = None, token: WorkspaceToken = None,
                  db: Session = Depends(get_db)):
    get_profile(db, profile_id, token)
    stmt = (select(Outreach).join(Outreach.founder).join(Founder.startup)
            .where(Outreach.profile_id == profile_id).order_by(Outreach.last_activity.desc())
            .options(selectinload(Outreach.founder).selectinload(Founder.startup)))
    if status:
        if status not in OUTREACH_STATUSES:
            raise HTTPException(422, f"status must be one of {OUTREACH_STATUSES}")
        stmt = stmt.where(Outreach.status == status)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(Founder.name.ilike(like) | Startup.name.ilike(like) | Outreach.notes.ilike(like))
    return [_o(o) for o in db.scalars(stmt).all()]


@router.post("/outreach", response_model=OutreachOut, status_code=201)
def create_outreach(body: OutreachCreate, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    get_profile(db, body.profile_id, token)
    f = get_founder(db, body.founder_id)
    o = upsert_outreach(db, body.profile_id, f, body.status, only_if_earlier=False, notes=body.notes,
                        next_follow_up=body.next_follow_up)
    log(db, body.profile_id, "status", f"{f.name}: tracking as {STATUS_LABELS[body.status]}", f.id)
    db.commit()
    db.refresh(o)
    return _o(o)


@router.patch("/outreach/{outreach_id}", response_model=OutreachOut)
def update_outreach(outreach_id: int, body: OutreachUpdate, token: WorkspaceToken = None,
                    db: Session = Depends(get_db)):
    o = _owned_outreach(db, outreach_id, token)
    if body.status and body.status != o.status:
        log(db, o.profile_id, "status",
            f"{o.founder.name}: {STATUS_LABELS.get(o.status, o.status)} → {STATUS_LABELS[body.status]}", o.founder_id)
        o.status = body.status
    if body.notes is not None and body.notes != o.notes:
        o.notes = body.notes
        log(db, o.profile_id, "note", f"Updated notes for {o.founder.name}", o.founder_id)
    if body.clear_follow_up:
        o.next_follow_up = None
    elif body.next_follow_up:
        o.next_follow_up = body.next_follow_up
    upsert_outreach(db, o.profile_id, o.founder)  # touch last_activity
    db.commit()
    db.refresh(o)
    return _o(o)


@router.delete("/outreach/{outreach_id}", status_code=204)
def delete_outreach(outreach_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    o = _owned_outreach(db, outreach_id, token)
    db.delete(o)
    db.commit()


# ------------------------------------------------------------------ dashboard
@router.get("/activity", response_model=list[ActivityOut])
def activity(profile_id: int, limit: int = 20, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    get_profile(db, profile_id, token)
    return _activity(db, profile_id, limit)


def _activity(db: Session, profile_id: int, limit: int):
    return db.scalars(select(Activity).where(Activity.profile_id == profile_id)
                      .order_by(Activity.created_at.desc(), Activity.id.desc()).limit(min(limit, 100))).all()


@router.get("/dashboard")
def dashboard(profile_id: int | None = None, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    out = {
        "startups": db.scalar(select(func.count(Startup.id))) or 0,
        "founders": db.scalar(select(func.count(Founder.id))) or 0,
        "saved": 0, "drafts": 0, "outreach": 0, "by_status": {}, "follow_ups_due": 0,
        "recent_activity": [], "top_matches": [],
    }
    if not profile_id:
        return out
    profile = get_profile(db, profile_id, token)
    out["saved"] = db.scalar(select(func.count(SavedFounder.id)).where(SavedFounder.profile_id == profile_id)) or 0
    out["drafts"] = db.scalar(select(func.count(EmailDraft.id)).where(EmailDraft.profile_id == profile_id)) or 0
    rows = db.scalars(select(Outreach).where(Outreach.profile_id == profile_id)).all()
    out["outreach"] = len(rows)
    out["by_status"] = {s: c for s, c in Counter(o.status for o in rows).items()}
    out["follow_ups_due"] = sum(1 for o in rows if o.next_follow_up and o.next_follow_up <= date.today()
                                and o.status != "closed")
    out["recent_activity"] = [ActivityOut.model_validate(a).model_dump(mode="json")
                              for a in _activity(db, profile_id, 8)]
    founders = db.scalars(select(Founder).options(selectinload(Founder.startup).selectinload(Startup.contacts))).all()
    saved = saved_ids_for(db, profile_id)
    out["top_matches"] = [FounderCard.model_validate(founder_card(f, profile, saved, m)).model_dump(mode="json")
                          for f, m in rank(profile, founders)[:5]]
    return out
