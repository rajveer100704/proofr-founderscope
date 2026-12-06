from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import DATABASE_URL


class Base(DeclarativeBase):
    pass


def make_engine(url: str = DATABASE_URL):
    kwargs = {}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        # Hosted Postgres (e.g. a Supabase session pooler): test connections before use, because the pooler and
        # free-tier spin-down drop idle ones; keep the pool small to stay well under free connection limits.
        kwargs.update(pool_pre_ping=True, pool_recycle=300, pool_size=3, max_overflow=2)
    engine = create_engine(url, future=True, **kwargs)
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _):  # enforce foreign keys in SQLite
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()
    return engine


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(bind=None) -> None:
    from . import models  # noqa: F401  (register tables)
    Base.metadata.create_all(bind=bind or engine)
    _migrate(bind or engine)


def _migrate(bind) -> None:
    """Additive, idempotent column migrations for databases created by earlier versions."""
    cols = {c["name"] for c in inspect(bind).get_columns("profiles")}
    if "token_hash" not in cols:
        with bind.begin() as conn:
            conn.execute(text("ALTER TABLE profiles ADD COLUMN token_hash VARCHAR(64)"))
