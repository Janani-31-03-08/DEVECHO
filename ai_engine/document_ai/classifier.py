"""Rule-based document classification module for DEV ECHO.

Classifies engineering documents into predefined categories using
keyword-based scoring without external AI APIs.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

UNCATEGORIZED = "Uncategorized"
MIN_CONFIDENCE = 0.35

CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Bug Report": [
        "bug",
        "error",
        "exception",
        "traceback",
        "stack trace",
        "crash",
        "failure",
        "reproduce",
        "steps to reproduce",
        "expected behavior",
        "actual behavior",
        "issue",
    ],
    "Solution / Fix": [
        "fix",
        "fixed",
        "resolved",
        "resolution",
        "workaround",
        "patch",
        "hotfix",
        "root cause",
        "mitigation",
        "remediation",
        "pull request",
    ],
    "Technical Decision": [
        "adr",
        "decision",
        "trade-off",
        "tradeoff",
        "alternatives considered",
        "pros and cons",
        "rationale",
        "chosen",
        "rejected",
        "consequences",
    ],
    "Architecture / Design": [
        "architecture",
        "design",
        "system design",
        "component",
        "diagram",
        "microservice",
        "data flow",
        "scalability",
        "schema",
        "interface",
        "module",
    ],
    "Project Documentation": [
        "readme",
        "overview",
        "getting started",
        "setup",
        "installation",
        "usage",
        "guide",
        "documentation",
        "onboarding",
        "how to",
        "configuration",
    ],
    "Dependencies / Versions": [
        "dependency",
        "dependencies",
        "version",
        "upgrade",
        "downgrade",
        "requirements",
        "package",
        "pip",
        "npm",
        "compatibility",
        "deprecated",
        "changelog",
    ],
}


def _empty_scores() -> Dict[str, int]:
    """Return a zero-initialized score dictionary for all categories."""
    return {category: 0 for category in CATEGORY_KEYWORDS}


def _match_keywords(text_lower: str, keywords: List[str]) -> List[str]:
    """Return keywords from the list that appear as whole words/phrases."""
    matched: List[str] = []
    for keyword in keywords:
        pattern = rf"\b{re.escape(keyword)}\b"
        if re.search(pattern, text_lower):
            matched.append(keyword)
    return matched


def classify_document(text: str) -> Dict[str, Any]:
    """Classify document text into one of six engineering categories.

    Args:
        text: Document text to classify.

    Returns:
        Dictionary with:
            - category (str): Best matching category or "Uncategorized".
            - confidence (float): Confidence score between 0.0 and 1.0.
            - matched_keywords (list[str]): Keywords matched for the winning category.
            - all_scores (dict[str, int]): Keyword match counts per category.
    """
    all_scores = _empty_scores()

    if not isinstance(text, str) or not text.strip():
        return {
            "category": UNCATEGORIZED,
            "confidence": 0.0,
            "matched_keywords": [],
            "all_scores": all_scores,
        }

    text_lower = text.lower()
    matched_by_category: Dict[str, List[str]] = {}

    for category, keywords in CATEGORY_KEYWORDS.items():
        matched = _match_keywords(text_lower, keywords)
        matched_by_category[category] = matched
        all_scores[category] = len(matched)

    total_score = sum(all_scores.values())
    if total_score == 0:
        return {
            "category": UNCATEGORIZED,
            "confidence": 0.0,
            "matched_keywords": [],
            "all_scores": all_scores,
        }

    max_score = max(all_scores.values())
    top_categories = [cat for cat, score in all_scores.items() if score == max_score]

    if len(top_categories) > 1:
        return {
            "category": UNCATEGORIZED,
            "confidence": round(max_score / total_score, 4),
            "matched_keywords": [],
            "all_scores": all_scores,
        }

    best_category = top_categories[0]
    confidence = round(max_score / total_score, 4)

    if confidence < MIN_CONFIDENCE:
        return {
            "category": UNCATEGORIZED,
            "confidence": confidence,
            "matched_keywords": [],
            "all_scores": all_scores,
        }

    return {
        "category": best_category,
        "confidence": confidence,
        "matched_keywords": matched_by_category[best_category],
        "all_scores": all_scores,
    }
