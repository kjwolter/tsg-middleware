"""
TSG Wrapper — CEA Crop Demo

The main orchestration layer.  For every user query it:

1. Runs the Coverage Checker
2. Loads relevant sources from the Tiered Knowledge Base
3. Computes consensus via the Consensus Engine
4. Injects governance rules into the system prompt
5. Calls the LLM (or produces a governed summary without an LLM)
6. Writes an immutable audit record

This demo can run in two modes:
  - "local" : generates a structured, governed response WITHOUT
    calling any LLM — useful for demonstrating the middleware
    pipeline itself.
  - "ollama" / "anthropic" / "azure_openai" : calls a real LLM
    with the governed prompt (requires API credentials).
"""

from __future__ import annotations
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Optional

from coverage_checker import CoverageChecker, CoverageResult
from consensus_engine import ConsensusEngine
from governance_rules import GOVERNANCE_RULES, build_system_prompt
from audit_logger import AuditLogger


class TSGWrapper:
    """
    Tiered Source Governance wrapper.

    Parameters
    ----------
    knowledge_base_path : str
        Path to the tiered knowledge base directory.
    audit_db_path : str
        Path to the SQLite audit database.
    llm_provider : str
        ``"local"`` for no-LLM demo; or a real provider name.
    """

    def __init__(
        self,
        knowledge_base_path: str = "./knowledge_base",
        audit_db_path: str = "tsg_audit.db",
        llm_provider: str = "local",
    ):
        self.kb_path = Path(knowledge_base_path)
        self.coverage = CoverageChecker(self.kb_path)
        self.consensus = ConsensusEngine()
        self.audit = AuditLogger(audit_db_path)
        self.llm_provider = llm_provider

        # Pre-compute the governance hash for audit immutability
        self._gov_hash = hashlib.sha256(
            GOVERNANCE_RULES.encode()
        ).hexdigest()[:16]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(
        self,
        user_prompt: str,
        target_variable: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run the full TSG pipeline for a user query.

        Returns a dict with keys:
          content        – the governed response text
          confidence     – HIGH / MEDIUM / LOW / CONFLICT / INSUFFICIENT
          sources_used   – list of source IDs
          conflicts      – list of conflict descriptions
          audit_id       – immutable audit record ID
          coverage       – full CoverageResult (as dict)
        """
        # Step 1 — Coverage check
        cov: CoverageResult = self.coverage.check(user_prompt)

        if not cov.has_coverage:
            response = self._refuse(cov)
            audit_id = self.audit.log(
                user_query=user_prompt,
                coverage_score=cov.coverage_score,
                confidence_tag=cov.confidence_tag,
                sources_used=cov.matched_sources,
                llm_provider=self.llm_provider,
                llm_response=response["content"],
                governance_hash=self._gov_hash,
            )
            response["audit_id"] = audit_id
            return response

        # Step 2 — Retrieve relevant sources
        sources = self.coverage.get_relevant_sources(user_prompt)

        # Step 3 — Consensus
        consensus_summary = ""
        consensus_value = None
        conflicts = []
        if target_variable:
            cr = self.consensus.compute(sources, target_variable)
            consensus_summary = self.consensus.summarise_for_prompt(
                sources, target_variable
            )
            consensus_value = cr.consensus_value
            conflicts = cr.conflicts

        # Step 4 — Build governed prompt
        knowledge_context = self._format_sources(sources)
        system_prompt = build_system_prompt(
            knowledge_context=knowledge_context,
            consensus_summary=consensus_summary,
            coverage_confidence=cov.confidence_tag,
        )

        # Step 5 — Generate
        if self.llm_provider == "local":
            content = self._local_generate(
                user_prompt, sources, cov, consensus_summary
            )
        else:
            content = self._llm_generate(system_prompt, user_prompt)

        # Step 6 — Audit
        audit_id = self.audit.log(
            user_query=user_prompt,
            coverage_score=cov.coverage_score,
            confidence_tag=cov.confidence_tag,
            sources_used=cov.matched_sources,
            conflicts=conflicts,
            consensus_value=consensus_value,
            governance_hash=self._gov_hash,
            llm_provider=self.llm_provider,
            llm_response=content,
        )

        return {
            "content": content,
            "confidence": cov.confidence_tag,
            "sources_used": cov.matched_sources,
            "conflicts": conflicts,
            "audit_id": audit_id,
            "coverage": {
                "score": cov.coverage_score,
                "tier1_hits": cov.tier1_hits,
                "tier2_hits": cov.tier2_hits,
                "tier3_hits": cov.tier3_hits,
                "matched_topics": list(set(cov.matched_topics)),
            },
            "system_prompt_used": system_prompt,
        }

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _refuse(self, cov: CoverageResult) -> Dict[str, Any]:
        return {
            "content": (
                "TSG REFUSAL — I cannot provide a reliable answer.\n\n"
                f"Reason: {cov.reason}\n\n"
                f"Coverage score: {cov.coverage_score:.2f}\n"
                f"Tier 1 hits: {cov.tier1_hits}\n"
                f"Tier 2 hits: {cov.tier2_hits}\n"
                f"Tier 3 hits: {cov.tier3_hits}\n\n"
                "To resolve this, add authoritative (Tier 1) sources "
                "covering the requested topic to the knowledge base."
            ),
            "confidence": "INSUFFICIENT",
            "sources_used": cov.matched_sources,
            "conflicts": [],
            "coverage": {
                "score": cov.coverage_score,
                "tier1_hits": cov.tier1_hits,
                "tier2_hits": cov.tier2_hits,
                "tier3_hits": cov.tier3_hits,
            },
        }

    def _format_sources(self, sources: list) -> str:
        """Serialise sources into a prompt-friendly text block."""
        blocks = []
        for src in sources:
            tier = src.get("tier", "?")
            sid = src.get("source_id", "unknown")
            cite = src.get("citation", "")
            block = [f"[{sid}] (Tier {tier}) — {cite}"]

            for dp in src.get("data_points", []):
                block.append(
                    f"  • {dp.get('treatment', '?')}: "
                    f"{dp.get('variable_y', '?')} = "
                    f"{dp.get('value', '?')} {dp.get('unit', '')}"
                )

            findings = src.get("key_findings", [])
            if findings:
                block.append("  Key findings:")
                for f in findings:
                    block.append(f"    – {f}")

            notes = src.get("contextual_notes", [])
            if notes:
                block.append("  Context notes:")
                for n in notes:
                    block.append(f"    – {n}")

            blocks.append("\n".join(block))
        return "\n\n".join(blocks)

    def _local_generate(
        self,
        user_prompt: str,
        sources: list,
        cov: CoverageResult,
        consensus_summary: str,
    ) -> str:
        """
        Produce a governed response WITHOUT calling an LLM.

        This is the demo mode — it constructs a structured answer
        directly from the knowledge base, proving the middleware
        pipeline works end-to-end.
        """
        lines = [
            f"=== TSG Governed Response ===",
            f"Query: {user_prompt}",
            f"Confidence: {cov.confidence_tag}",
            f"Coverage score: {cov.coverage_score:.2f}",
            "",
            "--- Data from Knowledge Base ---",
        ]

        for src in sources:
            sid = src.get("source_id")
            cite = src.get("citation", "")
            tier = src.get("tier")
            lines.append(f"\n[{sid}] (Tier {tier})")
            lines.append(f"  Citation: {cite}")

            for dp in src.get("data_points", []):
                lines.append(
                    f"  • {dp.get('treatment')}: "
                    f"{dp.get('variable_y')} = "
                    f"{dp.get('value')} {dp.get('unit', '')}"
                )

            for f in src.get("key_findings", []):
                lines.append(f"  Finding: {f}")

        if consensus_summary:
            lines.extend(["", "--- Consensus Analysis ---", consensus_summary])

        lines.extend([
            "",
            "--- Provenance ---",
            f"Sources used: {', '.join(cov.matched_sources)}",
            f"Governance rules hash: {self._gov_hash}",
            f"TSG version: demo-1.0",
        ])

        return "\n".join(lines)

    def _llm_generate(self, system_prompt: str, user_prompt: str) -> str:
        """
        Call a real LLM with the governed system prompt.

        In this demo skeleton, we raise NotImplementedError.
        In production, wire this to your preferred LLM provider
        (see tsg_middleware/providers/ in the main repo).
        """
        raise NotImplementedError(
            f"LLM provider '{self.llm_provider}' is not configured "
            f"in this demo.  Use llm_provider='local' for the demo, "
            f"or implement the provider adapter."
        )
