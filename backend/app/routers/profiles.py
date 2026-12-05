from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .. import config
from ..auth import WorkspaceToken, create_limiter, delete_workspace, new_token, parse_limiter, purge_expired
from ..config import MAX_UPLOAD_BYTES
from ..cv_parser import CVParseError, parse_cv
from ..db import get_db
from ..matching import rank
from ..models import Founder, Profile, SavedFounder, Startup
from ..schemas import ProfileCreatedOut, ProfileIn, ProfileOut
from ..services import get_profile, load_demo_profile, log, upsert_outreach

router = APIRouter(prefix="/api", tags=["profile"])


DEMO_ONLY_MSG = ("This deployment runs in demo-only mode: custom profiles and CV upload are disabled. "
                 "Use 'Explore in demo mode', or run FounderScope locally to use your own CV.")


def _created(p: Profile, token: str) -> dict:
    return {**ProfileOut.model_validate(p).model_dump(mode="json"), "workspace_token": token}


@router.post("/profiles", response_model=ProfileCreatedOut, status_code=201,
             dependencies=[Depends(create_limiter)])
def create_profile(body: ProfileIn, db: Session = Depends(get_db)):
    """Create a workspace. The response carries its token exactly once; send it as X-Workspace-Token afterwards."""
    if config.DEMO_ONLY:
        raise HTTPException(403, DEMO_ONLY_MSG)
    purge_expired(db)
    token, digest = new_token()
    p = Profile(**body.model_dump(mode="json"), token_hash=digest)
    db.add(p)
    db.flush()
    log(db, p.id, "profile", "Profile created")
    db.commit()
    return _created(p, token)


@router.get("/profiles/{profile_id}", response_model=ProfileOut)
def read_profile(profile_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    return get_profile(db, profile_id, token)


@router.delete("/profiles/{profile_id}", status_code=204)
def delete_profile(profile_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    """Delete the workspace and everything in it (profile, saved founders, drafts, tracker, activity)."""
    get_profile(db, profile_id, token)
    delete_workspace(db, profile_id)
    db.commit()
    return Response(status_code=204)


@router.put("/profiles/{profile_id}", response_model=ProfileOut)
def update_profile(profile_id: int, body: ProfileIn, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    p = get_profile(db, profile_id, token)
    if config.DEMO_ONLY and not p.is_demo:
        raise HTTPException(403, DEMO_ONLY_MSG)
    for k, v in body.model_dump(mode="json").items():
        setattr(p, k, v)
    log(db, p.id, "profile", "Profile updated")
    db.commit()
    db.refresh(p)
    return p


@router.post("/profiles/parse-cv", dependencies=[Depends(parse_limiter)])
async def parse_cv_upload(file: UploadFile = File(...)):
    """Parse a PDF/DOCX resume into a draft profile. The file is processed in memory and never stored."""
    if config.DEMO_ONLY:
        raise HTTPException(403, DEMO_ONLY_MSG)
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


@router.post("/demo", response_model=ProfileCreatedOut, status_code=201, dependencies=[Depends(create_limiter)])
def start_demo(db: Session = Depends(get_db)):
    """Create an isolated demo workspace from the fictional sample profile and pre-save its top 3 matches."""
    purge_expired(db)
    token, digest = new_token()
    p = Profile(**load_demo_profile(), is_demo=True, token_hash=digest)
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
    return _created(p, token)
