from typing import Any, Dict
from sqlalchemy.orm import Session
from app.intelligence.conflict_detector import ConflictDetector
from app.intelligence.forgotten_knowledge import ForgottenKnowledgeDetector
from app.intelligence.freshness_detector import FreshnessDetector
from app.intelligence.gap_detector import KnowledgeGapDetector
from app.utils.logger import get_logger

logger = get_logger(__name__)


class IntelligenceOrchestrator:
    """Central service coordinating all intelligence modules."""

    def __init__(self) -> None:
        self.conflict_detector = ConflictDetector()
        self.freshness_detector = FreshnessDetector()
        self.forgotten_detector = ForgottenKnowledgeDetector()
        self.gap_detector = KnowledgeGapDetector()

    def run_all(self, db: Session, target_document_id: int | None = None) -> Dict[str, Any]:
        """Run all background intelligence modules and return summary counts."""
        logger.info("Running intelligence orchestration (target_document_id=%s)", target_document_id)

        conflicts = self.conflict_detector.run(db, target_document_id=target_document_id)
        freshness = self.freshness_detector.run(db)
        forgotten = self.forgotten_detector.run(db, target_document_id=target_document_id)
        gaps = self.gap_detector.run(db, target_document_id=target_document_id)

        summary = {
            "new_conflicts": len(conflicts),
            "freshness_evaluated": len(freshness),
            "new_forgotten_links": len(forgotten),
            "new_knowledge_gaps": len(gaps),
        }
        logger.info("Intelligence orchestration complete: %s", summary)
        return summary
