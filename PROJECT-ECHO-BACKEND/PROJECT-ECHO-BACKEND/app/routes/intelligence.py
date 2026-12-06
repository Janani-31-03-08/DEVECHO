from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.intelligence.conflict_detector import ConflictDetector
from app.intelligence.evidence_qa import EvidenceQAEngine
from app.intelligence.forgotten_knowledge import ForgottenKnowledgeDetector
from app.intelligence.freshness_detector import FreshnessDetector
from app.intelligence.gap_detector import KnowledgeGapDetector
from app.models.models import (
    Conflict,
    ForgottenKnowledge,
    FreshnessRecord,
    IntelligenceAlert,
    KnowledgeGap,
)
from app.schemas.schemas import (
    ConflictOut,
    ForgottenKnowledgeOut,
    FreshnessOut,
    IntelligenceAlertOut,
    KnowledgeGapOut,
    CompatibilityQueryRequest,
    CompatibilityQueryResponse,
    CompatibilityRecordItem,
    DecisionMemoryItem,
    DecisionQueryRequest,
    DecisionQueryResponse,
    QARequest,
    QAResponse,
)
from app.services.intelligence_orchestrator import IntelligenceOrchestrator

router = APIRouter(prefix="/api/intelligence", tags=["Intelligence"])


@router.post("/run-all")
def run_all_intelligence(db: Session = Depends(get_db)):
    return IntelligenceOrchestrator().run_all(db)


@router.get("/conflicts", response_model=List[ConflictOut])
def list_conflicts(status_filter: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Conflict)
    if status_filter:
        q = q.filter(Conflict.status == status_filter)
    return q.order_by(Conflict.detected_at.desc()).all()


@router.post("/conflicts/run", response_model=List[ConflictOut])
def run_conflict_detection(db: Session = Depends(get_db)):
    return ConflictDetector().run(db)


@router.get("/freshness", response_model=List[FreshnessOut])
def list_freshness(status_filter: str | None = None, db: Session = Depends(get_db)):
    q = db.query(FreshnessRecord)
    if status_filter:
        q = q.filter(FreshnessRecord.status == status_filter)
    return q.order_by(FreshnessRecord.last_checked_at.desc()).all()


@router.post("/freshness/run", response_model=List[FreshnessOut])
def run_freshness_detection(db: Session = Depends(get_db)):
    return FreshnessDetector().run(db)


@router.get("/forgotten", response_model=List[ForgottenKnowledgeOut])
def list_forgotten_knowledge(db: Session = Depends(get_db)):
    return db.query(ForgottenKnowledge).order_by(ForgottenKnowledge.discovered_at.desc()).all()


@router.post("/forgotten/run", response_model=List[ForgottenKnowledgeOut])
def run_forgotten_discovery(db: Session = Depends(get_db)):
    return ForgottenKnowledgeDetector().run(db)


@router.post("/qa", response_model=QAResponse)
def ask_question(payload: QARequest, db: Session = Depends(get_db)):
    return EvidenceQAEngine().answer_question(
        db=db,
        question=payload.question,
        session_id=payload.session_id,
        top_k=payload.top_k,
    )


@router.get("/gaps", response_model=List[KnowledgeGapOut])
def list_knowledge_gaps(status_filter: str | None = None, db: Session = Depends(get_db)):
    q = db.query(KnowledgeGap)
    if status_filter:
        q = q.filter(KnowledgeGap.status == status_filter)
    return q.order_by(KnowledgeGap.detected_at.desc()).all()


@router.post("/gaps/run", response_model=List[KnowledgeGapOut])
def run_gap_detection(db: Session = Depends(get_db)):
    return KnowledgeGapDetector().run(db)


@router.get("/alerts", response_model=List[IntelligenceAlertOut])
def list_alerts(unread_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(IntelligenceAlert)
    if unread_only:
        q = q.filter(IntelligenceAlert.is_read.is_(False))
    return q.order_by(IntelligenceAlert.created_at.desc()).all()


@router.patch("/alerts/{alert_id}/read", response_model=IntelligenceAlertOut)
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(IntelligenceAlert).filter(IntelligenceAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    alert.is_read = True
    db.commit()
    db.refresh(alert)
    return alert


@router.get("/decisions", response_model=List[DecisionMemoryItem])
def list_stored_decisions():
    from app.intelligence.evidence_qa import get_chroma_manager

    settings = get_settings()
    manager = get_chroma_manager(settings.chroma_persist_dir)
    if manager.get_collection_count() == 0:
        return []

    collection = manager._get_collection()
    raw = collection.get(
        where={"record_type": "decision"},
        include=["documents", "metadatas"],
    )
    docs = raw.get("documents") or []
    metas = raw.get("metadatas") or []

    items: List[DecisionMemoryItem] = []
    for text, meta in zip(docs, metas):
        meta = meta or {}
        items.append(
            DecisionMemoryItem(
                decision_id=str(meta.get("decision_id", "")),
                decision_title=meta.get("decision_title") or None,
                chosen_technology=meta.get("chosen_technology") or None,
                document_id=meta.get("document_id"),
                filename=meta.get("filename"),
                page_number=meta.get("page_number"),
                text=text or "",
            )
        )
    return items


@router.get("/decisions/{decision_id}", response_model=DecisionMemoryItem)
def get_stored_decision(decision_id: str):
    from app.intelligence.evidence_qa import get_chroma_manager

    settings = get_settings()
    manager = get_chroma_manager(settings.chroma_persist_dir)
    if manager.get_collection_count() == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Decision not found."
        )

    collection = manager._get_collection()
    raw = collection.get(
        where={"decision_id": decision_id},
        include=["documents", "metadatas"],
    )
    docs = raw.get("documents") or []
    metas = raw.get("metadatas") or []
    if not docs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Decision not found."
        )

    meta = metas[0] or {}
    return DecisionMemoryItem(
        decision_id=str(meta.get("decision_id", decision_id)),
        decision_title=meta.get("decision_title") or None,
        chosen_technology=meta.get("chosen_technology") or None,
        document_id=meta.get("document_id"),
        filename=meta.get("filename"),
        page_number=meta.get("page_number"),
        text=docs[0] or "",
    )


