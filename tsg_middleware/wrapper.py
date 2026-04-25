from typing import Dict, Any, Optional
import json
from datetime import datetime

from .coverage_checker import CoverageChecker
from .consensus_engine import ConsensusEngine
from .governance_rules import GovernanceRules
from .audit_logger import AuditLogger
from .providers import get_llm_provider


class TSGWrapper:
    def __init__(
        self,
        llm_provider: str = "azure_openai",
        knowledge_base_path: str = "./knowledge_base",
        audit_db_path: str = "tsg_audit.db",
        **kwargs
    ):
        self.knowledge_base_path = knowledge_base_path
        self.coverage_checker = CoverageChecker(knowledge_base_path)
        self.consensus_engine = ConsensusEngine()
        self.governance_rules = GovernanceRules()
        self.audit_logger = AuditLogger(audit_db_path)
        self.llm_provider = get_llm_provider(llm_provider, **kwargs)

    def generate(self, user_prompt: str, context_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Main entry point: Governed LLM generation
        """
        start_time = datetime.utcnow()

        # Step 1: Coverage check
        coverage = self.coverage_checker.check_coverage(context_data or {})
        if not coverage["sufficient"]:
            return {
                "content": "Insufficient trusted data in knowledge base to answer reliably.",
                "confidence": "LOW",
                "sources_used": [],
                "coverage_score": coverage["score"],
                "reason": "coverage_failed"
            }

        # Step 2: Load governance rules + context
        system_prompt = self.governance_rules.build_system_prompt(context_data)

        # Step 3: Call LLM
        llm_response = self.llm_provider.generate(system_prompt, user_prompt)

        # Step 4: Post-process with consensus & tagging
        processed = self.consensus_engine.process_response(llm_response, coverage)

        # Step 5: Audit log
        self.audit_logger.log(
            prompt=user_prompt,
            response=processed["content"],
            coverage_score=coverage["score"],
            confidence=processed["confidence"],
            sources=processed.get("sources_used", []),
            timestamp=start_time
        )

        return processed