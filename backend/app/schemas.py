"""API request/response models."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .email_gen import PURPOSES

OUTREACH_STATUSES = ["saved", "draft", "test_prepared", "test_sent", "contacted", "replied", "follow_up", "closed"]
OutreachStatus = Literal["saved", "draft", "test_prepared", "test_sent", "contacted", "replied", "follow_up", "closed"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ------------------------------------------------------------------ profile
class ExperienceItem(BaseModel):
    title: str = Field("", max_length=200)
    company: str = Field("", max_length=200)
    period: str = Field("", max_length=80)
    description: str = Field("", max_length=2000)


class EducationItem(BaseModel):
    degree: str = Field("", max_length=200)
    institution: str = Field("", max_length=200)
    period: str = Field("", max_length=80)


class ProjectItem(BaseModel):
    name: str = Field("", max_length=200)
    description: str = Field("", max_length=2000)


class ProfileIn(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    headline: str | None = Field(None, max_length=300)
    test_email: EmailStr | None = None
    summary: str | None = Field(None, max_length=3000)
    skills: list[str] = Field(default_factory=list, max_length=60)
    experience: list[ExperienceItem] = Field(default_factory=list, max_length=20)
    education: list[EducationItem] = Field(default_factory=list, max_length=10)
    projects: list[ProjectItem] = Field(default_factory=list, max_length=20)
    achievements: list[str] = Field(default_factory=list, max_length=30)
    links: list[str] = Field(default_factory=list, max_length=10)
    interests: list[str] = Field(default_factory=list, max_length=20)
    preferred_stages: list[str] = Field(default_factory=list, max_length=10)
    preferred_locations: list[str] = Field(default_factory=list, max_length=15)
    outreach_purpose: str = "job"
    outreach_note: str | None = Field(None, max_length=1000)

    @field_validator("outreach_purpose")
    @classmethod
    def purpose_ok(cls, v):
        if v not in PURPOSES:
            raise ValueError(f"outreach_purpose must be one of {list(PURPOSES)}")
        return v

    @field_validator("test_email", mode="before")
    @classmethod
    def empty_email(cls, v):
        return v or None

    @field_validator("skills", "achievements", "links", "interests", "preferred_stages", "preferred_locations")
    @classmethod
    def strip_list(cls, v):
        return [s.strip()[:300] for s in v if s and s.strip()]


class ProfileOut(ProfileIn, ORM):
    id: int
    is_demo: bool
    test_email: str | None = None
    created_at: datetime
    updated_at: datetime


class ProfileCreatedOut(ProfileOut):
    workspace_token: str   # returned once at creation; the server stores only its hash


# ------------------------------------------------------------------ data
class SourceOut(ORM):
    id: int
    founder_id: int | None
    source_name: str
    url: str
    supports: str | None
    evidence: str | None
    date_checked: date | None
    notes: str | None


class ContactOut(ORM):
    id: int
    founder_id: int | None
    email: str
    contact_type: str
    source_url: str
    evidence: str | None
    verification_status: str
    confidence: str
    checks: dict
    last_verified: date | None


class StartupBrief(ORM):
    id: int
    name: str
    slug: str
    website: str | None
    description: str | None
    sector: str
    stage: str
    headquarters: str | None
    profile_url: str | None
    source_url: str
    last_verified: date | None


class FounderBrief(ORM):
    id: int
    name: str
    designation: str | None
    background: str | None
    linkedin_url: str | None
    other_links: list
    source_url: str
    evidence: str | None
    last_verified: date | None


class StartupOut(StartupBrief):
    founders: list[FounderBrief]
    contacts: list[ContactOut]
    sources: list[SourceOut]


class MatchComponent(BaseModel):
    key: str
    label: str
    weight: float
    score: int
    points: float
    matched: list[str]
    detail: str


class MatchOut(BaseModel):
    score: int
    components: list[MatchComponent]
    matched_keywords: list[str]
    implied_by_sector: list[str]
    explanation: str


class FounderCard(FounderBrief):
    startup: StartupBrief
    has_public_email: bool = False
    has_company_email: bool = False
    saved: bool = False
    match: MatchOut | None = None


class FounderDetail(FounderCard):
    contacts: list[ContactOut] = []
    company_contacts: list[ContactOut] = []
    sources: list[SourceOut] = []
    outreach_status: str | None = None


class FounderList(BaseModel):
    total: int
    items: list[FounderCard]


# ------------------------------------------------------------------ emails
class DraftGenerateIn(BaseModel):
    profile_id: int
    founder_id: int
    regenerate: bool = False


class DraftUpdateIn(BaseModel):
    subject: str = Field(min_length=1, max_length=300)
    body: str = Field(min_length=1, max_length=20000)


class DraftOut(ORM):
    id: int
    profile_id: int
    founder_id: int
    subject: str
    body: str
    facts_used: list
    variant: int
    edited: bool
    created_at: datetime
    updated_at: datetime
    founder: FounderBrief | None = None
    startup_name: str | None = None


class TestSendIn(BaseModel):
    to_address: EmailStr


class TestSendOut(BaseModel):
    ok: bool
    mode: str
    to_address: str
    mailto: str
    eml_filename: str
    eml: str
    notice: str


# ------------------------------------------------------------------ outreach
class OutreachCreate(BaseModel):
    profile_id: int
    founder_id: int
    status: OutreachStatus = "saved"
    notes: str | None = Field(None, max_length=5000)
    next_follow_up: date | None = None


class OutreachUpdate(BaseModel):
    status: OutreachStatus | None = None
    notes: str | None = Field(None, max_length=5000)
    next_follow_up: date | None = None
    clear_follow_up: bool = False


class OutreachOut(ORM):
    id: int
    profile_id: int
    founder_id: int
    draft_id: int | None
    subject: str | None
    status: str
    next_follow_up: date | None
    notes: str | None
    last_activity: datetime
    created_at: datetime
    founder_name: str
    founder_designation: str | None
    startup_name: str
    startup_id: int


class ActivityOut(ORM):
    id: int
    founder_id: int | None
    kind: str
    message: str
    created_at: datetime
