from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    gemini_configured: bool
    gemini_model: str


class ResearchRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000, description="Natural-language research question.")
    urls: list[str] = Field(default_factory=list, max_length=10, description="Optional list of starting URLs.")
    max_pages: Optional[int] = Field(default=None, ge=1, le=10, description="Optional override for max pages to visit.")


class EvidenceItem(BaseModel):
    fact: str
    page_title: str
    source_url: str
    quote: str
    verified: bool = False
    verification_note: str = ""
    context_excerpt: str = ""


class SourceSummary(BaseModel):
    title: str
    url: str
    status: str = "visited"
    error: Optional[str] = None


class ProgressEvent(BaseModel):
    step: str
    message: str
    status: str = "info"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResearchTaskResponse(BaseModel):
    task_id: str
    user_id: str = ""
    question: str
    urls: list[str] = Field(default_factory=list)
    status: TaskStatus
    answer: Optional[str] = None
    unverified_warnings: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    sources: list[SourceSummary] = Field(default_factory=list)
    progress: list[ProgressEvent] = Field(default_factory=list)
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime
