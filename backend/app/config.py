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
# Client IP for rate limiting. Proxies append to X-Forwarded-For, so only entries added by our own infrastructure can be
# trusted: we walk the header from the right and skip non-public addresses (the platform's internal hops) and these
# proxy networks. Default: Cloudflare's published ranges (https://www.cloudflare.com/ips/, retrieved 6 Dec 2026), because
# Render serves web services through Cloudflare. Override with a comma-separated CIDR list; set to "none" to trust only
# non-public hops.
CLOUDFLARE_CIDRS = (
    "173.245.48.0/20,103.21.244.0/22,103.22.200.0/22,103.31.4.0/22,141.101.64.0/18,108.162.192.0/18,190.93.240.0/20,"
    "188.114.96.0/20,197.234.240.0/22,198.41.128.0/17,162.158.0.0/15,104.16.0.0/13,104.24.0.0/14,172.64.0.0/13,"
    "131.0.72.0/22,2400:cb00::/32,2606:4700::/32,2803:f800::/32,2405:b500::/32,2405:8100::/32,2a06:98c0::/29,"
    "2c0f:f248::/32"
)
_proxy_env = os.getenv("TRUSTED_PROXY_CIDRS", CLOUDFLARE_CIDRS).strip()
TRUSTED_PROXY_CIDRS = [] if _proxy_env.lower() in {"", "none"} else [c.strip() for c in _proxy_env.split(",") if c.strip()]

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
