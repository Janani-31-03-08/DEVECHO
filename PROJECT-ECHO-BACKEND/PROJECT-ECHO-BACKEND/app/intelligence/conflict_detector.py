import hashlib
from typing import List
from sqlalchemy.orm import Session
from app.models.models import Conflict, IntelligenceAlert, KnowledgeUnit
import json
from ai_engine.generation.adaption_client import AdaptionClient
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ConflictDetector:
    """Module 1: Intelligent Conflict Detection across uploaded documents."""

    def run(self, db: Session, target_document_id: int | None = None) -> List[Conflict]:
        units = db.query(KnowledgeUnit).order_by(KnowledgeUnit.created_at.desc()).all()
        if len(units) < 2:
            return []

        if target_document_id is not None:
            new_units = [u for u in units if u.document_id == target_document_id]
            existing_units = [u for u in units if u.document_id != target_document_id]
        else:
            new_units = units
            existing_units = units

        if not new_units or not existing_units:
            return []

        try:
            llm_client = AdaptionClient()
        except ValueError:
            llm_client = None
        detected: List[Conflict] = []

        # Group candidate pairs by overlapping topic or title keywords
        pairs = self._find_candidate_pairs(new_units, existing_units)
        for unit_a, unit_b in pairs[:15]:  # cap per run to keep latency bounded
            conflict_hash = self._make_hash(unit_a.id, unit_b.id)
            if db.query(Conflict).filter(Conflict.conflict_hash == conflict_hash).first():
                continue

            result = self._evaluate_pair(unit_a, unit_b, llm_client)
            if result and result.get("is_conflict"):
                conflict = Conflict(
                    subject=result.get("subject", unit_a.topic or unit_a.title)[:255],
                    description=result.get("description", "Contradictory statements detected."),
                    severity=result.get("severity", "medium"),
                    status="open",
                    knowledge_unit_a_id=unit_a.id,
                    knowledge_unit_b_id=unit_b.id,
                    document_a_id=unit_a.document_id,
                    document_b_id=unit_b.document_id,
                    evidence_a=unit_a.content[:1000],
                    evidence_b=unit_b.content[:1000],
                    conflict_hash=conflict_hash,
                )
                db.add(conflict)
                db.flush()

                alert_hash = hashlib.sha256(f"conflict:{conflict_hash}".encode()).hexdigest()
                if not db.query(IntelligenceAlert).filter(IntelligenceAlert.alert_hash == alert_hash).first():
                    db.add(
                        IntelligenceAlert(
                            alert_type="conflict",
                            severity=conflict.severity,
                            title=f"Conflict detected: {conflict.subject}",
                            message=conflict.description,
                            reference_id=conflict.id,
                            reference_table="conflicts",
                            alert_hash=alert_hash,
                        )
                    )
                detected.append(conflict)

        db.commit()
        return detected

    @staticmethod
    def _find_candidate_pairs(new_units: List[KnowledgeUnit], existing_units: List[KnowledgeUnit]):
        pairs = []
        seen = set()
        for u1 in new_units:
            words1 = set((u1.topic or u1.title or "").lower().split())
            for u2 in existing_units:
                if u1.document_id == u2.document_id or u1.id == u2.id:
                    continue
                pair_key = tuple(sorted((u1.id, u2.id)))
                if pair_key in seen:
                    continue
                words2 = set((u2.topic or u2.title or "").lower().split())
                if (u1.topic and u2.topic and u1.topic.lower() == u2.topic.lower()) or len(words1 & words2) >= 2:
                    seen.add(pair_key)
                    pairs.append((u1, u2))
        return pairs

    @staticmethod
    def _evaluate_pair(unit_a: KnowledgeUnit, unit_b: KnowledgeUnit, llm_client) -> dict | None:
        if llm_client is not None:
            prompt = (
                "Compare these two organizational knowledge statements from different documents.\n"
                "Determine if they contradict each other on the same subject.\n\n"
                f"Statement A (Doc {unit_a.document_id}): {unit_a.content}\n\n"
                f"Statement B (Doc {unit_b.document_id}): {unit_b.content}\n\n"
                'Return JSON: {"is_conflict": boolean, "subject": string, "description": string, "severity": "low"|"medium"|"high"|"critical"}'
            )
            try:
                raw = llm_client.generate_content(prompt)
                return json.loads(raw)
            except Exception as exc:
                logger.warning("Gemini conflict evaluation failed: %s", exc)

        # Deterministic fallback: check for explicit negation/polarity differences on shared topic
        text_a = unit_a.content.lower()
        text_b = unit_b.content.lower()
        negations = ("not ", "never ", "no longer ", "deprecated", "cancelled", "disabled", "prohibited")
        a_neg = any(n in text_a for n in negations)
        b_neg = any(n in text_b for n in negations)
        if a_neg != b_neg:
            return {
                "is_conflict": True,
                "subject": unit_a.topic or unit_a.title,
                "description": f"Potential polarity contradiction between Document {unit_a.document_id} and Document {unit_b.document_id}.",
                "severity": "medium",
            }
        return None

    @staticmethod
    def _make_hash(id_a: int, id_b: int) -> str:
        a, b = sorted((id_a, id_b))
        return hashlib.sha256(f"{a}:{b}".encode()).hexdigest()
