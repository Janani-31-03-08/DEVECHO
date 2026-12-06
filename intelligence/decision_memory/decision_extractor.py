"""Structured technical decision extraction module for DEV ECHO."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from ai_engine.generation.gemini_client import GeminiClient


class DecisionExtractor:
    """Extracts structured technical decisions from engineering documents."""

    def __init__(self, gemini_client: GeminiClient) -> None:
        """Initialize DecisionExtractor with an injected GeminiClient."""
        self.gemini_client = gemini_client

    @staticmethod
    def _build_prompt(text: str) -> str:
        """Build a prompt instructing Gemini to extract decisions as JSON."""
        return (
            "You are DEV ECHO's technical decision extractor.\n"
            "Extract all technical decisions explicitly stated in the document below.\n"
            "Rules:\n"
            "- Only extract facts directly supported by the text.\n"
            "- Never invent missing information.\n"
            "- If a string field is missing, use null. If a list field is missing, use [].\n"
            "- Return ONLY a valid JSON array of objects with these exact keys:\n"
            '  "decision_title", "chosen_technology", "alternatives_considered", '
            '"reason_for_selection", "trade_offs", "decision_date", "related_project".\n'
            "- If no technical decisions are present, return [].\n\n"
            f"Document:\n{text}\n"
        )

    @staticmethod
    def _parse_json_response(raw_response: str) -> List[Dict[str, Any]]:
        """Safely parse a JSON array from Gemini's response."""
        cleaned = raw_response.strip()
        fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
        if fenced:
            cleaned = fenced.group(1).strip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed JSON from Gemini: {exc}") from exc

        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        raise ValueError("Expected a JSON array of decision objects.")

    @staticmethod
    def _normalize_decision(
        raw: Dict[str, Any],
        decision_id: str,
        document_id: str,
        filename: str,
        page_number: Optional[int],
    ) -> Dict[str, Any]:
        """Normalize a raw extracted decision dictionary to the standard schema."""
        alternatives = raw.get("alternatives_considered")
        trade_offs = raw.get("trade_offs")

        return {
            "decision_id": decision_id,
            "decision_title": raw.get("decision_title") or None,
            "chosen_technology": raw.get("chosen_technology") or None,
            "alternatives_considered": (
                [str(x) for x in alternatives if x]
                if isinstance(alternatives, list)
                else []
            ),
            "reason_for_selection": raw.get("reason_for_selection") or None,
            "trade_offs": (
                [str(x) for x in trade_offs if x]
                if isinstance(trade_offs, list)
                else []
            ),
            "decision_date": raw.get("decision_date") or None,
            "related_project": raw.get("related_project") or None,
            "source": {
                "document_id": document_id,
                "filename": filename,
                "page_number": page_number,
            },
        }

    def extract_decisions(
        self,
        text: str,
        document_id: str = "unknown_doc",
        filename: str = "unknown",
        page_number: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Extract structured technical decisions from document text.

        Args:
            text: Document text to analyze.
            document_id: Identifier of the source document.
            filename: Name of the source file.
            page_number: Optional 1-based page number.

        Returns:
            List of normalized decision dictionaries.

        Raises:
            ValueError: If `text` is invalid or Gemini returns malformed JSON.
            RuntimeError: If the Gemini API call fails.
        """
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string.")

        prompt = self._build_prompt(text)
        try:
            raw_response = self.gemini_client.generate_content(prompt)
        except Exception as exc:
            raise RuntimeError(f"Gemini API error during decision extraction: {exc}") from exc

        raw_decisions = self._parse_json_response(raw_response)

        decisions: List[Dict[str, Any]] = []
        for idx, item in enumerate(raw_decisions, start=1):
            decision_id = f"{document_id}_decision_{idx}"
            decisions.append(
                self._normalize_decision(
                    raw=item,
                    decision_id=decision_id,
                    document_id=document_id,
                    filename=filename,
                    page_number=page_number,
                )
            )
        return decisions

    @classmethod
    def extract_decisions_offline(
        cls,
        text: str,
        document_id: str = "unknown_doc",
        filename: str = "unknown",
        page_number: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Deterministically extract explicit technical decisions without any LLM call."""
        if not isinstance(text, str) or not text.strip():
            return []

        explicit_header_pattern = re.compile(
            r"(?:\bADR[-_\s]?\d+\b|\bDecision:\s*\S+)",
            re.IGNORECASE,
        )
        choice_pattern = re.compile(
            r"\b(decided to use|chose|chosen|selected|adopted)\b",
            re.IGNORECASE,
        )
        rationale_pattern = re.compile(
            r"\b(because|due to|over|instead of|for)\b",
            re.IGNORECASE,
        )
        sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
        decisions: List[Dict[str, Any]] = []
        seen_titles: set[str] = set()

        for sentence in sentences:
            cleaned = sentence.strip(" -•\t\r\n")
            if len(cleaned) < 15:
                continue
            if "|" in cleaned or "→" in cleaned or "->" in cleaned:
                continue
            has_header = bool(explicit_header_pattern.search(cleaned))
            has_choice_with_rationale = bool(
                choice_pattern.search(cleaned) and rationale_pattern.search(cleaned)
            )
            if not (has_header or has_choice_with_rationale):
                continue
            title = cleaned[:120]
            norm = title.lower()
            if norm in seen_titles:
                continue
            seen_titles.add(norm)

            idx = len(decisions) + 1
            chosen_match = re.search(
                r"(?:selected|chose|chosen|adopted|decided to use|Decision:\s*Use)\s+([A-Za-z0-9_.-]+)",
                cleaned,
                re.IGNORECASE,
            )
            alt_match = re.search(
                r"(?:over|instead of)\s+([A-Za-z0-9_.-]+)",
                cleaned,
                re.IGNORECASE,
            )
            reason_match = re.search(
                r"(?:because|due to)\s+(.+)",
                cleaned,
                re.IGNORECASE,
            )

            chosen_tech = chosen_match.group(1).rstrip(".,;:") if chosen_match else None
            alternatives = [alt_match.group(1).rstrip(".,;:")] if alt_match else []
            reason = reason_match.group(1).strip().rstrip(".") if reason_match else cleaned

            decisions.append(
                cls._normalize_decision(
                    raw={
                        "decision_title": title,
                        "chosen_technology": chosen_tech,
                        "alternatives_considered": alternatives,
                        "reason_for_selection": reason,
                        "trade_offs": [],
                        "decision_date": None,
                        "related_project": None,
                    },
                    decision_id=f"{document_id}_decision_{idx}",
                    document_id=document_id,
                    filename=filename,
                    page_number=page_number,
                )
            )
        return decisions
