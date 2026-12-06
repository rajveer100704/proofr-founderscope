"""Email drafting + the safe, test-only sending policy."""
from __future__ import annotations

from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import WorkspaceToken
from ..contact_validation import domain_of, same_org
from ..db import get_db
from ..email_gen import build_eml, generate_email
from ..matching import score_match
from ..models import EmailDraft, FounderContact, Startup
from ..schemas import DraftGenerateIn, DraftOut, DraftUpdateIn, TestSendIn, TestSendOut
from ..services import get_founder, get_profile, log, upsert_outreach

router = APIRouter(prefix="/api/drafts", tags=["emails"])

SEND_POLICY = ("FounderScope does not send email to founders. This build is test-only: export the draft to your own "
               "address, review it, and send it yourself from your own mail client if and when you choose.")


def _out(d: EmailDraft) -> dict:
    return {**{c: getattr(d, c) for c in DraftOut.model_fields if hasattr(d, c) and c not in ("founder", "startup_name")},
            "founder": d.founder, "startup_name": d.founder.startup.name if d.founder else None}


def _get(db: Session, draft_id: int, token: str | None) -> EmailDraft:
    """Load a draft only if the caller's workspace token owns it (404 otherwise, same as a missing id)."""
    d = db.get(EmailDraft, draft_id)
    if not d:
        raise HTTPException(404, "Draft not found")
    try:
        get_profile(db, d.profile_id, token)
    except HTTPException:
        raise HTTPException(404, "Draft not found") from None
    return d


@router.post("/generate", response_model=DraftOut)
def generate(body: DraftGenerateIn, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    profile = get_profile(db, body.profile_id, token)
    founder = get_founder(db, body.founder_id)
    existing = db.scalar(select(EmailDraft).where(EmailDraft.profile_id == profile.id,
                                                  EmailDraft.founder_id == founder.id))
    if existing and not body.regenerate:
        db.commit()   # persist the workspace's last-used time (see auth.authorize)
        return _out(existing)
    variant = (existing.variant + 1) if existing else 0
    match = score_match(profile, founder, founder.startup)
    g = generate_email(profile, founder, founder.startup, match, variant)
    if existing:
        existing.subject, existing.body, existing.facts_used = g["subject"], g["body"], g["facts_used"]
        existing.variant, existing.edited = variant, False
        draft = existing
        log(db, profile.id, "draft", f"Regenerated draft for {founder.name} (variant {variant + 1})", founder.id)
    else:
        draft = EmailDraft(profile_id=profile.id, founder_id=founder.id, subject=g["subject"], body=g["body"],
                           facts_used=g["facts_used"], variant=variant)
        db.add(draft)
        db.flush()
        log(db, profile.id, "draft", f"Generated draft for {founder.name} ({founder.startup.name})", founder.id)
    upsert_outreach(db, profile.id, founder, "draft", draft_id=draft.id, subject=draft.subject)
    db.commit()
    db.refresh(draft)
    return _out(draft)


@router.get("", response_model=list[DraftOut])
def list_drafts(profile_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    get_profile(db, profile_id, token)
    rows = db.scalars(select(EmailDraft).where(EmailDraft.profile_id == profile_id)
                      .order_by(EmailDraft.updated_at.desc())).all()
    return [_out(d) for d in rows]


@router.get("/{draft_id}", response_model=DraftOut)
def read_draft(draft_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    return _out(_get(db, draft_id, token))


@router.put("/{draft_id}", response_model=DraftOut)
def update_draft(draft_id: int, body: DraftUpdateIn, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    d = _get(db, draft_id, token)
    d.subject, d.body, d.edited = body.subject.strip(), body.body, True
    upsert_outreach(db, d.profile_id, d.founder, None, subject=d.subject)
    log(db, d.profile_id, "draft", f"Edited draft for {d.founder.name}", d.founder_id)
    db.commit()
    db.refresh(d)
    return _out(d)


@router.delete("/{draft_id}", status_code=204)
def delete_draft(draft_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    d = _get(db, draft_id, token)
    db.delete(d)
    db.commit()


def _assert_safe_recipient(db: Session, profile_test_email: str | None, to_addr: str) -> None:
    to_addr = to_addr.strip().lower()
    if not profile_test_email:
        raise HTTPException(400, "Add your own test email address to your profile before exporting a test message.")
    if to_addr != profile_test_email.strip().lower():
        raise HTTPException(403, "Test messages can only be addressed to the test email saved in your profile.")
    if db.scalar(select(FounderContact.id).where(FounderContact.email == to_addr)):
        raise HTTPException(403, "That address belongs to a startup or founder in the database. Real outreach is disabled.")
    to_dom = domain_of(to_addr)
    for (site,) in db.execute(select(Startup.website)):
        if site and same_org(to_dom, domain_of(site)):
            raise HTTPException(403, "That address is on a startup's domain. Real outreach is disabled in this build.")


@router.post("/{draft_id}/test-send", response_model=TestSendOut)
def test_send(draft_id: int, body: TestSendIn, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    """Prepare a TEST message to the user's own address: returns an .eml file and a mailto: link. Nothing is sent."""
    d = _get(db, draft_id, token)
    profile = get_profile(db, d.profile_id, token)
    _assert_safe_recipient(db, profile.test_email, str(body.to_address))
    to = str(body.to_address).lower()
    eml = build_eml(to, to, d.subject, d.body)
    upsert_outreach(db, profile.id, d.founder, "test_prepared", draft_id=d.id, subject=d.subject)
    log(db, profile.id, "test", f"Prepared test message for {d.founder.name} → {to} (not sent to founder)", d.founder_id)
    db.commit()
    mailto = f"mailto:{to}?subject={quote('[TEST] ' + d.subject)}&body={quote(d.body)}"
    return {"ok": True, "mode": "test-only", "to_address": to, "mailto": mailto,
            "eml_filename": f"founderscope-test-{d.id}.eml", "eml": eml,
            "notice": "Nothing was sent. Open the .eml or mailto link to send the test to yourself."}


@router.post("/{draft_id}/send", status_code=403)
def send_to_founder(draft_id: int, token: WorkspaceToken = None, db: Session = Depends(get_db)):
    """Always refused: real founder outreach is disabled by policy."""
    d = _get(db, draft_id, token)
    log(db, d.profile_id, "blocked", f"Blocked attempt to send to {d.founder.name} (test-only policy)", d.founder_id)
    db.commit()
    raise HTTPException(403, SEND_POLICY)
