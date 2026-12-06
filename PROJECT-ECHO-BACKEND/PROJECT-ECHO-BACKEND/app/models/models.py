from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False, index=True)
    file_type = Column(String(20), nullable=False)
    file_size = Column(Integer, nullable=False)
    file_hash = Column(String(64), unique=True, nullable=False, index=True)
    file_path = Column(String(500), nullable=False)
    title = Column(String(500), nullable=True)
    author = Column(String(255), nullable=True)
    doc_date = Column(DateTime, nullable=True)
    metadata_json = Column(Text, nullable=True)
    raw_text_length = Column(Integer, default=0)
    chunk_count = Column(Integer, default=0)
    status = Column(String(50), default="processed")
    uploaded_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    knowledge_units = relationship("KnowledgeUnit", back_populates="document", cascade="all, delete-orphan")
    sources = relationship("KnowledgeSource", back_populates="document", cascade="all, delete-orphan")
    decisions = relationship("Decision", back_populates="document", cascade="all, delete-orphan")


class KnowledgeUnit(Base):
    __tablename__ = "knowledge_units"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    category = Column(String(100), default="fact", index=True)
    topic = Column(String(255), nullable=True, index=True)
    confidence = Column(Float, default=0.8)
    source_chunk_index = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    document = relationship("Document", back_populates="knowledge_units")
    sources = relationship("KnowledgeSource", back_populates="knowledge_unit", cascade="all, delete-orphan")
    freshness_records = relationship(
        "FreshnessRecord",
        foreign_keys="FreshnessRecord.knowledge_unit_id",
        back_populates="knowledge_unit",
        cascade="all, delete-orphan",
    )


class KnowledgeSource(Base):
    __tablename__ = "knowledge_sources"

    id = Column(Integer, primary_key=True, index=True)
    knowledge_unit_id = Column(Integer, ForeignKey("knowledge_units.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_id = Column(String(255), nullable=True)
    page_or_section = Column(String(100), nullable=True)
    excerpt = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)

    knowledge_unit = relationship("KnowledgeUnit", back_populates="sources")
    document = relationship("Document", back_populates="sources")


class Conflict(Base):
    __tablename__ = "conflicts"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=False)
    severity = Column(String(50), default="medium")
    status = Column(String(50), default="open", index=True)
    knowledge_unit_a_id = Column(Integer, ForeignKey("knowledge_units.id", ondelete="SET NULL"), nullable=True)
    knowledge_unit_b_id = Column(Integer, ForeignKey("knowledge_units.id", ondelete="SET NULL"), nullable=True)
    document_a_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    document_b_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    evidence_a = Column(Text, nullable=False)
    evidence_b = Column(Text, nullable=False)
    conflict_hash = Column(String(64), unique=True, nullable=False, index=True)
    detected_at = Column(DateTime, default=utc_now)


class FreshnessRecord(Base):
    __tablename__ = "freshness_records"

    id = Column(Integer, primary_key=True, index=True)
    knowledge_unit_id = Column(Integer, ForeignKey("knowledge_units.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(50), nullable=False, index=True)  # Fresh, Aging, Outdated
    age_days = Column(Integer, default=0)
    superseded_by_unit_id = Column(Integer, ForeignKey("knowledge_units.id", ondelete="SET NULL"), nullable=True)
    reason = Column(Text, nullable=True)
    last_checked_at = Column(DateTime, default=utc_now)

    knowledge_unit = relationship("KnowledgeUnit", foreign_keys=[knowledge_unit_id], back_populates="freshness_records")


class ForgottenKnowledge(Base):
    __tablename__ = "forgotten_knowledge"

    id = Column(Integer, primary_key=True, index=True)
    knowledge_unit_id = Column(Integer, ForeignKey("knowledge_units.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    relevance_score = Column(Float, default=0.0)
    connected_topic = Column(String(255), nullable=False)
    recommendation = Column(Text, nullable=False)
    supporting_reference = Column(Text, nullable=False)
    status = Column(String(50), default="active", index=True)
    discovered_at = Column(DateTime, default=utc_now)


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"

    id = Column(Integer, primary_key=True, index=True)
    query_or_claim = Column(Text, nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    knowledge_unit_id = Column(Integer, ForeignKey("knowledge_units.id", ondelete="SET NULL"), nullable=True)
    chunk_id = Column(String(255), nullable=True)
    excerpt = Column(Text, nullable=False)
    relevance_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=utc_now)


class KnowledgeGap(Base):
    __tablename__ = "knowledge_gaps"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=False)
    gap_type = Column(String(100), default="missing_detail")
    severity = Column(String(50), default="medium")
    recommendation = Column(Text, nullable=False)
    related_document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(50), default="open", index=True)
    gap_hash = Column(String(64), unique=True, nullable=False, index=True)
    detected_at = Column(DateTime, default=utc_now)


class IntelligenceAlert(Base):
    __tablename__ = "intelligence_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(50), nullable=False, index=True)  # conflict, freshness, forgotten, gap
    severity = Column(String(50), default="medium")
    title = Column(String(500), nullable=False)
    message = Column(Text, nullable=False)
    reference_id = Column(Integer, nullable=True)
    reference_table = Column(String(100), nullable=True)
    is_read = Column(Boolean, default=False, index=True)
    alert_hash = Column(String(64), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=utc_now)


class Decision(Base):
    __tablename__ = "decisions"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    decision_maker = Column(String(255), nullable=True)
    decision_date = Column(DateTime, nullable=True)
    status = Column(String(50), default="active", index=True)
    topic = Column(String(255), nullable=True, index=True)
    evidence_excerpt = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    document = relationship("Document", back_populates="decisions")


class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), default="default", index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    confidence = Column(Float, default=0.0)
    has_sufficient_evidence = Column(Boolean, default=True)
    sources_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)
