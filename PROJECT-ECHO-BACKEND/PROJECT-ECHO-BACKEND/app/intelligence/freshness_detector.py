import hashlib
from datetime import datetime, timezone
from typing import List
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models.models import Document, FreshnessRecord, IntelligenceAlert, KnowledgeUnit


class FreshnessDetector:
    """Module 2: Knowledge Freshness Detection."""

    def run(self, db: Session) -> List[FreshnessRecord]:
        settings = get_settings()
        now = datetime.now(timezone.utc)
        units = db.query(KnowledgeUnit).all()
        docs_by_id = {d.id: d for d in db.query(Document).all()}

        # Track newest unit per topic to detect superseding knowledge
        newest_by_topic: dict[str, KnowledgeUnit] = {}
        for u in units:
            if not u.topic:
                continue
            key = u.topic.strip().lower()
            current = newest_by_topic.get(key)
            if current is None or (u.created_at and current.created_at and u.created_at > current.created_at):
                newest_by_topic[key] = u

        records: List[FreshnessRecord] = []
        for u in units:
            doc = docs_by_id.get(u.document_id)
            ref_date = (doc.doc_date or doc.uploaded_at) if doc else u.created_at
            if ref_date and ref_date.tzinfo is None:
                ref_date = ref_date.replace(tzinfo=timezone.utc)

            age_days = max(0, (now - ref_date).days) if ref_date else 0

            superseded_by_id = None
            reason = f"Knowledge age is {age_days} days."
            if u.topic:
                newest = newest_by_topic.get(u.topic.strip().lower())
                if newest and newest.id != u.id and newest.document_id != u.document_id:
                    superseded_by_id = newest.id
                    status = "Outdated"
                    reason = f"Superseded by newer knowledge unit #{newest.id} in document #{newest.document_id}."
                elif age_days >= settings.freshness_outdated_days:
                    status = "Outdated"
                elif age_days >= settings.freshness_aging_days:
                    status = "Aging"
                else:
                    status = "Fresh"
            else:
                if age_days >= settings.freshness_outdated_days:
                    status = "Outdated"
                elif age_days >= settings.freshness_aging_days:
                    status = "Aging"
                else:
                    status = "Fresh"

            existing = (
                db.query(FreshnessRecord)
                .filter(FreshnessRecord.knowledge_unit_id == u.id)
                .first()
            )
            if existing:
                existing.status = status
                existing.age_days = age_days
                existing.superseded_by_unit_id = superseded_by_id
                existing.reason = reason
                existing.last_checked_at = now
                record = existing
            else:
                record = FreshnessRecord(
                    knowledge_unit_id=u.id,
                    document_id=u.document_id,
                    status=status,
                    age_days=age_days,
                    superseded_by_unit_id=superseded_by_id,
                    reason=reason,
                    last_checked_at=now,
                )
                db.add(record)
                db.flush()

            if status == "Outdated":
                alert_hash = hashlib.sha256(f"freshness:{u.id}:outdated".encode()).hexdigest()
                if not db.query(IntelligenceAlert).filter(IntelligenceAlert.alert_hash == alert_hash).first():
                    db.add(
                        IntelligenceAlert(
                            alert_type="freshness",
                            severity="medium",
                            title=f"Outdated knowledge: {u.title}",
                            message=reason,
                            reference_id=record.id,
                            reference_table="freshness_records",
                            alert_hash=alert_hash,
                        )
                    )
            records.append(record)

        db.commit()
        return records
