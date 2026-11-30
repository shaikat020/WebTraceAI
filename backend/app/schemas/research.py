from datetime import datetime, timezone
from enum import Enum
from typing import Literal, Optional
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
    collection_id: Optional[str] = Field(default=None, description="Optional research collection/project ID.")


class CollectionCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: str = Field(default="", max_length=300)


class CollectionResponse(BaseModel):
    collection_id: str
    user_id: str
    name: str
    description: str = ""
    created_at: datetime


class AssignCollectionRequest(BaseModel):
    collection_id: Optional[str] = None


class FollowUpRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=1500)


class EvidenceItem(BaseModel):
    evidence_id: str = ""
    fact: str
    page_title: str
    source_url: str
    quote: str
    verified: bool = False
    verification_note: str = ""
    context_excerpt: str = ""


class ClaimClassification(str, Enum):
    AGREEMENT = "agreement"
    CONTRADICTION = "contradiction"
    UNIQUE = "unique"
    UNCERTAIN = "uncertain"


class AnalyzedSourceRef(BaseModel):
    source_title: str
    source_url: str
    quote: str
    evidence_id: str = ""


class ClaimAnalysisItem(BaseModel):
    claim: str
    classification: ClaimClassification
    supporting_sources: list[AnalyzedSourceRef] = Field(default_factory=list)
    contradicting_sources: list[AnalyzedSourceRef] = Field(default_factory=list)
    related_sources: list[AnalyzedSourceRef] = Field(default_factory=list)
    explanation: str
    confidence: Optional[str] = None
    limitations: list[str] = Field(default_factory=list)


class EvidenceAnalysisSummary(BaseModel):
    total_claims: int = 0
    agreement_count: int = 0
    contradiction_count: int = 0
    unique_count: int = 0
    uncertain_count: int = 0


class EvidenceAnalysisResult(BaseModel):
    summary: EvidenceAnalysisSummary = Field(default_factory=EvidenceAnalysisSummary)
    claims: list[ClaimAnalysisItem] = Field(default_factory=list)
    analysis_note: str = ""
    failed: bool = False


class GraphNodeType(str, Enum):
    CLAIM = "claim"
    SOURCE = "source"
    ORGANIZATION = "organization"
    PERSON = "person"
    DATE = "date"
    FACT = "fact"


class GraphNode(BaseModel):
    id: str
    label: str
    node_type: GraphNodeType
    subtitle: str = ""
    url: Optional[str] = None
    evidence_ids: list[str] = Field(default_factory=list)
    classification: Optional[str] = None


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relation: str
    evidence_id: str = ""


class KnowledgeGraphResult(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    node_counts: dict[str, int] = Field(default_factory=dict)
    note: str = ""
    failed: bool = False


class SourceSummary(BaseModel):
    title: str
    url: str
    status: str = "visited"
    error: Optional[str] = None
    author: Optional[str] = None
    published_date: Optional[str] = None


class SourceQualityItem(BaseModel):
    source_title: str
    source_url: str
    author: str = "Not stated"
    published_date: str = "Not stated"
    source_type: str = "unknown"
    is_primary_source: bool = False
    evidence_count: int = 0
    corroboration_count: int = 0
    conflict_count: int = 0
    quality_tier: Literal["high", "moderate", "limited"] = "limited"
    rationale: str = ""


class TimelineEvent(BaseModel):
    date_label: str
    sort_key: str = "9999-99-99"
    event: str
    source_title: str
    source_url: str
    quote: str
    evidence_id: str = ""


class TimelineResult(BaseModel):
    events: list[TimelineEvent] = Field(default_factory=list)
    note: str = ""
    failed: bool = False


class FollowUpMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    citations: list[AnalyzedSourceRef] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ProgressEvent(BaseModel):
    step: str
    message: str
    status: str = "info"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResearchTaskResponse(BaseModel):
    task_id: str
    user_id: str = ""
    collection_id: Optional[str] = None
    question: str
    urls: list[str] = Field(default_factory=list)
    status: TaskStatus
    answer: Optional[str] = None
    unverified_warnings: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    evidence_analysis: Optional[EvidenceAnalysisResult] = None
    knowledge_graph: Optional[KnowledgeGraphResult] = None
    source_quality: list[SourceQualityItem] = Field(default_factory=list)
    timeline: Optional[TimelineResult] = None
    follow_ups: list[FollowUpMessage] = Field(default_factory=list)
    sources: list[SourceSummary] = Field(default_factory=list)
    progress: list[ProgressEvent] = Field(default_factory=list)
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime
