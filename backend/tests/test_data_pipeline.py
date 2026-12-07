import json

from app.config import DATASET_PATH
from app.contact_validation import same_org, validate_contact
from app.importer import import_records, load_records, normalize_key
from app.models import Founder, FounderContact, Source, Startup

from .conftest import FIXTURE


def test_import_counts_and_provenance(db_session):
    with db_session() as db:
        rep = import_records(db, FIXTURE)
        assert (rep.startups_added, rep.founders_added, rep.contacts_added) == (2, 3, 2)
        assert not rep.rejected
        assert all(f.source_url for f in db.query(Founder))
        # every founder has its own source row
        assert db.query(Source).filter(Source.founder_id.isnot(None)).count() == 3


def test_duplicate_detection(db_session):
    with db_session() as db:
        import_records(db, FIXTURE)
        dup = dict(FIXTURE[0], name="Alpha AI Infra Pvt Ltd")          # same domain + same normalised name
        rep = import_records(db, [dup, FIXTURE[1]])
        assert rep.startups_added == 0
        assert len(rep.duplicates) == 2
        assert db.query(Startup).count() == 2


def test_duplicate_founder_within_record(db_session):
    rec = json.loads(json.dumps(FIXTURE[1]))
    rec["founders"].append(dict(rec["founders"][0], name="test founder three"))
    with db_session() as db:
        rep = import_records(db, [rec])
        assert rep.founders_added == 1 and any("founder" in d for d in rep.duplicates)


def test_rejects_missing_source_and_bad_sector(db_session):
    bad1 = {k: v for k, v in FIXTURE[1].items() if k != "source_url"}
    bad2 = dict(FIXTURE[1], name="Other", website="https://other.example.org", sector="Crypto Moonshots")
    with db_session() as db:
        rep = import_records(db, [bad1, bad2])
        assert rep.startups_added == 0 and len(rep.rejected) == 2


def test_rejects_unsourced_founder_and_fake_linkedin(db_session):
    rec = json.loads(json.dumps(FIXTURE[1]))
    rec["founders"][0].pop("source_url")
    rec2 = json.loads(json.dumps(FIXTURE[0]))
    rec2["founders"][0]["linkedin_url"] = "https://example.com/in/someone"
    with db_session() as db:
        rep = import_records(db, [rec, rec2])
        assert len(rep.rejected) == 2


def test_founder_public_email_requires_known_founder(db_session):
    rec = json.loads(json.dumps(FIXTURE[0]))
    rec["contacts"][0]["founder_name"] = "Nobody"
    with db_session() as db:
        rep = import_records(db, [rec])
        assert rep.contacts_added == 1 and any("not in record" in r for r in rep.rejected)


def test_contact_status_rules():
    ok = validate_contact("one@alpha.example.com", "founder_public", "https://alpha.example.com/about",
                          "https://alpha.example.com")
    assert ok["status"] == "verified_public_source" and ok["confidence"] == "high"
    off = validate_contact("one@gmail.com", "founder_public", "https://news.site/x", "https://alpha.example.com")
    assert off["status"] == "sourced_unconfirmed" and off["confidence"] == "low"
    bad = validate_contact("not-an-email", "company_general", "https://a.com", "https://a.com")
    assert bad["status"] == "invalid"
    assert not same_org("a.co.in", "b.co.in") and same_org("in.razorpay.com", "razorpay.com")


def test_contact_statuses_persisted(db_session):
    with db_session() as db:
        import_records(db, FIXTURE)
        statuses = {c.email: c.verification_status for c in db.query(FounderContact)}
        assert statuses["one@alpha.example.com"] == "verified_public_source"


def test_normalize_key():
    assert normalize_key("Mad Street Den (Vue.ai)") == normalize_key("mad street den")
    assert normalize_key("Cashfree Payments") == "cashfree"


def test_real_dataset_is_valid(db_session):
    """The shipped dataset must import with zero rejections and full provenance."""
    if not DATASET_PATH.exists():
        return
    with db_session() as db:
        rep = import_records(db, load_records(DATASET_PATH))
        assert not rep.rejected, rep.rejected
        assert rep.startups_added >= 30
        assert rep.founders_added >= 25
        for s in db.query(Startup):
            assert s.source_url.startswith("http")
            assert s.founders, f"{s.name} has no founders"


def test_background_citations_become_founder_sources(db_session):
    rec = json.loads(json.dumps(FIXTURE[1]))
    rec["founders"][0]["background"] = "Previously worked at Example Bank."
    rec["founders"][0]["background_sources"] = [{
        "url": "https://news.example.net/profile", "source_name": "Example News - profile",
        "evidence": "He previously worked at Example Bank", "date_checked": "2026-12-07"}]
    with db_session() as db:
        rep = import_records(db, [rec])
        assert not rep.rejected
        f = db.query(Founder).one()
        cites = db.query(Source).filter(Source.founder_id == f.id).all()
        bg = [s for s in cites if s.url == "https://news.example.net/profile"]
        assert len(cites) == 2 and len(bg) == 1          # founder citation + background citation
        assert bg[0].supports == "Test Founder Three — background"
        assert bg[0].evidence == "He previously worked at Example Bank"


def test_real_dataset_backgrounds_are_cited(db_session):
    """Every background added by a research pass carries a founder-linked citation with a quote."""
    if not DATASET_PATH.exists():
        return
    records = load_records(DATASET_PATH)
    for r in records:
        for f in r["founders"]:
            for s in f.get("background_sources", []):
                assert f.get("background"), f["name"]
                assert s["evidence"] and s["url"].startswith("https://"), f["name"]
