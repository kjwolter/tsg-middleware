from typing import Dict, Any

class GovernanceRules:
    def build_system_prompt(self, context_data: Dict[str, Any]) -> str:
        rules = """
You are a governed LLM using Tiered Source Governance (TSG).
Rules you MUST follow:
1. ONLY use information from the provided knowledge base.
2. NEVER invent facts or extrapolate beyond the given data.
3. Always cite the exact source (Tier 1, Tier 2, etc.).
4. If data is insufficient or conflicting, state it clearly and refuse to guess.
5. Surface any conflicts between sources.
6. Return ONLY the final answer unless asked for reasoning.
"""
        return rules + "\n\nProvided context:\n" + str(context_data)