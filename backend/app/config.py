"""Central configuration. Everything is overridable through environment variables."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # backend/
REPO_DIR = BASE_DIR.parent                                 # repository root
DATA_DIR = REPO_DIR / "data"

DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(BASE_DIR / 'founderscope.db').as_posix()}"
# Render/Heroku style URLs use the legacy "postgres://" scheme.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

DATASET_PATH = Path(os.getenv("DATASET_PATH", str(DATA_DIR / "startups_india.json")))

CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()]

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))

# Seed the founder database automatically on startup when the startups table is empty.
AUTO_SEED = os.getenv("AUTO_SEED", "true").lower() in {"1", "true", "yes"}

# ---------------------------------------------------------------------------
# Matching weights. They must sum to 1.0; the engine normalises defensively.
# ---------------------------------------------------------------------------
MATCH_WEIGHTS: dict[str, float] = {
    "skills": 0.30,
    "domain": 0.25,
    "product": 0.20,
    "experience": 0.15,
    "location_role": 0.10,
}
