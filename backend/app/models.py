"""Relational data model.

Data tables (sourced research):  startups, founders, founder_contacts, sources
Product tables (user workspace): profiles, saved_founders, email_drafts, outreach, activities
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------- research data
class Startup(Base):
    __tablename__ = "startups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    website: Mapped[str | None] = mapped_column(String(500))
    domain: Mapped[str | None] = mapped_column(String(255), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    sector: Mapped[str] = mapped_column(String(100), index=True)
    stage: Mapped[str] = mapped_column(String(50), default="Unknown", index=True)
    headquarters: Mapped[str | None] = mapped_column(String(100), index=True)
    profile_url: Mapped[str | None] = mapped_column(String(500))
    source_url: Mapped[str] = mapped_column(String(500))
    last_verified: Mapped[date | None] = mapped_column(Date)

    founders: Mapped[list[Founder]] = relationship(back_populates="startup", cascade="all, delete-orphan")
    sources: Mapped[list[Source]] = relationship(back_populates="startup", cascade="all, delete-orphan")
    contacts: Mapped[list[FounderContact]] = relationship(back_populates="startup", cascade="all, delete-orphan")


class Founder(Base):
    __tablename__ = "founders"
    __table_args__ = (UniqueConstraint("startup_id", "name_key", name="uq_founder_per_startup"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    name_key: Mapped[str] = mapped_column(String(200))
    designation: Mapped[str | None] = mapped_column(String(200))
    background: Mapped[str | None] = mapped_column(Text)
    linkedin_url: Mapped[str | None] = mapped_column(String(500))
    other_links: Mapped[list] = mapped_column(JSON, default=list)
    source_url: Mapped[str] = mapped_column(String(500))
    evidence: Mapped[str | None] = mapped_column(Text)
    last_verified: Mapped[date | None] = mapped_column(Date)

    startup: Mapped[Startup] = relationship(back_populates="founders")
    contacts: Mapped[list[FounderContact]] = relationship(back_populates="founder")
    sources: Mapped[list[Source]] = relationship(back_populates="founder")


class FounderContact(Base):
    """A published contact. founder_id is NULL for company-level addresses (e.g. hello@)."""
    __tablename__ = "founder_contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int | None] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"), index=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    contact_type: Mapped[str] = mapped_column(String(40))            # founder_public | company_general
    source_url: Mapped[str] = mapped_column(String(500))
    evidence: Mapped[str | None] = mapped_column(Text)
    verification_status: Mapped[str] = mapped_column(String(40))     # see contact_validation.py
    confidence: Mapped[str] = mapped_column(String(20))              # high | medium | low
    checks: Mapped[dict] = mapped_column(JSON, default=dict)
    last_verified: Mapped[date | None] = mapped_column(Date)

    startup: Mapped[Startup] = relationship(back_populates="contacts")
    founder: Mapped[Founder | None] = relationship(back_populates="contacts")


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    startup_id: Mapped[int] = mapped_column(ForeignKey("startups.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int | None] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"), index=True)
    source_name: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(String(500))
    supports: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[str | None] = mapped_column(Text)
    date_checked: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)

    startup: Mapped[Startup] = relationship(back_populates="sources")
    founder: Mapped[Founder | None] = relationship(back_populates="sources")


# --------------------------------------------------------------------------- user workspace
class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    headline: Mapped[str | None] = mapped_column(String(300))
    test_email: Mapped[str | None] = mapped_column(String(320))
    summary: Mapped[str | None] = mapped_column(Text)
    skills: Mapped[list] = mapped_column(JSON, default=list)
    experience: Mapped[list] = mapped_column(JSON, default=list)      # [{title, company, period, description}]
    education: Mapped[list] = mapped_column(JSON, default=list)       # [{degree, institution, period}]
    projects: Mapped[list] = mapped_column(JSON, default=list)        # [{name, description}]
    achievements: Mapped[list] = mapped_column(JSON, default=list)    # [str]
    links: Mapped[list] = mapped_column(JSON, default=list)           # [str]
    interests: Mapped[list] = mapped_column(JSON, default=list)       # industries / sectors
    preferred_stages: Mapped[list] = mapped_column(JSON, default=list)
    preferred_locations: Mapped[list] = mapped_column(JSON, default=list)
    outreach_purpose: Mapped[str] = mapped_column(String(40), default="job")
    outreach_note: Mapped[str | None] = mapped_column(Text)
    is_demo: Mapped[bool] = mapped_column(default=False)
    token_hash: Mapped[str | None] = mapped_column(String(64))   # sha256 of the workspace token; never the token itself
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SavedFounder(Base):
    __tablename__ = "saved_founders"
    __table_args__ = (UniqueConstraint("profile_id", "founder_id", name="uq_saved"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    founder: Mapped[Founder] = relationship()


class EmailDraft(Base):
    __tablename__ = "email_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"), index=True)
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text)
    facts_used: Mapped[list] = mapped_column(JSON, default=list)
    variant: Mapped[int] = mapped_column(Integer, default=0)
    edited: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    founder: Mapped[Founder] = relationship()


class Outreach(Base):
    __tablename__ = "outreach"
    __table_args__ = (UniqueConstraint("profile_id", "founder_id", name="uq_outreach"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"), index=True)
    draft_id: Mapped[int | None] = mapped_column(ForeignKey("email_drafts.id", ondelete="SET NULL"))
    subject: Mapped[str | None] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(40), default="saved", index=True)
    next_follow_up: Mapped[date | None] = mapped_column(Date)
    notes: Mapped[str | None] = mapped_column(Text)
    last_activity: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    founder: Mapped[Founder] = relationship()
    draft: Mapped[EmailDraft | None] = relationship()


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    founder_id: Mapped[int | None] = mapped_column(ForeignKey("founders.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