@router.post("/decisions/query", response_model=DecisionQueryResponse)
def query_decisions(payload: DecisionQueryRequest):
    from ai_engine.embeddings.embedding_service import EmbeddingService
    from ai_engine.generation.adaption_client import AdaptionClient
    from ai_engine.retrieval.semantic_retriever import SemanticRetriever
    from app.intelligence.evidence_qa import get_chroma_manager
    from intelligence.decision_memory.decision_retriever import DecisionRetriever

    settings = get_settings()
    retriever = SemanticRetriever(
        EmbeddingService(),
        get_chroma_manager(settings.chroma_persist_dir),
    )
    try:
        llm_client = AdaptionClient()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Adaption AI is not configured: {exc}",
        )

    decision_retriever = DecisionRetriever(
        retriever=retriever,
        llm_client=llm_client,
    )
    result = decision_retriever.answer_decision_query(
        query=payload.query,
        top_k=payload.top_k,
    )
    return DecisionQueryResponse(
        answer=result["answer"],
        sources=result["sources"],
        status=result["status"],
    )


@router.get("/compatibility", response_model=List[CompatibilityRecordItem])
def list_compatibility_records():
    from app.intelligence.evidence_qa import get_chroma_manager

    settings = get_settings()
    manager = get_chroma_manager(settings.chroma_persist_dir)
    if manager.get_collection_count() == 0:
        return []

    collection = manager._get_collection()
    raw = collection.get(
        where={"record_type": "compatibility"},
        include=["documents", "metadatas"],
    )
    docs = raw.get("documents") or []
    metas = raw.get("metadatas") or []

    items: List[CompatibilityRecordItem] = []
    for text, meta in zip(docs, metas):
        meta = meta or {}
        items.append(
            CompatibilityRecordItem(
                compatibility_id=str(meta.get("compatibility_id", "")),
                technology_name=meta.get("technology_name") or None,
                technology_type=meta.get("technology_type") or None,
                version=meta.get("version") or None,
                document_id=meta.get("document_id"),
                filename=meta.get("filename"),
                page_number=meta.get("page_number"),
                text=text or "",
            )
        )
    return items


@router.get("/compatibility/{compatibility_id}", response_model=CompatibilityRecordItem)
def get_compatibility_record(compatibility_id: str):
    from app.intelligence.evidence_qa import get_chroma_manager

    settings = get_settings()
    manager = get_chroma_manager(settings.chroma_persist_dir)
    if manager.get_collection_count() == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compatibility record not found.",
        )

    collection = manager._get_collection()
    raw = collection.get(
        where={"compatibility_id": compatibility_id},
        include=["documents", "metadatas"],
    )
    docs = raw.get("documents") or []
    metas = raw.get("metadatas") or []
    if not docs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Compatibility record not found.",
        )

    meta = metas[0] or {}
    return CompatibilityRecordItem(
        compatibility_id=str(meta.get("compatibility_id", compatibility_id)),
        technology_name=meta.get("technology_name") or None,
        technology_type=meta.get("technology_type") or None,
        version=meta.get("version") or None,
        document_id=meta.get("document_id"),
        filename=meta.get("filename"),
        page_number=meta.get("page_number"),
        text=docs[0] or "",
    )


@router.post("/compatibility/query", response_model=CompatibilityQueryResponse)
def query_compatibility(payload: CompatibilityQueryRequest):
    from ai_engine.embeddings.embedding_service import EmbeddingService
    from ai_engine.generation.adaption_client import AdaptionClient
    from ai_engine.retrieval.semantic_retriever import SemanticRetriever
    from app.intelligence.evidence_qa import get_chroma_manager
    from intelligence.compatibility.compatibility_checker import CompatibilityChecker
    from intelligence.compatibility.compatibility_retriever import (
        CompatibilityRetriever,
    )

    settings = get_settings()
    retriever = SemanticRetriever(
        EmbeddingService(),
        get_chroma_manager(settings.chroma_persist_dir),
    )
    try:
        llm_client = AdaptionClient()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Adaption AI is not configured: {exc}",
        )

    checker = CompatibilityChecker(retriever=retriever, llm_client=llm_client)
    compat_retriever = CompatibilityRetriever(compatibility_checker=checker)
    result = compat_retriever.query_compatibility(
        query=payload.query,
        top_k=payload.top_k,
    )
    return CompatibilityQueryResponse(
        answer=result["answer"],
        sources=result["sources"],
        status=result["status"],
    )
