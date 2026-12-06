import json
import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models.models import ChatHistory, Document, EvidenceRecord
from ai_engine.embeddings.embedding_service import EmbeddingService
from ai_engine.generation.adaption_client import AdaptionClient
from app.utils.logger import get_logger
from ai_engine.retrieval.semantic_retriever import SemanticRetriever
from ai_engine.vector_store.chroma_manager import ChromaDBManager

logger = get_logger(__name__)

_cached_embedding_service: EmbeddingService | None = None
_cached_chroma_manager: ChromaDBManager | None = None


def get_chroma_manager(persist_dir: str | None = None) -> ChromaDBManager:
    """Return a cached ChromaDBManager instance for the given persist directory."""
    global _cached_chroma_manager
    target_dir = str(persist_dir or get_settings().chroma_persist_dir)
    if _cached_chroma_manager is None or _cached_chroma_manager.persist_directory != target_dir:
        _cached_chroma_manager = ChromaDBManager(persist_directory=target_dir)
    return _cached_chroma_manager


def _get_retriever() -> SemanticRetriever:
    global _cached_embedding_service
    if _cached_embedding_service is None:
        _cached_embedding_service = EmbeddingService()
    return SemanticRetriever(_cached_embedding_service, get_chroma_manager())


def prewarm_embedding_model() -> bool:
    """Pre-warm the cached SentenceTransformer model once at startup."""
    start = time.perf_counter()
    try:
        retriever = _get_retriever()
        retriever.embedding_service.load_model()
        logger.info(
            "Embedding model pre-warmed in %.2fs",
            time.perf_counter() - start,
        )
        return True
    except Exception as exc:
        logger.error("Embedding model pre-warm failed: %s", exc)
        return False


