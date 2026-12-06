"""Workspace isolation: one workspace's token must never read or change another workspace's data."""
from __future__ import annotations

import pytest

from app import config
from app.auth import hash_token
from app.models import Profile
from tests.conftest import PROFILE

H = "X-Workspace-Token"


def _workspace(client, **overrides):
    r = client.post("/api/profiles", json=dict(PROFILE, **overrides))
    assert r.status_code == 201, r.text
    body = r.json()
    return body["id"], {H: body["workspace_token"]}


@pytest.fixture()
def two(client):
    """Workspace A with a saved founder, a draft and an outreach record; workspace B empty."""
    a, ha = _workspace(client)
    b, hb = _workspace(client, full_name="Other Person", test_email="other@example.org")
    fid = client.get("/api/founders").json()["items"][0]["id"]
    assert client.post("/api/saved", json={"profile_id": a, "founder_id": fid}, headers=ha).status_code == 201
    draft = client.post("/api/drafts/generate", json={"profile_id": a, "founder_id": fid}, headers=ha).json()
    outreach = client.get("/api/outreach", params={"profile_id": a}, headers=ha).json()[0]
    return {"a": a, "ha": ha, "b": b, "hb": hb, "fid": fid, "draft": draft["id"], "outreach": outreach["id"]}


def test_token_returned_once_and_only_hash_stored(client, db_session):
    pid, h = _workspace(client)
    token = h[H]
    assert len(token) >= 40
    assert "workspace_token" not in client.get(f"/api/profiles/{pid}", headers=h).json()
    with db_session() as db:
        p = db.get(Profile, pid)
        assert p.token_hash == hash_token(token) and token not in (p.token_hash or "")


def test_profile_requires_matching_token(client, two):
    a, ha, hb = two["a"], two["ha"], two["hb"]
    assert client.get(f"/api/profiles/{a}", headers=ha).status_code == 200
    for headers in ({}, hb, {H: "guess"}, {H: ""}):
        assert client.get(f"/api/profiles/{a}", headers=headers).status_code == 404
        assert client.put(f"/api/profiles/{a}", json=PROFILE, headers=headers).status_code == 404
        assert client.delete(f"/api/profiles/{a}", headers=headers).status_code == 404
    # B's token cannot read A's data, and the error is identical to a non-existent id (no enumeration signal).
    missing = client.get("/api/profiles/99999", headers=hb)
    other = client.get(f"/api/profiles/{a}", headers=hb)
    assert missing.status_code == other.status_code == 404 and missing.json() == other.json()


@pytest.mark.parametrize("method,path,payload", [
    ("get", "/api/saved?profile_id={a}", None),
    ("post", "/api/saved", {"profile_id": "{a}", "founder_id": "{fid}"}),
    ("delete", "/api/saved/{a}/{fid}", None),
    ("get", "/api/drafts?profile_id={a}", None),
    ("post", "/api/drafts/generate", {"profile_id": "{a}", "founder_id": "{fid}"}),
    ("get", "/api/drafts/{draft}", None),
    ("put", "/api/drafts/{draft}", {"subject": "x", "body": "y"}),
    ("delete", "/api/drafts/{draft}", None),
    ("post", "/api/drafts/{draft}/test-send", {"to_address": "other@example.org"}),
    ("post", "/api/drafts/{draft}/send", None),
    ("get", "/api/outreach?profile_id={a}", None),
    ("post", "/api/outreach", {"profile_id": "{a}", "founder_id": "{fid}", "status": "contacted"}),
    ("patch", "/api/outreach/{outreach}", {"notes": "hijacked"}),
    ("delete", "/api/outreach/{outreach}", None),
    ("get", "/api/activity?profile_id={a}", None),
    ("get", "/api/dashboard?profile_id={a}", None),
    ("get", "/api/founders?profile_id={a}", None),
    ("get", "/api/founders/{fid}?profile_id={a}", None),
])
def test_cross_workspace_access_is_denied(client, two, method, path, payload):
    fill = {k: two[k] for k in ("a", "fid", "draft", "outreach")}
    url = path.format(**fill)
    body = None
    if payload:
        body = {k: (int(v.format(**fill)) if isinstance(v, str) and v.startswith("{") else v) for k, v in payload.items()}
    for headers in (two["hb"], {}):
        r = client.request(method.upper(), url, json=body, headers=headers)
        assert r.status_code == 404, (method, url, headers, r.status_code, r.text)
    # A's data is untouched by the refused attempts.
    ha = two["ha"]
    assert len(client.get("/api/saved", params={"profile_id": two["a"]}, headers=ha).json()) == 1
    assert client.get(f"/api/drafts/{two['draft']}", headers=ha).status_code == 200
    o = client.get("/api/outreach", params={"profile_id": two["a"]}, headers=ha).json()
    assert len(o) == 1 and o[0]["notes"] != "hijacked"


