import os
import sys
from pathlib import Path

import pytest

os.environ["AUTO_SEED"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402

from app.db import Base, get_db  # noqa: E402
from app import models  # noqa: E402,F401
from app.importer import import_records  # noqa: E402
from app.main import app  # noqa: E402

# Synthetic fixtures for tests ONLY (example.com domains). The real dataset lives in data/.
FIXTURE = [
    {
        "name": "Alpha AI Infra", "website": "https://alpha.example.com",
        "description": "GPU cloud for LLM inference and model serving for Indian enterprises, built on Kubernetes.",
        "sector": "AI Infrastructure", "stage": "Series A", "headquarters": "Bengaluru",
        "source_url": "https://alpha.example.com/about",
        "founders": [
            {"name": "Test Founder One", "designation": "Co-founder & CTO", "background": "Previously built ML platforms.",
             "source_url": "https://alpha.example.com/about", "evidence": "Test Founder One, Co-founder & CTO"},
            {"name": "Test Founder Two", "designation": "Co-founder & CEO", "source_url": "https://alpha.example.com/about"},
        ],
        "contacts": [
            {"founder_name": "Test Founder One", "email": "one@alpha.example.com", "contact_type": "founder_public",
             "source_url": "https://alpha.example.com/about", "evidence": "one at alpha dot example dot com"},
            {"founder_name": None, "email": "hello@alpha.example.com", "contact_type": "company_general",
             "source_url": "https://alpha.example.com/contact"},
        ],
        "sources": [{"url": "https://alpha.example.com/about", "source_name": "Official site", "supports": "all"}],
    },
    {
        "name": "Beta Payments", "website": "https://beta.example.org",
        "description": "Payments APIs and UPI infrastructure for banks.",
        "sector": "Fintech Infrastructure", "stage": "Unknown", "headquarters": "Mumbai",
        "source_url": "https://news.example.net/beta",
        "founders": [{"name": "Test Founder Three", "designation": "Founder & CEO", "source_url": "https://news.example.net/beta"}],
        "contacts": [], "sources": [],
    },
]

PROFILE = {
    "full_name": "Test User", "headline": "ML engineer", "test_email": "me@personal.example.net",
    "skills": ["Python", "Kubernetes", "LLMs", "PyTorch"],
    "experience": [{"title": "ML Intern", "company": "Some Co", "period": "2026", "description": "Built LLM inference services with Docker."}],
    "projects": [{"name": "ServeBench", "description": "Benchmarks GPU model serving latency."}],
    "interests": ["AI Infrastructure"], "preferred_stages": ["Series A"], "preferred_locations": ["Bangalore"],
    "outreach_purpose": "internship",
}


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield Session
    engine.dispose()


@pytest.fixture()
def client(db_session):
    with db_session() as db:
        import_records(db, FIXTURE)

    def _get_db():
        db = db_session()
        try:
            yield db
        finally:
            db.close()

    from app.auth import create_limiter, parse_limiter
    create_limiter.hits.clear()
    parse_limiter.hits.clear()
    app.dependency_overrides[get_db] = _get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def profile_id(client):
    r = client.post("/api/profiles", json=PROFILE)
    assert r.status_code == 201, r.text
    client.headers["X-Workspace-Token"] = r.json()["workspace_token"]   # act as this workspace's owner
    return r.json()["id"]
