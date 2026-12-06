from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_type: str
    file_size: int
    title: Optional[str] = None
    author: Optional[str] = None
    doc_date: Optional[datetime] = None
    raw_text_length: int
    chunk_count: int
    status: str
    uploaded_at: datetime


class DocumentUploadResponse(BaseModel):
    document: DocumentOut
    knowledge_units_created: int
    chunks_stored: int
    intelligence_summary: Dict[str, Any]


class KnowledgeUnitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    title: str
    content: str
    summary: Optional[str] = None
    category: str
    topic: Optional[str] = None
    confidence: float
    created_at: datetime


class ConflictOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject: str
    description: str
    severity: str
    status: str
    document_a_id: Optional[int] = None
    document_b_id: Optional[int] = None
    evidence_a: str
    evidence_b: str
    detected_at: datetime


class FreshnessOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    knowledge_unit_id: int
    document_id: int
    status: str
    age_days: int
    superseded_by_unit_id: Optional[int] = None
    reason: Optional[str] = None
    last_checked_at: datetime


class ForgottenKnowledgeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    knowledge_unit_id: int
    document_id: int
    relevance_score: float
    connected_topic: str
    recommendation: str
    supporting_reference: str
    status: str
    discovered_at: datetime


class KnowledgeGapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    description: str
    gap_type: str
    severity: str
    recommendation: str
    related_document_id: Optional[int] = None
    status: str
    detected_at: datetime


class IntelligenceAlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_type: str
    severity: str
    title: str
    message: str
    reference_id: Optional[int] = None
    reference_table: Optional[str] = None
    is_read: bool
    created_at: datetime


class QARequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    session_id: str = "default"
    top_k: int = Field(default=5, ge=1, le=20)


class QASource(BaseModel):
    document_id: Optional[int] = None
    document_name: str
    chunk_id: Optional[str] = None
    excerpt: str
    relevance_score: float


class QAResponse(BaseModel):
    question: str
    answer: str
    confidence: float
    has_sufficient_evidence: bool
    sources: List[QASource]


class DecisionMemoryItem(BaseModel):
    decision_id: str
    decision_title: Optional[str] = None
    chosen_technology: Optional[str] = None
    document_id: Optional[str] = None
    filename: Optional[str] = None
    page_number: Optional[int] = None
    text: str


class DecisionQueryRequest(BaseModel):
    query: str
    top_k: int = 5


class DecisionQuerySource(BaseModel):
    decision_id: Optional[str] = None
    document_id: Optional[str] = None
    filename: Optional[str] = None
    page_number: Optional[int] = None
    distance: Optional[float] = None


class DecisionQueryResponse(BaseModel):
    answer: str
    sources: List[DecisionQuerySource]
    status: str


class CompatibilityRecordItem(BaseModel):
    compatibility_id: str
    technology_name: Optional[str] = None
    technology_type: Optional[str] = None
    version: Optional[str] = None
    document_id: Optional[str] = None
    filename: Optional[str] = None
    page_number: Optional[int] = None
    text: str


class CompatibilityQueryRequest(BaseModel):
    query: str
    top_k: int = 5


class CompatibilityQuerySource(BaseModel):
    compatibility_id: Optional[str] = None
    document_id: Optional[str] = None
    filename: Optional[str] = None
    page_number: Optional[int] = None
    distance: Optional[float] = None


class CompatibilityQueryResponse(BaseModel):
    answer: str
    sources: List[CompatibilityQuerySource]
    status: str
