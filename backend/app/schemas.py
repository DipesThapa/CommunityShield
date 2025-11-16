from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import AnyHttpUrl, BaseModel, EmailStr, HttpUrl, validator


class Verdict(str, Enum):
    SAFE = "safe"
    CAUTION = "caution"
    DANGER = "danger"

class PageFeatures(BaseModel):
    mixed_content: bool = False
    cross_origin_forms: int = 0
    http_forms: int = 0
    password_inputs: int = 0
    obfuscated_scripts: int = 0
    fullscreen_requests: bool = False
    suspicious_inputs: int = 0


class ScanRequest(BaseModel):
    url: AnyHttpUrl
    features: PageFeatures | None = None

    @validator("url", allow_reuse=True)
    def normalize_url(cls, value: HttpUrl) -> HttpUrl:  # noqa: N805
        return value


class ScanResponse(BaseModel):
    url: HttpUrl
    verdict: Verdict
    score: int
    reasons: list[str]
    blacklist_match: bool = False
    ai_confidence: float | None = None


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "v1"


class ReportStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ReportBase(BaseModel):
    url: HttpUrl
    description: str
    reporter_email: Optional[EmailStr] = None
    evidence_url: Optional[HttpUrl] = None
    tags: list[str] = []
    verdict: Optional[str] = None


class ReportCreate(ReportBase):
    pass


class Report(ReportBase):
    id: str
    status: ReportStatus
    moderator_notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ModerationUpdate(BaseModel):
    status: ReportStatus
    moderator_notes: Optional[str] = None


class ReportTrendingItem(BaseModel):
    domain: str
    report_count: int
    latest_url: HttpUrl
    tags: list[str]
    last_reported_at: datetime
