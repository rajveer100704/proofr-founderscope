from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from . import config
from .auth import TOKEN_HEADER, purge_expired
from .db import SessionLocal, init_db
from .importer import import_records, load_records
from .models import Startup
from .routers import data, emails, outreach, profiles

log = logging.getLogger("founderscope")


def seed_if_empty() -> dict | None:
    with SessionLocal() as db:
        if db.scalar(select(func.count(Startup.id))):
            return None
        if not config.DATASET_PATH.exists():
            log.warning("Dataset %s not found; starting with an empty database", config.DATASET_PATH)
            return None
        rep = import_records(db, load_records(config.DATASET_PATH))
        log.info("Seeded %s startups / %s founders", rep.startups_added, rep.founders_added)
        return rep.model_dump()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if config.AUTO_SEED:
        seed_if_empty()
    with SessionLocal() as db:
        if n := purge_expired(db):
            log.info("Purged %s expired workspaces", n)
    yield


app = FastAPI(
    title="FounderScope API",
    version="1.0.0",
    description="India-first founder intelligence and test-only outreach workspace. "
                "All founder data is sourced from public pages; see /api/database/stats.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_origin_regex=config.CORS_ORIGIN_REGEX,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", TOKEN_HEADER],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-Frame-Options", "DENY")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")   # workspace data must not sit in shared caches
    return response
for r in (data.router, profiles.router, emails.router, outreach.router):
    app.include_router(r)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}
