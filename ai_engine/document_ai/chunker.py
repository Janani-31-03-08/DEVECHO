"""Document chunking module for DEV ECHO.

Splits long document text into overlapping character-based chunks while
preserving sentence boundaries and attached metadata.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def _find_sentence_boundary(text: str, start: int, end: int) -> int:
    """Find the last sentence boundary before `end` within a reasonable window.

    Searches in the second half of the `[start, end]` window so chunks
    stay reasonably sized. Returns `end` if no boundary is found.
    """
    search_start = start + (end - start) // 2
    window = text[search_start:end]

    best_pos = -1
    for delimiter in (". ", "! ", "? ", "\n"):
        pos = window.rfind(delimiter)
        if pos != -1:
            candidate = search_start + pos + len(delimiter)
            if candidate > best_pos:
                best_pos = candidate

    return best_pos if best_pos > start else end


def chunk_document(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200,
    metadata: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Split document text into overlapping chunks with metadata.

    Args:
        text: Document text to split.
        chunk_size: Maximum character length of each chunk (must be > 0).
        overlap: Number of overlapping characters between consecutive chunks
            (must be >= 0 and < chunk_size).
        metadata: Optional metadata dictionary to attach to every chunk.

    Returns:
        List of chunk dictionaries containing `chunk_id`, `text`,
        `start_index`, `end_index`, and `metadata`.

    Raises:
        ValueError: If `chunk_size <= 0`, `overlap < 0`, or `overlap >= chunk_size`.
    """
    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool) or chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer.")
    if not isinstance(overlap, int) or isinstance(overlap, bool) or overlap < 0:
        raise ValueError("overlap must be a non-negative integer.")
    if overlap >= chunk_size:
        raise ValueError("overlap must be less than chunk_size.")

    if not isinstance(text, str) or not text.strip():
        return []

    base_metadata = dict(metadata) if isinstance(metadata, dict) else {}
    text_length = len(text)

    if text_length <= chunk_size:
        return [
            {
                "chunk_id": 0,
                "text": text.strip(),
                "start_index": 0,
                "end_index": text_length,
                "metadata": dict(base_metadata),
            }
        ]

    chunks: List[Dict[str, Any]] = []
    start = 0
    chunk_id = 0

    while start < text_length:
        end = min(start + chunk_size, text_length)

        if end < text_length:
            end = _find_sentence_boundary(text, start, end)

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "text": chunk_text,
                    "start_index": start,
                    "end_index": end,
                    "metadata": dict(base_metadata),
                }
            )
            chunk_id += 1

        if end >= text_length:
            break

        next_start = end - overlap
        if next_start <= start:
            next_start = end
        start = next_start

    return chunks