class EvidenceQAEngine:
    """Module 4: Evidence-Based Answer Generation."""

    MIN_SIMILARITY = 0.2

    def answer_question(
        self,
        db: Session,
        question: str,
        session_id: str = "default",
        top_k: int = 5,
    ) -> Dict[str, Any]:
        start_time = time.perf_counter()
        logger.info("QA stage 1: retrieving context for question=%r", question)
        retrieval_start = time.perf_counter()
        retriever = _get_retriever()
        results = retriever.search(query=question, top_k=top_k)
        logger.info(
            "QA stage 2: retrieved %d candidate chunks in %.2fs",
            len(results),
            time.perf_counter() - retrieval_start,
        )

        for r in results:
            r["similarity"] = 1.0 / (1.0 + float(r.get("distance", 1.0)))

        relevant = [r for r in results if r.get("similarity", 0.0) >= self.MIN_SIMILARITY]
        if not relevant:
            answer = (
                "Insufficient evidence is available in the current knowledge base to answer this question reliably. "
                "Please upload relevant documents before asking."
            )
            chat = ChatHistory(
                session_id=session_id,
                question=question,
                answer=answer,
                confidence=0.0,
                has_sufficient_evidence=False,
                sources_json="[]",
            )
            db.add(chat)
            db.commit()
            return {
                "question": question,
                "answer": answer,
                "confidence": 0.0,
                "has_sufficient_evidence": False,
                "sources": [],
            }

        docs_by_id = {d.id: d for d in db.query(Document).all()}
        sources_payload: List[Dict[str, Any]] = []
        context_blocks: List[str] = []

        for item in relevant:
            meta = item.get("metadata", {})
            raw_doc_id = meta.get("document_id") or item.get("document_id")
            try:
                doc_id = int(raw_doc_id) if raw_doc_id is not None else None
            except (TypeError, ValueError):
                doc_id = None
            doc = docs_by_id.get(doc_id) if doc_id is not None else None
            filename = doc.filename if doc else meta.get("filename", "Unknown Document")
            text_content = item.get("text", "")
            excerpt = text_content[:500]
            score = item.get("similarity", 0.0)

            raw_chunk_id = item.get("chunk_id")
            chunk_id_str = str(raw_chunk_id) if raw_chunk_id is not None else None

            sources_payload.append(
                {
                    "document_id": doc_id,
                    "document_name": filename,
                    "chunk_id": chunk_id_str,
                    "excerpt": excerpt,
                    "relevance_score": score,
                }
            )
            context_blocks.append(f"[Source: {filename}]\n{text_content}")

            if doc_id is not None:
                db.add(
                    EvidenceRecord(
                        query_or_claim=question,
                        document_id=doc_id,
                        chunk_id=chunk_id_str,
                        excerpt=excerpt,
                        relevance_score=score,
                    )
                )

        try:
            llm_client = AdaptionClient()
        except ValueError:
            llm_client = None
        if llm_client is not None:
            system_instruction = (
                "You are Project ECHO's Evidence-Based Answer Engine. "
                "Answer the user's question ONLY using the provided source excerpts. "
                "Format your response in clean Markdown, adapting the structure to the question "
                "(using relevant sections such as '## Direct Answer', '## Key Points', '## Detailed Explanation', "
                "'## Evidence & Citations', and '## Limitations / Knowledge Gaps' only when appropriate). "
                "Use bullet points for multiple items, numbered lists for sequential procedures, tables for comparisons, "
                "and fenced code blocks for code or commands. Highlight key technical terms with **bold**. "
                "Cite the exact document names for every claim. "
                "If the provided sources do not contain enough information, state clearly what is missing. "
                "Never invent facts, citations, or extrapolate beyond the sources."
            )
            prompt = (
                f"Question: {question}\n\n"
                "Verified Sources:\n"
                + "\n\n---\n\n".join(context_blocks)
            )
            logger.info("QA stage 3: generating answer with AdaptionClient")
            try:
                gen_start = time.perf_counter()
                answer = llm_client.generate_content(f"{system_instruction}\n\n{prompt}")
                logger.info("QA stage 3: Adaption generation completed in %.2fs", time.perf_counter() - gen_start)
            except Exception as exc:
                logger.warning("QA stage 3: Adaption generation failed/timed out, using fallback answer: %s", exc)
                answer = self._fallback_answer(sources_payload, question=question)
        else:
            logger.info("QA stage 3: AdaptionClient unavailable, using fallback answer")
            answer = self._fallback_answer(sources_payload, question=question)

        avg_conf = round(sum(s["relevance_score"] for s in sources_payload) / len(sources_payload), 2)
        chat = ChatHistory(
            session_id=session_id,
            question=question,
            answer=answer,
            confidence=avg_conf,
            has_sufficient_evidence=True,
            sources_json=json.dumps(sources_payload),
        )
        db_start = time.perf_counter()
        db.add(chat)
        db.commit()
        logger.info(
            "QA stage 4: database commit completed in %.2fs (total=%.2fs)",
            time.perf_counter() - db_start,
            time.perf_counter() - start_time,
        )

        return {
            "question": question,
            "answer": answer,
            "confidence": avg_conf,
            "has_sufficient_evidence": True,
            "sources": sources_payload,
        }

    @staticmethod
    def _fallback_answer(sources: List[Dict[str, Any]], question: str = "") -> str:
        import re

        if not sources:
            return (
                "## Direct Answer\n"
                "Insufficient evidence is available in the current knowledge base to answer this question reliably.\n\n"
                "## Limitations\n"
                "- No matching document excerpts were found."
            )

        stop_words = {
            "what", "is", "are", "the", "a", "an", "in", "for", "of", "to",
            "and", "or", "how", "why", "when", "where", "which", "who", "used",
        }
        query_terms = {
            w for w in re.findall(r"[a-z0-9]+", question.lower()) if w not in stop_words
        }

        candidates = []
        seen = set()
        for s in sources:
            raw = (s.get("excerpt") or "").strip()
            if not raw:
                continue
            parts = re.split(r"(?<=[.!?])\s+|\n+", raw)
            for part in parts:
                sentence = part.strip(" -•\t\r\n")
                if len(sentence) < 20:
                    continue
                if sentence.endswith("?") or sentence.endswith(":"):
                    continue
                if sentence[0].islower():
                    continue
                norm = re.sub(r"\s+", " ", sentence.lower())
                if norm in seen:
                    continue
                seen.add(norm)
                terms = set(re.findall(r"[a-z0-9]+", norm))
                overlap = len(query_terms & terms) if query_terms else 0
                candidates.append((overlap, s["document_name"], sentence))

        cited_docs: List[str] = []
        for s in sources:
            name = s.get("document_name")
            if name and name not in cited_docs:
                cited_docs.append(name)

        if not candidates:
            return (
                "## Direct Answer\n"
                "The retrieved documents do not contain enough clear factual statements to answer this question.\n\n"
                "## Evidence & Citations\n"
                + "\n".join(f"- **{doc}**" for doc in cited_docs)
                + "\n\n## Limitations\n- External LLM synthesis is currently unavailable."
            )

        candidates.sort(key=lambda x: x[0], reverse=True)
        selected = candidates[:4]
        direct = selected[0][2]
        key_points = [sentence for _, _, sentence in selected[1:]]

        sections = [f"## Direct Answer\n{direct}"]
        if key_points:
            sections.append(
                "## Key Points\n" + "\n".join(f"- {pt}" for pt in key_points)
            )
        sections.append(
            "## Evidence & Citations\n" + "\n".join(f"- **{doc}**" for doc in cited_docs)
        )
        sections.append(
            "## Limitations\n- Generated from retrieved document excerpts (LLM synthesis unavailable)."
        )
        return "\n\n".join(sections)
