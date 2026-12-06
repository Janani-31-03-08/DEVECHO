import json
from pathlib import Path
from typing import Any, Dict, List
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.config import get_settings
from ai_engine.document_ai.chunker import chunk_document
from ai_engine.document_ai.text_extractor import extract_text
from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.generation.adaption_client import AdaptionClient
from ai_engine.vector_store.chroma_manager import ChromaDBManager
from intelligence.compatibility.compatibility_extractor import CompatibilityExtractor
from intelligence.compatibility.compatibility_store import CompatibilityStore
from intelligence.decision_memory.decision_extractor import DecisionExtractor
from intelligence.decision_memory.decision_store import DecisionStore
from app.document_processing.validator import (
    compute_file_hash,
    validate_file_extension,
    validate_file_size,
)
from app.models.models import Decision, Document, KnowledgeSource, KnowledgeUnit
from app.services.intelligence_orchestrator import IntelligenceOrchestrator
from app.utils.logger import get_logger

logger = get_logger(__name__)


class IngestionService:
    """End-to-end document ingestion and knowledge extraction pipeline."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.orchestrator = IntelligenceOrchestrator()

    def ingest_file(self, db: Session, filename: str, content: bytes, run_intelligence: bool = True) -> Dict[str, Any]:
        ext = validate_file_extension(filename)
        validate_file_size(content)
        file_hash = compute_file_hash(content)

        existing = db.query(Document).filter(Document.file_hash == file_hash).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate document: '{existing.filename}' (id={existing.id}) has identical content.",
            )

        self.settings.ensure_directories()
        safe_name = f"{file_hash[:12]}_{Path(filename).name}"
        file_path = Path(self.settings.upload_dir) / safe_name
        file_path.write_bytes(content)

        extracted = extract_text(file_path)
        cleaned_text = extracted.get("text", "").strip()
        raw_chunks = chunk_document(
            cleaned_text,
            metadata={"filename": Path(filename).name, "file_type": ext.lstrip(".")},
        )
        chunks = [c["text"] for c in raw_chunks]

        doc = Document(
            filename=Path(filename).name,
            file_type=ext.lstrip("."),
            file_size=len(content),
            file_hash=file_hash,
            file_path=str(file_path),
            title=Path(filename).stem,
            author=None,
            doc_date=None,
            metadata_json=json.dumps({"pages": extracted.get("pages", [])}, default=str),
            raw_text_length=len(cleaned_text),
            chunk_count=len(chunks),
            status="processed",
        )
        db.add(doc)
        db.flush()

        # Store chunks in ChromaDB
        embedding_service = EmbeddingService()
        chroma_manager = ChromaDBManager(persist_directory=self.settings.chroma_persist_dir)
        for c in raw_chunks:
            c["metadata"]["document_id"] = str(doc.id)
            c["metadata"]["title"] = doc.title or doc.filename
        if raw_chunks:
            embeddings = embedding_service.embed_texts(chunks)
            chroma_manager.add_chunks(raw_chunks, embeddings)
        chunk_ids = [f"{doc.id}_chunk_{c['chunk_id']}" for c in raw_chunks]

        # Extract structured knowledge units & decisions
        units = self._extract_knowledge_units(db, doc, chunks, chunk_ids)

        if self.settings.enable_decision_extraction and cleaned_text:
            self._extract_and_store_decisions(
                text=cleaned_text,
                doc=doc,
                embedding_service=embedding_service,
                chroma_manager=chroma_manager,
            )

        if self.settings.enable_compatibility_extraction and cleaned_text:
            self._extract_and_store_compatibility(
                text=cleaned_text,
                doc=doc,
                embedding_service=embedding_service,
                chroma_manager=chroma_manager,
            )

        db.commit()
        db.refresh(doc)

        intelligence_summary = {}
        if run_intelligence:
            intelligence_summary = self.orchestrator.run_all(db, target_document_id=doc.id)

        return {
            "document": doc,
            "knowledge_units_created": len(units),
            "chunks_stored": len(chunk_ids),
            "intelligence_summary": intelligence_summary,
        }

    def _extract_knowledge_units(
        self,
        db: Session,
        doc: Document,
        chunks: List[str],
        chunk_ids: List[str],
    ) -> List[KnowledgeUnit]:
        try:
            llm_client = AdaptionClient()
        except ValueError:
            llm_client = None
        created_units: List[KnowledgeUnit] = []

        if llm_client is not None and chunks:
            sample_text = "\n\n".join(chunks[:6])
            prompt = (
                "Extract key organizational knowledge units from this document.\n"
                "For each unit, provide: title, content, summary, category (one of: policy, decision, process, commitment, fact), "
                "topic, and if it is a decision, decision_maker (or null).\n\n"
                f"Document: {doc.filename}\n\n{sample_text}\n\n"
                'Return JSON list: [{"title": string, "content": string, "summary": string, "category": string, "topic": string, "decision_maker": string|null}]'
            )
            try:
                raw_json = llm_client.generate_content(prompt)
                items = json.loads(raw_json)
                if isinstance(items, list):
                    for idx, item in enumerate(items[:10]):
                        ku = KnowledgeUnit(
                            document_id=doc.id,
                            title=str(item.get("title", doc.title or doc.filename))[:500],
                            content=str(item.get("content", ""))[:4000],
                            summary=str(item.get("summary", ""))[:1000],
                            category=str(item.get("category", "fact"))[:100],
                            topic=str(item.get("topic", doc.title or "General"))[:255],
                            confidence=0.9,
                            source_chunk_index=min(idx, max(0, len(chunks) - 1)),
                        )
                        if not ku.content:
                            continue
                        db.add(ku)
                        db.flush()

                        c_id = chunk_ids[min(idx, len(chunk_ids) - 1)] if chunk_ids else None
                        db.add(
                            KnowledgeSource(
                                knowledge_unit_id=ku.id,
                                document_id=doc.id,
                                chunk_id=c_id,
                                excerpt=ku.content[:500],
                            )
                        )
                        if ku.category == "decision":
                            db.add(
                                Decision(
                                    document_id=doc.id,
                                    title=ku.title,
                                    description=ku.content,
                                    decision_maker=item.get("decision_maker"),
                                    decision_date=doc.doc_date,
                                    topic=ku.topic,
                                    evidence_excerpt=ku.content[:500],
                                )
                            )
                        created_units.append(ku)
                    if created_units:
                        return created_units
            except Exception as exc:
                logger.warning("Adaption knowledge extraction failed, using chunk-based extraction: %s", exc)

        # Deterministic fallback: create one knowledge unit per chunk (up to 10)
        for idx, chunk in enumerate(chunks[:10]):
            first_line = chunk.splitlines()[0][:120] if chunk.splitlines() else doc.filename
            category = "decision" if "decision" in chunk.lower() or "decided" in chunk.lower() else "fact"
            ku = KnowledgeUnit(
                document_id=doc.id,
                title=f"{doc.title or doc.filename} (Part {idx + 1})",
                content=chunk,
                summary=first_line,
                category=category,
                topic=(doc.title or doc.filename)[:255],
                confidence=0.75,
                source_chunk_index=idx,
            )
            db.add(ku)
            db.flush()
            c_id = chunk_ids[idx] if idx < len(chunk_ids) else None
            db.add(
                KnowledgeSource(
                    knowledge_unit_id=ku.id,
                    document_id=doc.id,
                    chunk_id=c_id,
                    excerpt=chunk[:500],
                )
            )
            if category == "decision":
                db.add(
                    Decision(
                        document_id=doc.id,
                        title=ku.title,
                        description=chunk[:1000],
                        decision_date=doc.doc_date,
                        topic=ku.topic,
                        evidence_excerpt=chunk[:500],
                    )
                )
            created_units.append(ku)

        return created_units

    def _extract_and_store_decisions(
        self,
        text: str,
        doc: Document,
        embedding_service: EmbeddingService,
        chroma_manager: ChromaDBManager,
    ) -> None:
        """Optionally extract and store technical decisions without failing upload."""
        try:
            llm_client = AdaptionClient()
            extractor = DecisionExtractor(llm_client=llm_client)
            decisions = extractor.extract_decisions(
                text=text,
                document_id=str(doc.id),
                filename=doc.filename,
            )
            if decisions:
                store = DecisionStore(
                    embedding_service=embedding_service,
                    chroma_manager=chroma_manager,
                )
                store.add_decisions(decisions)
        except Exception as exc:
            logger.warning(
                "Optional decision extraction failed for document %s: %s",
                doc.id,
                exc,
            )

    def _extract_and_store_compatibility(
        self,
        text: str,
        doc: Document,
        embedding_service: EmbeddingService,
        chroma_manager: ChromaDBManager,
    ) -> None:
        """Optionally extract and store compatibility records without failing upload."""
        try:
            llm_client = AdaptionClient()
            extractor = CompatibilityExtractor(llm_client=llm_client)
            records = extractor.extract_compatibility(
                text=text,
                document_id=str(doc.id),
                filename=doc.filename,
            )
            if records:
                store = CompatibilityStore(
                    embedding_service=embedding_service,
                    chroma_manager=chroma_manager,
                )
                store.add_records(records)
        except Exception as exc:
            logger.warning(
                "Optional compatibility extraction failed for document %s: %s",
                doc.id,
                exc,
            )
