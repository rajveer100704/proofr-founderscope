"""Workspace isolation without accounts.

Every workspace (profile) gets a random 256-bit capability token when it is created. The API returns the token once;
only its SHA-256 digest is stored. Every request that reads or changes workspace data must present the token in the
``X-Workspace-Token`` header, and the server checks that the referenced profile (or the profile that owns the referenced
draft / outreach record) matches it. A missing or wrong token gets the same 404 as a non-existent id, so ids cannot be
probed. This isolates anonymous workspaces from each other; it is not a user-account system (no login, no recovery:
whoever holds the token controls the workspace).
"""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import logging
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Header, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import config
from .models import Activity, EmailDraft, Outreach, Profile, SavedFounder

log = logging.getLogger("founderscope")

TOKEN_HEADER = "X-Workspace-Token"
WorkspaceToken = Annotated[str | None, Header(alias=TOKEN_HEADER, max_length=200)]


def new_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def authorize(db: Session, profile_id: int | None, token: str | None) -> Profile:
    """Return the profile if ``token`` owns it; otherwise 404 (indistinguishable from a missing id)."""
    p = db.get(Profile, profile_id) if profile_id else None
    if (p is None or not token or not p.token_hash
            or not hmac.compare_digest(p.token_hash, hash_token(token))):
        raise HTTPException(404, "Workspace not found. It may have expired, or this browser does not hold its key.")
    # Mark the workspace as used. Persisted by every route that commits (all mutations: saves, drafts, outreach,
    # test exports, profile edits), so WORKSPACE_TTL_DAYS measures inactivity rather than age since the last
    # profile edit. Read-only routes never commit, so reads stay write-free.
    p.updated_at = datetime.now(timezone.utc)
    return p


def delete_workspace(db: Session, profile_id: int) -> None:
    for model in (Outreach, Activity, SavedFounder, EmailDraft):
        db.execute(delete(model).where(model.profile_id == profile_id))
    db.execute(delete(Profile).where(Profile.id == profile_id))


def purge_expired(db: Session) -> int:
    """Delete workspaces untouched for WORKSPACE_TTL_DAYS (0 disables). Returns the number removed."""
    if config.WORKSPACE_TTL_DAYS <= 0:
        return 0
    cutoff = datetime.now(timezone.utc) - timedelta(days=config.WORKSPACE_TTL_DAYS)
    ids = list(db.scalars(select(Profile.id).where(Profile.updated_at < cutoff)))
    for pid in ids:
        delete_workspace(db, pid)
    db.commit()
    return len(ids)


_TRUSTED_NETS = [ipaddress.ip_network(c, strict=False) for c in config.TRUSTED_PROXY_CIDRS]
_shape_logged = False


def _is_trusted_hop(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return not ip.is_global or any(ip in net for net in _TRUSTED_NETS)


def client_ip(request: Request) -> str:
    """The rate-limit key: the right-most X-Forwarded-For entry that our infrastructure did not add.

    Callers can put anything in X-Forwarded-For, but every proxy (Cloudflare, the platform's load balancer) only
    appends. Walking from the right and skipping trusted hops therefore lands on the address that connected to our
    first proxy; values a caller invents sit further left and are never reached. Without the header, or when every
    entry is a trusted hop, the TCP peer is used.
    """
    global _shape_logged
    entries = [e.strip() for e in request.headers.get("x-forwarded-for", "").split(",") if e.strip()]
    chosen, shape = None, []
    for raw in reversed(entries):
        try:
            ip = ipaddress.ip_address(raw.split("%")[0])
        except ValueError:
            shape.append("invalid")
            continue
        if _is_trusted_hop(ip):
            shape.append("proxy" if ip.is_global else "internal")
            continue
        shape.append("client")
        chosen = str(ip)
        break
    if entries and not _shape_logged:
        # One line per process, no addresses: lets an operator confirm the proxy chain after a deploy. WARNING level
        # because no logging is configured, so INFO from this logger would not reach the platform log.
        log.warning("X-Forwarded-For chain (right to left, %d entries): %s", len(entries), " < ".join(shape) or "-")
        _shape_logged = True
    if chosen:
        return chosen
    return request.client.host if request.client else "unknown"


class RateLimiter:
    """Small in-memory sliding-window limiter (per client IP). Enough for a single free-tier instance."""

    def __init__(self, limit: int, window_s: int = 3600):
        self.limit, self.window = limit, window_s
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        if self.limit <= 0:
            return
        ip = client_ip(request)
        now = time.monotonic()
        q = self.hits[ip]
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise HTTPException(429, "Too many requests from this address. Please try again later.")
        q.append(now)


create_limiter = RateLimiter(config.RATE_LIMIT_CREATES_PER_HOUR)
parse_limiter = RateLimiter(config.RATE_LIMIT_PARSES_PER_HOUR)
