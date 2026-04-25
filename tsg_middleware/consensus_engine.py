from typing import Dict, Any

class ConsensusEngine:
    def process_response(self, llm_response: str, coverage: Dict[str, Any]) -> Dict[str, Any]:
        """
        Adds confidence tag and basic provenance
        """
        # Simple confidence mapping
        if coverage["score"] >= 0.9:
            confidence = "HIGH"
        elif coverage["score"] >= 0.75:
            confidence = "MEDIUM"
        else:
            confidence = "LOW"

        return {
            "content": llm_response.strip(),
            "confidence": confidence,
            "coverage_score": coverage["score"],
            "sources_used": ["Tier1_KB", "Tier2_KB"],  # populated by real implementation
            "reasoning": f"Coverage score: {coverage['score']}"
        }