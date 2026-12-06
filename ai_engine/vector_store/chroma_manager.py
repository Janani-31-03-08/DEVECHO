"""ChromaDB Vector Store manager for DEV ECHO.

Provides persistent local vector storage, semantic search, and document-level
deletion using ChromaDB.
"""

from __future__ import annotations

import gc
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

DEFAULT_COLLECTION_NAME = "dev_echo_knowledge"
DEFAULT_PERSIST_DIRECTORY = str(
    Path(__file__).resolve().parents[2] / "data" / "chroma_db"
)


class ChromaDBManager:
    """Manages persistent ChromaDB storage and vector search operations."""

    def __init__(
        self,
        persist_directory: Optional[Union[str, Path]] = None,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        client: Optional[Any] = None,
    ) -> None:
        """Initialize ChromaDBManager configuration.

        Args:
            persist_directory: Local directory for persistent ChromaDB storage.
            collection_name: Name of the ChromaDB collection.
            client: Optional pre-configured ChromaDB client (useful for testing).
        """
        self.persist_directory = str(persist_directory or DEFAULT_PERSIST_DIRECTORY)
        self.collection_name = collection_name
        self._client = client
        self._collection: Optional[Any] = None

    def _get_collection(self) -> Any:
        """Lazily initialize the ChromaDB client and return the collection."""
        if self._collection is not None:
            return self._collection

        try:
            if self._client is None:
                import chromadb

                Path(self.persist_directory).mkdir(parents=True, exist_ok=True)
                self._client = chromadb.PersistentClient(path=self.persist_directory)

            self._collection = self._client.get_or_create_collection(
                name=self.collection_name
            )
            return self._collection
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ChromaDB: {exc}") from exc

    @staticmethod
    def _validate_embedding(embedding: Any) -> List[float]:
        """Validate that an embedding is a non-empty list of numbers."""
        if not isinstance(embedding, list) or len(embedding) == 0:
            raise ValueError("Embedding must be a non-empty list of floats.")
        for val in embedding:
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                raise ValueError("Embedding values must be numeric.")
        return [float(val) for val in embedding]

    @staticmethod
    def _sanitize_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure metadata values are ChromaDB-compatible primitives."""
        sanitized: Dict[str, Any] = {}
        for key, value in metadata.items():
            if isinstance(value, (str, int, float, bool)):
                sanitized[str(key)] = value
            elif value is not None:
                sanitized[str(key)] = str(value)
        return sanitized

    def add_chunks(
        self,
        chunks: List[Dict[str, Any]],
        embeddings: List[List[float]],
    ) -> None:
        """Store document chunks and their embeddings in ChromaDB.

        Args:
            chunks: List of chunk dicts containing `chunk_id`, `text`, and `metadata`.
            embeddings: Corresponding list of embedding vectors.

        Raises:
            ValueError: On empty inputs, mismatched counts, missing fields,
                or invalid embeddings.
        """
        if not isinstance(chunks, list) or len(chunks) == 0:
            raise ValueError("chunks must be a non-empty list.")
        if not isinstance(embeddings, list) or len(embeddings) == 0:
            raise ValueError("embeddings must be a non-empty list.")
        if len(chunks) != len(embeddings):
            raise ValueError(
                f"Mismatched counts: {len(chunks)} chunks vs {len(embeddings)} embeddings."
            )

        ids: List[str] = []
        documents: List[str] = []
        metadatas: List[Dict[str, Any]] = []
        validated_embeddings: List[List[float]] = []

        for chunk, embedding in zip(chunks, embeddings):
            if not isinstance(chunk, dict):
                raise ValueError("Each chunk must be a dictionary.")
            if "chunk_id" not in chunk:
                raise ValueError("Chunk is missing required field: 'chunk_id'.")
            text = chunk.get("text")
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Chunk 'text' must be a non-empty string.")

            raw_meta = chunk.get("metadata") or {}
            if not isinstance(raw_meta, dict):
                raise ValueError("Chunk 'metadata' must be a dictionary.")

            doc_id = str(
                raw_meta.get("document_id")
                or raw_meta.get("filename")
                or "default_doc"
            )
            chunk_id = chunk["chunk_id"]
            unique_id = f"{doc_id}_chunk_{chunk_id}"

            meta = self._sanitize_metadata(raw_meta)
            meta["document_id"] = doc_id
            meta["chunk_id"] = int(chunk_id) if isinstance(chunk_id, int) else str(chunk_id)

            ids.append(unique_id)
            documents.append(text)
            metadatas.append(meta)
            validated_embeddings.append(self._validate_embedding(embedding))

        collection = self._get_collection()
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=validated_embeddings,
            metadatas=metadatas,
        )

    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """Perform semantic similarity search against the collection.

        Args:
            query_embedding: Query vector as a list of floats.
            top_k: Maximum number of results to return (must be > 0).

        Returns:
            List of result dicts with `id`, `text`, `metadata`, and `distance`.
        """
        validated_query = self._validate_embedding(query_embedding)
        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k <= 0:
            raise ValueError("top_k must be a positive integer.")

        count = self.get_collection_count()
        if count == 0:
            return []

        collection = self._get_collection()
        n_results = min(top_k, count)

        raw = collection.query(
            query_embeddings=[validated_query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        ids = raw.get("ids", [[]])[0]
        documents = raw.get("documents", [[]])[0]
        metadatas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        results: List[Dict[str, Any]] = []
        for item_id, doc, meta, dist in zip(ids, documents, metadatas, distances):
            results.append(
                {
                    "id": item_id,
                    "text": doc,
                    "metadata": meta,
                    "distance": float(dist),
                }
            )
        return results

    def delete_document(self, document_id: str) -> None:
        """Delete all chunks belonging to a specific document_id."""
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("document_id must be a non-empty string.")

        collection = self._get_collection()
        collection.delete(where={"document_id": document_id})

    def get_collection_count(self) -> int:
        """Return the total number of stored chunks in the collection."""
        collection = self._get_collection()
        return int(collection.count())

    def close(self) -> None:
        """Release ChromaDB client and system resources."""
        if self._client is not None:
            system = getattr(self._client, "_system", None)
            if system is not None and hasattr(system, "stop"):
                try:
                    system.stop()
                except Exception:
                    pass
            try:
                from chromadb.api.client import SharedSystemClient

                SharedSystemClient.clear_system_cache()
            except Exception:
                pass
        self._collection = None
        self._client = None
        gc.collect()
