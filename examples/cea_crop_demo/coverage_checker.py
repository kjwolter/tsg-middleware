"""
TSG Coverage Checker — CEA Crop Demo

Pre-generation check: determines whether the tiered knowledge base
contains sufficient data to answer a user query.  If coverage is
insufficient the system REFUSES to generate rather than hallucinate.
"""

from __future__ import annotations
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any


@dataclass
class CoverageResult:
    """Result of a coverage check against the knowledge base."""
    has_coverage: bool
    tier1_hits: int = 0
    tier2_hits: int = 0
    tier3_hits: int = 0
    matched_sources: list = field(default_factory=list)
    matched_topics: list = field(default_factory=list)
    coverage_score: float = 0.0
    reason: str = ""

    @property
    def confidence_tag(self) -> str:
        if self.tier1_hits >= 2:
            return "HIGH"
        if self.tier1_hits >= 1 and self.tier2_hits >= 1:
            return "MEDIUM"
        if self.tier1_hits >= 1 or self.tier2_hits >= 2:
            return "LOW"
        return "INSUFFICIENT"


class CoverageChecker:
    """
    Scans the tiered knowledge base for topic overlap with a query.

    The checker operates on simple keyword matching against the
    ``topics`` arrays in each knowledge-base JSON file.  In production
    this would be replaced by an embedding-based retriever, but the
    deterministic keyword approach is deliberate: it keeps the demo
    fully reproducible and avoids any dependency on an embedding model.
    """

    # Minimum thresholds for generation to proceed
    MIN_TIER1_HITS = 1
    MIN_COVERAGE_SCORE = 0.3

    def __init__(self, knowledge_base_path: str | Path):
        self.kb_path = Path(knowledge_base_path)
        self._sources: List[Dict[str, Any]] = []
        self._load_sources()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_sources(self) -> None:
        """Walk the knowledge base directory and load every JSON file."""
        for tier_dir in sorted(self.kb_path.iterdir()):
            if not tier_dir.is_dir():
                continue
            for fp in sorted(tier_dir.glob("*.json")):
                try:
                    with open(fp, "r") as fh:
                        data = json.load(fh)
                    data["_filepath"] = str(fp)
                    self._sources.append(data)
                except (json.JSONDecodeError, KeyError):
                    continue

    @staticmethod
    def _extract_keywords(query: str) -> set[str]:
        """Tokenise a query into lowercase keywords, dropping stop words."""
        stop = {"the", "a", "an", "is", "of", "on", "in", "for", "and",
                "to", "with", "what", "how", "does", "do", "which", "are",
                "best", "should", "can", "my", "this", "that", "be"}
        return {w for w in query.lower().split() if w not in stop and len(w) > 2}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check(self, query: str) -> CoverageResult:
        """
        Check whether the knowledge base covers *query*.

        Returns a :class:`CoverageResult` summarising how many
        tier-1 / tier-2 / tier-3 sources matched and whether the
        coverage threshold is met.
        """
        keywords = self._extract_keywords(query)
        if not keywords:
            return CoverageResult(
                has_coverage=False,
                reason="Query produced no searchable keywords."
            )

        result = CoverageResult(has_coverage=False)

        for src in self._sources:
            topics = {t.lower() for t in src.get("topics", [])}
            # Also search key_findings text for keyword overlap
            findings_text = " ".join(src.get("key_findings", [])).lower()
            notes_text = " ".join(src.get("contextual_notes", [])).lower()
            searchable = topics | set(findings_text.split()) | set(notes_text.split())

            overlap = keywords & searchable
            if not overlap:
                # Also try partial matching (keyword is substring of topic)
                for kw in keywords:
                    for topic in topics:
                        if kw in topic:
                            overlap.add(kw)

            if overlap:
                tier = src.get("tier", 3)
                if tier == 1:
                    result.tier1_hits += 1
                elif tier == 2:
                    result.tier2_hits += 1
                else:
                    result.tier3_hits += 1
                result.matched_sources.append(src.get("source_id", "unknown"))
                result.matched_topics.extend(list(overlap))

        total_hits = result.tier1_hits + result.tier2_hits + result.tier3_hits
        if total_hits > 0:
            # Weight tier 1 heavily, tier 3 lightly
            # Normalise by total possible sources, not keyword count
            max_possible = len(self._sources) if self._sources else 1
            result.coverage_score = (
                result.tier1_hits * 0.5
                + result.tier2_hits * 0.3
                + result.tier3_hits * 0.1
            ) / max_possible

        result.has_coverage = (
            result.tier1_hits >= self.MIN_TIER1_HITS
            and result.coverage_score >= self.MIN_COVERAGE_SCORE
        )

        if not result.has_coverage:
            if result.tier1_hits == 0:
                result.reason = (
                    "No Tier 1 (authoritative) sources matched. "
                    "TSG requires at least one authoritative source to generate."
                )
            else:
                result.reason = (
                    f"Coverage score {result.coverage_score:.2f} "
                    f"below minimum threshold {self.MIN_COVERAGE_SCORE}."
                )

        return result

    def get_relevant_sources(self, query: str) -> List[Dict[str, Any]]:
        """Return the full source dicts that match *query*."""
        keywords = self._extract_keywords(query)
        relevant = []
        for src in self._sources:
            topics = {t.lower() for t in src.get("topics", [])}
            for kw in keywords:
                if kw in topics or any(kw in t for t in topics):
                    relevant.append(src)
                    break
        return relevant
