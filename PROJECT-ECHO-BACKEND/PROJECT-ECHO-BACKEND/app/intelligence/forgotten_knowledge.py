import hashlib
from typing import List
from sqlalchemy.orm import Session
from app.models.models import Document, ForgottenKnowledge, IntelligenceAlert, KnowledgeUnit


class ForgottenKnowledgeDetector:
    """Module 3: Proactive Forgotten Knowledge Discovery."""

    def run(self, db: Session, target_document_id: int | None = None) -> List[ForgottenKnowledge]:
        units = db.query(KnowledgeUnit).order_by(KnowledgeUnit.created_at.asc()).all()
        if len(units) < 2:
            return []

        docs_by_id = {d.id: d for d in db.query(Document).all()}
        if target_document_id is not None:
            recent_units = [u for u in units if u.document_id == target_document_id]
            older_units = [u for u in units if u.document_id != target_document_id]
        else:
            midpoint = max(1, len(units) // 2)
            older_units = units[:midpoint]
            recent_units = units[midpoint:]

        discovered: List[ForgottenKnowledge] = []
        for old_u in older_units:
            if old_u.category not in ("decision", "commitment", "policy", "fact"):
                continue
            old_words = set((old_u.topic or old_u.title or "").lower().split())
            for new_u in recent_units:
                if old_u.document_id == new_u.document_id:
                    continue
                new_words = set((new_u.topic or new_u.title or "").lower().split())
                overlap = old_words & new_words
                if not overlap and not (old_u.topic and new_u.topic and old_u.topic.lower() == new_u.topic.lower()):
                    continue

                exists = (
                    db.query(ForgottenKnowledge)
                    .filter(
                        ForgottenKnowledge.knowledge_unit_id == old_u.id,
                        ForgottenKnowledge.connected_topic == (new_u.topic or new_u.title)[:255],
                    )
                    .first()
                )
                if exists:
                    continue

                old_doc = docs_by_id.get(old_u.document_id)
                doc_name = old_doc.filename if old_doc else f"Document #{old_u.document_id}"
                score = min(1.0, 0.5 + 0.1 * len(overlap))

                fk = ForgottenKnowledge(
                    knowledge_unit_id=old_u.id,
                    document_id=old_u.document_id,
                    relevance_score=round(score, 2),
                    connected_topic=(new_u.topic or new_u.title)[:255],
                    recommendation=(
                        f"Historical {old_u.category} '{old_u.title}' from {doc_name} "
                        f"may be relevant to current topic '{new_u.topic or new_u.title}'."
                    ),
                    supporting_reference=f"{doc_name}: {old_u.content[:300]}",
                    status="active",
                )
                db.add(fk)
                db.flush()

                alert_hash = hashlib.sha256(f"forgotten:{old_u.id}:{fk.connected_topic}".encode()).hexdigest()
                if not db.query(IntelligenceAlert).filter(IntelligenceAlert.alert_hash == alert_hash).first():
                    db.add(
                        IntelligenceAlert(
                            alert_type="forgotten",
                            severity="low",
                            title=f"Relevant historical knowledge: {old_u.title}",
                            message=fk.recommendation,
                            reference_id=fk.id,
                            reference_table="forgotten_knowledge",
                            alert_hash=alert_hash,
                        )
                    )
                discovered.append(fk)
                break

        db.commit()
        return discovered