def test_public_data_needs_no_token(client):
    assert client.get("/api/founders").status_code == 200
    assert client.get("/api/database/stats").status_code == 200
    assert client.get("/api/dashboard").json()["saved"] == 0


def test_delete_workspace_removes_everything(client, two):
    a, ha = two["a"], two["ha"]
    assert client.delete(f"/api/profiles/{a}", headers=ha).status_code == 204
    assert client.get(f"/api/profiles/{a}", headers=ha).status_code == 404
    assert client.get(f"/api/drafts/{two['draft']}", headers=ha).status_code == 404
    # workspace B is unaffected
    assert client.get(f"/api/profiles/{two['b']}", headers=two["hb"]).status_code == 200


def test_expired_workspaces_are_purged(client, db_session, monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app.auth import purge_expired

    pid, h = _workspace(client)
    with db_session() as db:
        db.get(Profile, pid).updated_at = datetime.now(timezone.utc) - timedelta(days=40)
        db.commit()
        monkeypatch.setattr(config, "WORKSPACE_TTL_DAYS", 0)
        assert purge_expired(db) == 0
        monkeypatch.setattr(config, "WORKSPACE_TTL_DAYS", 30)
        assert purge_expired(db) == 1
    assert client.get(f"/api/profiles/{pid}", headers=h).status_code == 404


def test_demo_only_mode_blocks_private_profiles_and_cv(client, monkeypatch):
    monkeypatch.setattr(config, "DEMO_ONLY", True)
    assert client.post("/api/profiles", json=PROFILE).status_code == 403
    pdf = b"%PDF-1.4 fake"
    assert client.post("/api/profiles/parse-cv", files={"file": ("cv.pdf", pdf, "application/pdf")}).status_code == 403
    demo = client.post("/api/demo")
    assert demo.status_code == 201
    assert client.get("/api/meta").json()["demo_only"] is True


def test_rate_limit_on_workspace_creation(client, monkeypatch):
    from app.auth import create_limiter

    monkeypatch.setattr(create_limiter, "limit", 2)
    assert client.post("/api/demo").status_code == 201
    assert client.post("/api/demo").status_code == 201
    assert client.post("/api/demo").status_code == 429


def test_cors_and_security_headers(client):
    r = client.options("/api/founders", headers={"Origin": "https://evil.vercel.app",
                                                 "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers      # no wildcard *.vercel.app by default
    ok = client.options("/api/founders", headers={"Origin": "http://localhost:3000",
                                                  "Access-Control-Request-Method": "GET",
                                                  "Access-Control-Request-Headers": "x-workspace-token"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    h = client.get("/api/health").headers
    assert h["x-content-type-options"] == "nosniff" and h["cache-control"] == "no-store"


def test_pdf_page_limit(client, monkeypatch):
    import fitz

    from app import cv_parser

    monkeypatch.setattr(cv_parser, "MAX_PDF_PAGES", 2)
    doc = fitz.open()
    for _ in range(3):
        doc.new_page().insert_text((72, 72), "Jane Doe\nSoftware engineer with Python and React experience")
    r = client.post("/api/profiles/parse-cv", files={"file": ("cv.pdf", doc.tobytes(), "application/pdf")})
    assert r.status_code == 422 and "pages" in r.json()["detail"]


def test_contact_with_recorded_conflict_is_not_marked_confirmed(db_session):
    import copy

    from app.importer import import_records
    from app.models import FounderContact
    from tests.conftest import FIXTURE

    data = copy.deepcopy(FIXTURE)
    data[0]["contacts"][0].update(confidence_override="medium", review_note="mailto points elsewhere")
    with db_session() as db:
        import_records(db, data)
        flagged = db.query(FounderContact).filter_by(email="one@alpha.example.com").one()
        clean = db.query(FounderContact).filter_by(email="hello@alpha.example.com").one()
        assert flagged.verification_status == "sourced_unconfirmed" and flagged.confidence == "medium"
        assert flagged.checks["review_note"] == "mailto points elsewhere"
        assert clean.verification_status == "verified_public_source"


# --------------------------------------------------------------- TTL measures inactivity, not age
def _age(db_session, pid, days):
    from datetime import datetime, timedelta, timezone
    with db_session() as db:
        db.get(Profile, pid).updated_at = datetime.now(timezone.utc) - timedelta(days=days)
        db.commit()


def _purge(db_session, monkeypatch, days=7):
    from app.auth import purge_expired
    monkeypatch.setattr(config, "WORKSPACE_TTL_DAYS", days)
    with db_session() as db:
        return purge_expired(db)


MUTATIONS = {
    "save": lambda c, t: c.post("/api/saved", json={"profile_id": t["a"], "founder_id": t["fid"]}, headers=t["ha"]),
    "unsave": lambda c, t: c.delete(f"/api/saved/{t['a']}/{t['fid']}", headers=t["ha"]),
    "generate_draft": lambda c, t: c.post("/api/drafts/generate", json={"profile_id": t["a"], "founder_id": t["fid"]},
                                          headers=t["ha"]),
    "edit_draft": lambda c, t: c.put(f"/api/drafts/{t['draft']}", json={"subject": "Edited", "body": "Edited body"},
                                     headers=t["ha"]),
    "delete_draft": lambda c, t: c.delete(f"/api/drafts/{t['draft']}", headers=t["ha"]),
    "test_export": lambda c, t: c.post(f"/api/drafts/{t['draft']}/test-send", json={"to_address": PROFILE["test_email"]}, headers=t["ha"]),
    "update_outreach": lambda c, t: c.patch(f"/api/outreach/{t['outreach']}", json={"status": "follow_up"},
                                            headers=t["ha"]),
    "delete_outreach": lambda c, t: c.delete(f"/api/outreach/{t['outreach']}", headers=t["ha"]),
    "edit_profile": lambda c, t: c.put(f"/api/profiles/{t['a']}", json=dict(PROFILE, headline="Updated headline"),
                                       headers=t["ha"]),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_workspace_activity_resets_expiry(client, db_session, monkeypatch, two, name):
    _age(db_session, two["a"], 8)
    _age(db_session, two["b"], 8)
    r = MUTATIONS[name](client, two)
    assert r.status_code < 400, (name, r.status_code, r.text)
    assert _purge(db_session, monkeypatch) == 1                    # only the idle workspace B goes
    assert client.get(f"/api/profiles/{two['a']}", headers=two["ha"]).status_code == 200
    assert client.get(f"/api/profiles/{two['b']}", headers=two["hb"]).status_code == 404


def test_create_outreach_resets_expiry(client, db_session, monkeypatch):
    pid, h = _workspace(client)
    fid = client.get("/api/founders").json()["items"][0]["id"]
    _age(db_session, pid, 8)
    assert client.post("/api/outreach", json={"profile_id": pid, "founder_id": fid}, headers=h).status_code == 201
    assert _purge(db_session, monkeypatch) == 0


def test_idle_workspace_expires_after_ttl_but_not_before(client, db_session, monkeypatch):
    pid, _ = _workspace(client)
    _age(db_session, pid, 6)
    assert _purge(db_session, monkeypatch) == 0
    _age(db_session, pid, 8)
    assert _purge(db_session, monkeypatch) == 1


def test_wrong_token_does_not_refresh_expiry(client, db_session, monkeypatch):
    pid, _ = _workspace(client)
    _age(db_session, pid, 8)
    bad = {H: "not-the-token"}
    assert client.put(f"/api/profiles/{pid}", json=PROFILE, headers=bad).status_code == 404
    assert _purge(db_session, monkeypatch) == 1
