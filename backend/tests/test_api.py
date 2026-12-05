from app.email_gen import generate_email

from .conftest import PROFILE


def _founder_id(client, name="Test Founder One"):
    items = client.get("/api/founders").json()["items"]
    return next(f["id"] for f in items if f["name"] == name)


def test_health_and_meta(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    meta = client.get("/api/meta").json()
    assert "AI Infrastructure" in meta["sectors"] and set(meta["locations"]) == {"Bengaluru", "Mumbai"}


def test_profile_crud_and_validation(client, profile_id):
    p = client.get(f"/api/profiles/{profile_id}").json()
    assert p["skills"][0] == "Python"
    upd = dict(PROFILE, headline="Updated headline")
    assert client.put(f"/api/profiles/{profile_id}", json=upd).json()["headline"] == "Updated headline"
    assert client.post("/api/profiles", json={"full_name": ""}).status_code == 422
    assert client.post("/api/profiles", json=dict(PROFILE, outreach_purpose="spam")).status_code == 422
    assert client.post("/api/profiles", json=dict(PROFILE, test_email="nope")).status_code == 422
    assert client.get("/api/profiles/9999").status_code == 404


def test_founder_search_filters_and_ranking(client, profile_id):
    all_ = client.get("/api/founders").json()
    assert all_["total"] == 3
    assert client.get("/api/founders", params={"q": "beta"}).json()["total"] == 1
    assert client.get("/api/founders", params={"sector": "Fintech Infrastructure"}).json()["total"] == 1
    assert client.get("/api/founders", params={"location": "Bangalore"}).json()["total"] == 2
    assert client.get("/api/founders", params={"stage": "Series A"}).json()["total"] == 2
    ranked = client.get("/api/founders", params={"profile_id": profile_id}).json()["items"]
    scores = [f["match"]["score"] for f in ranked]
    assert scores == sorted(scores, reverse=True)
    assert ranked[0]["startup"]["name"] == "Alpha AI Infra"
    assert client.get("/api/founders", params={"limit": 0}).status_code == 422


def test_founder_detail_has_sources_and_contacts(client, profile_id):
    fid = _founder_id(client)
    d = client.get(f"/api/founders/{fid}", params={"profile_id": profile_id}).json()
    assert d["contacts"][0]["email"] == "one@alpha.example.com"
    assert d["company_contacts"][0]["contact_type"] == "company_general"
    assert any(s["founder_id"] == fid for s in d["sources"])
    assert d["match"]["components"]
    assert client.get("/api/founders/9999").status_code == 404


def test_save_and_unsave(client, profile_id):
    fid = _founder_id(client)
    assert client.post("/api/saved", json={"profile_id": profile_id, "founder_id": fid}).status_code == 201
    client.post("/api/saved", json={"profile_id": profile_id, "founder_id": fid})  # idempotent
    saved = client.get("/api/saved", params={"profile_id": profile_id}).json()
    assert len(saved) == 1 and saved[0]["saved"]
    assert client.get("/api/outreach", params={"profile_id": profile_id}).json()[0]["status"] == "saved"
    assert client.delete(f"/api/saved/{profile_id}/{fid}").status_code == 200
    assert client.get("/api/saved", params={"profile_id": profile_id}).json() == []


def test_email_generate_edit_regenerate(client, profile_id):
    fid = _founder_id(client)
    d = client.post("/api/drafts/generate", json={"profile_id": profile_id, "founder_id": fid}).json()
    assert d["subject"] and "Hi Test," in d["body"]
    assert any(f["source"] == "founder" and f["url"] for f in d["facts_used"])
    # editing persists
    e = client.put(f"/api/drafts/{d['id']}", json={"subject": "New subject", "body": "Edited body"}).json()
    assert e["edited"] and client.get(f"/api/drafts/{d['id']}").json()["body"] == "Edited body"
    # generate again without regenerate returns the saved (edited) draft
    again = client.post("/api/drafts/generate", json={"profile_id": profile_id, "founder_id": fid}).json()
    assert again["body"] == "Edited body"
    regen = client.post("/api/drafts/generate", json={"profile_id": profile_id, "founder_id": fid,
                                                      "regenerate": True}).json()
    assert regen["variant"] == 1 and not regen["edited"]
    assert len(client.get("/api/drafts", params={"profile_id": profile_id}).json()) == 1
    o = client.get("/api/outreach", params={"profile_id": profile_id}).json()[0]
    assert o["status"] == "draft" and o["draft_id"] == d["id"]


def test_test_send_policy(client, profile_id):
    fid = _founder_id(client)
    d = client.post("/api/drafts/generate", json={"profile_id": profile_id, "founder_id": fid}).json()
    # founder address -> refused
    r = client.post(f"/api/drafts/{d['id']}/test-send", json={"to_address": "one@alpha.example.com"})
    assert r.status_code == 403
    # any address other than the profile's own test address -> refused
    assert client.post(f"/api/drafts/{d['id']}/test-send", json={"to_address": "x@y.com"}).status_code == 403
    ok = client.post(f"/api/drafts/{d['id']}/test-send", json={"to_address": PROFILE["test_email"]}).json()
    assert ok["mode"] == "test-only" and "Subject: [TEST]" in ok["eml"] and ok["mailto"].startswith("mailto:me@")
    # direct send to a founder is always blocked
    blocked = client.post(f"/api/drafts/{d['id']}/send")
    assert blocked.status_code == 403 and "does not send" in blocked.json()["detail"]
    o = client.get("/api/outreach", params={"profile_id": profile_id}).json()[0]
    assert o["status"] == "test_prepared"


def test_test_send_rejects_startup_domain_even_if_profile_uses_it(client):
    created = client.post("/api/profiles", json=dict(PROFILE, test_email="me@alpha.example.com")).json()
    pid = created["id"]
    client.headers["X-Workspace-Token"] = created["workspace_token"]
    fid = _founder_id(client)
    d = client.post("/api/drafts/generate", json={"profile_id": pid, "founder_id": fid}).json()
    assert client.post(f"/api/drafts/{d['id']}/test-send", json={"to_address": "me@alpha.example.com"}).status_code == 403


def test_outreach_crud_and_dashboard(client, profile_id):
    fid = _founder_id(client, "Test Founder Three")
    o = client.post("/api/outreach", json={"profile_id": profile_id, "founder_id": fid, "status": "contacted"}).json()
    assert o["status"] == "contacted"
    u = client.patch(f"/api/outreach/{o['id']}", json={"status": "replied", "notes": "Replied, call Friday",
                                                       "next_follow_up": "2026-01-01"}).json()
    assert u["status"] == "replied" and u["notes"].startswith("Replied")
    assert client.patch(f"/api/outreach/{o['id']}", json={"status": "bogus"}).status_code == 422
    assert len(client.get("/api/outreach", params={"profile_id": profile_id, "status": "replied"}).json()) == 1
    assert len(client.get("/api/outreach", params={"profile_id": profile_id, "q": "Friday"}).json()) == 1
    dash = client.get("/api/dashboard", params={"profile_id": profile_id}).json()
    assert dash["startups"] == 2 and dash["founders"] == 3 and dash["outreach"] == 1
    assert dash["by_status"] == {"replied": 1} and dash["follow_ups_due"] == 1
    assert dash["recent_activity"] and dash["top_matches"]
    assert client.delete(f"/api/outreach/{o['id']}").status_code == 204


def test_demo_mode_creates_isolated_workspace(client):
    a = client.post("/api/demo").json()
    b = client.post("/api/demo").json()
    assert a["id"] != b["id"] and a["is_demo"]
    assert len(client.get("/api/saved", params={"profile_id": a["id"]},
                          headers={"X-Workspace-Token": a["workspace_token"]}).json()) == 3


def test_database_stats_and_export(client):
    s = client.get("/api/database/stats").json()
    assert s["startups"] == 2 and s["founders"] == 3 and s["founders_with_public_email"] == 1
    exp = client.get("/api/database/export").json()
    assert {e["name"] for e in exp} == {"Alpha AI Infra", "Beta Payments"}


def test_empty_database_is_graceful(db_session):
    from fastapi.testclient import TestClient
    from app.db import get_db
    from app.main import app

    def _get_db():
        db = db_session()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = _get_db
    c = TestClient(app)
    assert c.get("/api/founders").json() == {"total": 0, "items": []}
    assert c.get("/api/dashboard").json()["startups"] == 0
    assert c.get("/api/database/stats").json()["startups"] == 0
    assert c.post("/api/demo").status_code == 201
    app.dependency_overrides.clear()


def test_cv_upload(client):
    import fitz
    doc = fitz.open()
    page = doc.new_page()
    text = ("Priya Sharma (Test)\nBackend Engineer\npriya.test@example.net\n\nSKILLS\nPython, FastAPI, Kubernetes, PostgreSQL\n\n"
            "EXPERIENCE\nSoftware Engineer at Example Corp  Jan 2024 - Present\nBuilt payment APIs in Python.\n\n"
            "EDUCATION\nB.Tech Computer Science, Example Institute of Technology 2019 - 2023\n\n"
            "PROJECTS\nLedgerLite: A double-entry ledger service for UPI payments.\n")
    page.insert_text((50, 60), text, fontsize=10)
    pdf = doc.tobytes()
    r = client.post("/api/profiles/parse-cv", files={"file": ("cv.pdf", pdf, "application/pdf")})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["full_name"] == "Priya Sharma (Test)" or d["full_name"].startswith("Priya")
    assert "Python" in d["skills"] and d["test_email"] == "priya.test@example.net"
    assert d["experience"] and "Software Engineer" in d["experience"][0]["title"]
    assert d["education"] and d["projects"][0]["name"] == "LedgerLite"


def test_cv_upload_errors(client):
    assert client.post("/api/profiles/parse-cv", files={"file": ("cv.txt", b"hello", "text/plain")}).status_code == 415
    assert client.post("/api/profiles/parse-cv", files={"file": ("cv.pdf", b"not a pdf", "application/pdf")}).status_code == 422
    assert client.post("/api/profiles/parse-cv", files={"file": ("cv.pdf", b"", "application/pdf")}).status_code == 422
    big = b"%PDF" + b"0" * (5 * 1024 * 1024 + 10)
    assert client.post("/api/profiles/parse-cv", files={"file": ("cv.pdf", big, "application/pdf")}).status_code == 413


def test_email_is_conservative_without_profile_data():
    g = generate_email({"full_name": "X"}, {"name": "A B", "designation": None, "source_url": "u"},
                       {"name": "S", "sector": "", "description": None, "source_url": "u"})
    assert "[Add one or two sentences" in g["body"]
    assert g["facts_used"][0]["source"] == "founder"


def test_email_never_claims_unsourced_facts():
    founder = {"name": "Asha K", "designation": "Co-founder & CEO", "background": None, "source_url": "https://s"}
    startup = {"name": "Acme", "sector": "Fintech Infrastructure", "description": "Payments APIs for banks.",
               "source_url": "https://s"}
    g = generate_email(PROFILE, founder, startup, {"matched_keywords": ["APIs"]})
    body = g["body"].lower()
    for invented in ("congratulations", "funding", "raised", "your journey", "loved your talk", "met you"):
        assert invented not in body
    assert "payments" in body or "apis" in body
