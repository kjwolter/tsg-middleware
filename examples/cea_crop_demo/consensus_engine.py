"""
TSG Consensus Engine — CEA Crop Demo

Calculates consensus values and safe ranges from multiple sources.
Surfaces conflicts explicitly rather than silently averaging them away.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import statistics


@dataclass
class ConsensusResult:
    """Outcome of a consensus calculation across sources."""
    variable: str
    consensus_value: Optional[float] = None
    safe_range: Optional[Dict[str, float]] = None
    source_count: int = 0
    values_by_source: Dict[str, float] = field(default_factory=dict)
    conflicts: List[str] = field(default_factory=list)
    has_conflict: bool = False

    @property
    def confidence_tag(self) -> str:
        if self.has_conflict:
            return "CONFLICT"
        if self.source_count >= 2:
            return "HIGH"
        if self.source_count == 1:
            return "MEDIUM"
        return "LOW"


class ConsensusEngine:
    """
    Aggregates data points from multiple tiered sources and computes
    consensus values.  When sources disagree beyond a threshold the
    engine flags a CONFLICT rather than hiding the disagreement.
    """

    # If two values differ by more than this fraction of the mean → conflict
    CONFLICT_THRESHOLD = 0.25

    def compute(
        self,
        sources: List[Dict[str, Any]],
        target_variable: str,
    ) -> ConsensusResult:
        """
        Compute consensus for *target_variable* across *sources*.

        Parameters
        ----------
        sources : list of knowledge-base source dicts
        target_variable : the ``variable_y`` to aggregate on
        """
        result = ConsensusResult(variable=target_variable)
        all_values: Dict[str, List[float]] = {}  # treatment -> values

        for src in sources:
            source_id = src.get("source_id", "unknown")
            tier = src.get("tier", 3)

            for dp in src.get("data_points", []):
                if dp.get("variable_y") != target_variable:
                    continue

                treatment = dp.get("treatment", "unknown")
                val = dp.get("value")
                if val is None:
                    continue

                key = f"{source_id}::{treatment}"
                result.values_by_source[key] = val
                all_values.setdefault(treatment, []).append(val)
                result.source_count += 1

            # Merge safe_ranges from the source if present
            sr = src.get("safe_ranges", {}).get(target_variable)
            if sr and result.safe_range is None:
                result.safe_range = sr

        # ---- Compute consensus per treatment -------------------------
        for treatment, vals in all_values.items():
            if len(vals) >= 2:
                mean = statistics.mean(vals)
                spread = max(vals) - min(vals)
                if mean > 0 and (spread / mean) > self.CONFLICT_THRESHOLD:
                    result.has_conflict = True
                    result.conflicts.append(
                        f"CONFLICT on '{treatment}': values {vals} "
                        f"differ by {spread/mean:.0%} (threshold "
                        f"{self.CONFLICT_THRESHOLD:.0%})"
                    )

        # Overall consensus = mean of all values (used for summary only)
        flat = [v for vs in all_values.values() for v in vs]
        if flat:
            result.consensus_value = round(statistics.mean(flat), 3)

        return result

    def summarise_for_prompt(
        self,
        sources: List[Dict[str, Any]],
        target_variable: str,
    ) -> str:
        """
        Return a human-readable summary suitable for injection into
        a system prompt.
        """
        cr = self.compute(sources, target_variable)
        lines = [f"## Consensus for: {cr.variable}"]
        lines.append(f"Sources checked: {cr.source_count}")
        lines.append(f"Confidence: {cr.confidence_tag}")

        if cr.safe_range:
            lines.append(
                f"Safe range: {cr.safe_range.get('min')} – "
                f"{cr.safe_range.get('max')} "
                f"(optimal: {cr.safe_range.get('optimal_treatment', 'N/A')})"
            )

        if cr.values_by_source:
            lines.append("Values by source:")
            for k, v in cr.values_by_source.items():
                lines.append(f"  - {k}: {v}")

        if cr.conflicts:
            lines.append("⚠ CONFLICTS DETECTED:")
            for c in cr.conflicts:
                lines.append(f"  - {c}")

        return "\n".join(lines)
