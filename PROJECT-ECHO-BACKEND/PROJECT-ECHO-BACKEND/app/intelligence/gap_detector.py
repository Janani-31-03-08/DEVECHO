import hashlib
import re
from typing import List
from sqlalchemy.orm import Session
from app.models.models import Decision, IntelligenceAlert, KnowledgeGap, KnowledgeUnit
import json
from ai_engine.generation.adaption_client import AdaptionClient
from app.utils.logger import get_logger

logger = get_logger(__name__)


class KnowledgeGapDetector:
    """Module 5: Knowledge Gap Detection."""

    GAP_PATTERNS = [
        (r"\b(tbd|to be determined|todo|pending|unknown|unclear|missing)\b", "missing_detail", "medium"),
        (r"\?$", "unanswered_question", "medium"),
    ]

    def run(self, db: Session, target_document_id: int | None = None) -> List[KnowledgeGap]:
        query = db.query(KnowledgeUnit)
        if target_document_id is not None:
            query = query.filter(KnowledgeUnit.document_id == target_document_id)
        units = query.all()

        detected: List[KnowledgeGap] = []

        # 1. Deterministic checks on knowledge units
        for u in units:
            for pattern, gap_type, severity in self.GAP_PATTERNS:
                if re.search(pattern, u.content, re.IGNORECASE | re.MULTILINE):
                    topic = (u.topic or u.title)[:255]
                    desc = f"Incomplete or unresolved information detected in '{u.title}': {u.content[:200]}"
                    rec = f"Collect missing details or resolve open items for '{topic}'."
                    gap = self._create_gap_if_new(
                        db,
                        topic=topic,
                        description=desc,
                        gap_type=gap_type,
                        severity=severity,
                        recommendation=rec,
                        related_document_id=u.document_id,
                    )
                    if gap:
                        detected.append(gap)
                    break

        # 2. Check decisions missing owner or date
        dec_query = db.query(Decision)
        if target_document_id is not None:
            dec_query = dec_query.filter(Decision.document_id == target_document_id)
        for d in dec_query.all():
            if not d.decision_maker or not d.decision_date:
                missing_fields = []
                if not d.decision_maker:
                    missing_fields.append("decision maker/owner")
                if not d.decision_date:
                    missing_fields.append("decision date")
                topic = (d.topic or d.title)[:255]
                desc = f"Decision '{d.title}' is missing {', '.join(missing_fields)}."
                rec = f"Record the {' and '.join(missing_fields)} for decision '{d.title}'."
                gap = self._create_gap_if_new(
                    db,
                    topic=topic,
                    description=desc,
                    gap_type="incomplete_process",
                    severity="medium",
                    recommendation=rec,
                    related_document_id=d.document_id,
                )
                if gap:
                    detected.append(gap)

        # 3. Optional Adaption-powered structural gap analysis
        try:
            llm_client = AdaptionClient()
        except ValueError:
            llm_client = None
        if llm_client is not None and units:
            sample = "\n".join(f"- [{u.category}] {u.title}: {u.content[:200]}" for u in units[:15])
            prompt = (
                "Analyze these organizational knowledge units and identify up to 3 critical knowledge gaps "
                "(missing owners, undocumented steps, unanswered questions, or incomplete processes).\n\n"
                f"{sample}\n\n"
                'Return JSON list: [{"topic": string, "description": string, "gap_type": "missing_detail"|"unanswered_question"|"incomplete_process", "severity": "low"|"medium"|"high", "recommendation": string}]'
            )
            try:
                items = json.loads(llm_client.generate_content(prompt))
                if isinstance(items, list):
                    for item in items[:3]:
                        gap = self._create_gap_if_new(
                            db,
                            topic=str(item.get("topic", "General"))[:255],
                            description=str(item.get("description", "")),
                            gap_type=str(item.get("gap_type", "missing_detail")),
                            severity=str(item.get("severity", "medium")),
                            recommendation=str(item.get("recommendation", "Gather missing documentation.")),
                            related_document_id=target_document_id,
                        )
                        if gap:
                            detected.append(gap)
            except Exception as exc:
                logger.warning("Gemini gap analysis failed: %s", exc)

        db.commit()
        return detected

    @staticmethod
    def _create_gap_if_new(
        db: Session,
        topic: str,
        description: str,
        gap_type: str,
        severity: str,
        recommendation: str,
        related_document_id: int | None,
    ) -> KnowledgeGap | None:
        if not description:
            return None
        gap_hash = hashlib.sha256(f"{topic}:{description}".encode()).hexdigest()
        if db.query(KnowledgeGap).filter(KnowledgeGap.gap_hash == gap_hash).first():
            return None

        gap = KnowledgeGap(
            topic=topic,
            description=description,
            gap_type=gap_type,
            severity=severity,
            recommendation=recommendation,
            related_document_id=related_document_id,
            status="open",
            gap_hash=gap_hash,
        )
        db.add(gap)
        db.flush()

        alert_hash = hashlib.sha256(f"gap:{gap_hash}".encode()).hexdigest()
        if not db.query(IntelligenceAlert).filter(IntelligenceAlert.alert_hash == alert_hash).first():
            db.add(
                IntelligenceAlert(
                    alert_type="gap",
                    severity=severity,
                    title=f"Knowledge gap: {topic}",
                    message=description,
                    reference_id=gap.id,
                    reference_table="knowledge_gaps",
                    alert_hash=alert_hash,
                )
            )
        return gap
