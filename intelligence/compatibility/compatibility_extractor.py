"""Compatibility information extraction module for DEV ECHO."""

from __future__ import annotations

import ipaddress
import json
import re
from typing import Any, Dict, List, Optional

from ai_engine.generation.adaption_client import AdaptionClient


class CompatibilityExtractor:
    """Extracts structured technology compatibility records from documents."""

    def __init__(self, llm_client: AdaptionClient) -> None:
        """Initialize CompatibilityExtractor with an injected AdaptionClient."""
        self.llm_client = llm_client

    @staticmethod
    def _build_prompt(text: str) -> str:
        """Build a prompt instructing the LLM to extract compatibility data as JSON."""
        return (
            "You are DEV ECHO's compatibility intelligence extractor.\n"
            "Extract all technology compatibility information explicitly stated in the document below.\n"
            "Rules:\n"
            "- Only extract facts directly supported by the text.\n"
            "- Never invent version numbers, dependencies, or compatibility constraints.\n"
            "- If a string field is missing, use null. If a list field is missing, use [].\n"
            "- Return ONLY a valid JSON array of objects with these exact keys:\n"
            '  "technology_name", "technology_type", "version", "dependencies", '
            '"compatibility_constraints", "known_issues", "known_fixes", "related_technologies".\n'
            "- If no compatibility information is present, return [].\n\n"
            f"Document:\n{text}\n"
        )

    @staticmethod
    def _parse_json_response(raw_response: str) -> List[Dict[str, Any]]:
        """Safely parse a JSON array from the LLM response."""
        cleaned = raw_response.strip()
        fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, re.DOTALL)
        if fenced:
            cleaned = fenced.group(1).strip()

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Malformed JSON from AdaptionClient: {exc}") from exc

        if isinstance(parsed, dict):
            return [parsed]
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        raise ValueError("Expected a JSON array of compatibility objects.")

    @staticmethod
    def _normalize_list(value: Any) -> List[str]:
        """Normalize a list field to a list of non-empty strings."""
        if not isinstance(value, list):
            return []
        return [str(item) for item in value if item]

    @classmethod
    def _normalize_record(
        cls,
        raw: Dict[str, Any],
        document_id: str,
        filename: str,
        page_number: Optional[int],
    ) -> Dict[str, Any]:
        """Normalize a raw extracted compatibility record."""
        return {
            "technology_name": raw.get("technology_name") or None,
            "technology_type": raw.get("technology_type") or None,
            "version": raw.get("version") or None,
            "dependencies": cls._normalize_list(raw.get("dependencies")),
            "compatibility_constraints": cls._normalize_list(
                raw.get("compatibility_constraints")
            ),
            "known_issues": cls._normalize_list(raw.get("known_issues")),
            "known_fixes": cls._normalize_list(raw.get("known_fixes")),
            "related_technologies": cls._normalize_list(
                raw.get("related_technologies")
            ),
            "source": {
                "document_id": document_id,
                "filename": filename,
                "page_number": page_number,
            },
        }

    def extract_compatibility(
        self,
        text: str,
        document_id: str = "unknown_doc",
        filename: str = "unknown",
        page_number: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Extract structured compatibility records from document text.

        Args:
            text: Document text to analyze.
            document_id: Identifier of the source document.
            filename: Name of the source file.
            page_number: Optional 1-based page number.

        Returns:
            List of normalized compatibility dictionaries.

        Raises:
            ValueError: If `text` is invalid or LLM returns malformed JSON.
            RuntimeError: If the Adaption API call fails.
        """
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string.")

        prompt = self._build_prompt(text)
        try:
            raw_response = self.llm_client.generate_content(prompt)
        except Exception as exc:
            raise RuntimeError(
                f"Adaption API error during compatibility extraction: {exc}"
            ) from exc

        raw_records = self._parse_json_response(raw_response)
        return [
            self._normalize_record(
                raw=item,
                document_id=document_id,
                filename=filename,
                page_number=page_number,
            )
            for item in raw_records
        ]

    @classmethod
    def extract_compatibility_offline(
        cls,
        text: str,
        document_id: str = "unknown_doc",
        filename: str = "unknown",
        page_number: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Deterministically extract explicit technology/version constraints without any LLM call."""
        if not isinstance(text, str) or not text.strip():
            return []

        version_constraint_pattern = re.compile(
            r"\b(React\s+Router|[A-Za-z][A-Za-z0-9_.-]{1,30})\s*(>=|<=|==|!=|>|<)\s*(\d+(?:\.\d+)*)"
            r"|\b(React\s+Router|[A-Za-z][A-Za-z0-9_.-]{1,30})\s+(\d+\.\d+(?:\.\d+)*)\b",
        )
        compat_phrase_pattern = re.compile(
            r"\b(compatible with|incompatible with|requires)\b", re.IGNORECASE
        )
        cli_commands = {
            "ping", "tracert", "traceroute", "ipconfig", "ifconfig",
            "nslookup", "netstat", "curl", "ssh",
        }

        sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
        records: List[Dict[str, Any]] = []
        seen_keys: set[tuple[str, str]] = set()

        for sentence in sentences:
            cleaned = sentence.strip(" -•\t\r\n")
            if len(cleaned) < 10:
                continue

            matches = list(version_constraint_pattern.finditer(cleaned))
            if not matches and not compat_phrase_pattern.search(cleaned):
                continue

            sentence_techs: List[str] = []
            parsed_matches = []
            for m in matches:
                if m.group(1):
                    tech = m.group(1)
                    op = m.group(2)
                    ver = m.group(3)
                    constraint = f"{tech} {op} {ver}"
                    exact_version = ver if op == "==" else None
                else:
                    tech = m.group(4)
                    ver = m.group(5)
                    constraint = cleaned[:160]
                    exact_version = ver

                if tech.lower() in cli_commands:
                    continue

                try:
                    ipaddress.ip_address(ver)
                    continue
                except ValueError:
                    pass

                sentence_techs.append(tech)
                parsed_matches.append((tech, exact_version, constraint))

            for tech, exact_version, constraint in parsed_matches:
                key = (tech.lower(), exact_version or constraint)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                related = [t for t in sentence_techs if t.lower() != tech.lower()]

                records.append(
                    cls._normalize_record(
                        raw={
                            "technology_name": tech,
                            "technology_type": None,
                            "version": exact_version,
                            "dependencies": [],
                            "compatibility_constraints": [constraint],
                            "known_issues": [],
                            "known_fixes": [],
                            "related_technologies": related,
                        },
                        document_id=document_id,
                        filename=filename,
                        page_number=page_number,
                    )
                )
        return records
