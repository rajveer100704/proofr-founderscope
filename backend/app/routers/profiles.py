from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config import MAX_UPLOAD_BYTES
from ..cv_parser import CVParseError, parse_cv
from ..db import get_db
from ..matching import rank
from ..models import Founder, Profile, SavedFounder, Startup
from ..schemas import ProfileIn, ProfileOut
from ..services import get_profile, load_demo_profile, log, upsert_outreach

router = APIRouter(prefix="/api", tags=["profile"])


@router.post("/profiles", response_model=ProfileOut, status_code=201)
def create_profile(body: ProfileIn, db: Session = Depends(get_db)):
    p = Profile(**body.model_dump(mode="json"))
    db.add(p)
    db.flush()
    log(db, p.id, "profile", "Profile created")
    db.commit()
    return p


@router.get("/profiles/{profile_id}", response_model=ProfileOut)
def read_profile(profile_id: int, db: Session = Depends(get_db)):
    return get_profile(db, profile_id)


@router.put("/profiles/{profile_id}", response_model=ProfileOut)
def update_profile(profile_id: int, body: ProfileIn, db: Session = Depends(get_db)):
    p = get_profile(db, profile_id)
    for k, v in body.model_dump(mode="json").items():
        setattr(p, k, v)
    log(db, p.id, "profile", "Profile updated")
    db.commit()
    db.refresh(p)
    return p


@router.post("/profiles/parse-cv")
async def parse_cv_upload(file: UploadFile = File(...)):
    """Parse a PDF/DOCX resume into a draft profile. The file is processed in memory and never stored."""
    name = (file.filename or "").lower()
    if not name.endswith((".pdf", ".docx")):
        raise HTTPException(415, "Unsupported file type. Upload a PDF or DOCX resume.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"File too large. Maximum size is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    try:
        return parse_cv(name, content)
    except CVParseError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/demo", response_model=ProfileOut, status_code=201)
def start_demo(db: Session = Depends(get_db)):
    """Create an isolated demo workspace from the fictional sample profile and pre-save its top 3 matches."""
    p = Profile(**load_demo_profile(), is_demo=True)
    db.add(p)
    db.flush()
    log(db, p.id, "profile", "Demo workspace created from the fictional sample profile")
    founders = db.scalars(select(Founder).options(selectinload(Founder.startup).selectinload(Startup.contacts))).all()
    for f, m in rank(p, founders)[:3]:
        db.add(SavedFounder(profile_id=p.id, founder_id=f.id))
        upsert_outreach(db, p.id, f, "saved")
        log(db, p.id, "saved", f"Saved {f.name} ({f.startup.name}) — match {m['score']}", f.id)
    db.commit()
    db.refresh(p)
    return p
