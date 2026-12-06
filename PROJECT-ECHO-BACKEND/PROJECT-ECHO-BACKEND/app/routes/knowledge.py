from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import KnowledgeUnit
from app.schemas.schemas import KnowledgeUnitOut
from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.retrieval.semantic_retriever import SemanticRetriever
from ai_engine.vector_store.chroma_manager import ChromaDBManager

router = APIRouter(prefix="/api/knowledge", tags=["Knowledge"])


@router.get("/search")
def search_knowledge(
    q: str = Query(..., min_length=2, description="Semantic search query"),
    top_k: int = Query(default=5, ge=1, le=20),
) -> Dict[str, Any]:
    retriever = SemanticRetriever(EmbeddingService(), ChromaDBManager())
    results = retriever.search(query=q, top_k=top_k)
    return {"query": q, "count": len(results), "results": results}


@router.get("", response_model=List[KnowledgeUnitOut])
def list_knowledge_units(
    category: str | None = None,
    topic: str | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(KnowledgeUnit)
    if category:
        query = query.filter(KnowledgeUnit.category == category)
    if topic:
        query = query.filter(KnowledgeUnit.topic.ilike(f"%{topic}%"))
    return query.order_by(KnowledgeUnit.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{unit_id}", response_model=KnowledgeUnitOut)
def get_knowledge_unit(unit_id: int, db: Session = Depends(get_db)):
    unit = db.query(KnowledgeUnit).filter(KnowledgeUnit.id == unit_id).first()
    if not unit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge unit not found.")
    return unit
