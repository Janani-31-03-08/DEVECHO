from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import (
    Conflict,
    Decision,
    Document,
    ForgottenKnowledge,
    FreshnessRecord,
    IntelligenceAlert,
    KnowledgeGap,
    KnowledgeUnit,
)

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db)) -> Dict[str, Any]:
    return {
        "documents": db.query(Document).count(),
        "knowledge_units": db.query(KnowledgeUnit).count(),
        "open_conflicts": db.query(Conflict).filter(Conflict.status == "open").count(),
        "outdated_knowledge": db.query(FreshnessRecord).filter(FreshnessRecord.status == "Outdated").count(),
        "forgotten_knowledge": db.query(ForgottenKnowledge).filter(ForgottenKnowledge.status == "active").count(),
        "open_gaps": db.query(KnowledgeGap).filter(KnowledgeGap.status == "open").count(),
        "unread_alerts": db.query(IntelligenceAlert).filter(IntelligenceAlert.is_read.is_(False)).count(),
        "decisions": db.query(Decision).count(),
    }


@router.get("/knowledge-graph")
def get_knowledge_graph(db: Session = Depends(get_db)) -> Dict[str, Any]:
    docs = db.query(Document).all()
    units = db.query(KnowledgeUnit).all()
    conflicts = db.query(Conflict).all()

    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []

    for d in docs:
        nodes.append({"id": f"doc_{d.id}", "label": d.filename, "type": "document"})

    for u in units:
        nodes.append({"id": f"ku_{u.id}", "label": u.title, "type": "knowledge_unit", "category": u.category})
        edges.append({"source": f"doc_{u.document_id}", "target": f"ku_{u.id}", "relation": "contains"})

    for c in conflicts:
        if c.knowledge_unit_a_id and c.knowledge_unit_b_id:
            edges.append(
                {
                    "source": f"ku_{c.knowledge_unit_a_id}",
                    "target": f"ku_{c.knowledge_unit_b_id}",
                    "relation": "conflicts_with",
                    "severity": c.severity,
                }
            )

    return {"nodes": nodes, "edges": edges}


@router.get("/decision-timeline")
def get_decision_timeline(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    decisions = db.query(Decision).order_by(Decision.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "document_id": d.document_id,
            "title": d.title,
            "description": d.description,
            "decision_maker": d.decision_maker,
            "decision_date": d.decision_date.isoformat() if d.decision_date else None,
            "status": d.status,
            "topic": d.topic,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in decisions
    ]
