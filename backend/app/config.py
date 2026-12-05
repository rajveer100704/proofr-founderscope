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
# Optional regex for extra allowed origins (e.g. Vercel preview URLs). Unset = exact origins only.
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX") or None

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))

MAX_PDF_PAGES = int(os.getenv("MAX_PDF_PAGES", "15"))

# Workspaces untouched for this many days are deleted (0 = keep forever). Recommended for public deployments.
WORKSPACE_TTL_DAYS = int(os.getenv("WORKSPACE_TTL_DAYS", "0"))
# Per-IP hourly limits for creating workspaces and parsing CVs (0 = unlimited).
RATE_LIMIT_CREATES_PER_HOUR = int(os.getenv("RATE_LIMIT_CREATES_PER_HOUR", "30"))
RATE_LIMIT_PARSES_PER_HOUR = int(os.getenv("RATE_LIMIT_PARSES_PER_HOUR", "30"))
# Demo-only mode: disable custom profiles and CV upload entirely; only the fictional demo workspace can be created.
DEMO_ONLY = os.getenv("DEMO_ONLY", "false").lower() in {"1", "true", "yes"}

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
