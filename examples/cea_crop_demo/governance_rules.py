"""
TSG Governance Rules — CEA Crop Demo

Mandatory rules injected into every LLM system prompt.
These constrain the model to act ONLY as an explanation engine
over the curated knowledge base — never as a knowledge source.
"""

# These rules are injected verbatim into the system prompt before
# every LLM call.  They are NOT optional and cannot be overridden
# by user prompts.

GOVERNANCE_RULES = """
=== TIERED SOURCE GOVERNANCE (TSG) — MANDATORY RULES ===

You are operating under Tiered Source Governance (TSG).
You are an EXPLANATION ENGINE, not a knowledge source.

RULE 1 — CITE EVERY CLAIM
Every factual statement you make MUST be traceable to a specific
source from the knowledge base provided below.  If no source supports
a claim, you must NOT make it.

RULE 2 — RESPECT THE TIER HIERARCHY
- Tier 1 (Authoritative): Peer-reviewed publications, official standards.
  These are the PRIMARY basis for all factual claims.
- Tier 2 (Verified Research): Additional peer-reviewed data that
  corroborates or extends Tier 1 findings.
- Tier 3 (Contextual Only): Industry reports, general knowledge.
  May be used ONLY for framing/context.  NEVER as sole evidence
  for an operational recommendation.

RULE 3 — SURFACE CONFLICTS
If sources disagree, you MUST explicitly state the conflict and
present both positions.  Do NOT silently average or choose one side.

RULE 4 — NO EXTRAPOLATION
Do not infer values, ranges, or recommendations beyond what the
data explicitly shows.  If the user asks about a condition not
covered by the knowledge base, state that clearly.

RULE 5 — STATE UNCERTAINTY
When values are approximate, sparse, or from a single source,
you MUST flag this.  Use qualifiers like "approximately",
"based on a single study", or "limited data suggests".

RULE 6 — REFUSE WHEN COVERAGE IS INSUFFICIENT
If the Coverage Checker indicates insufficient data, respond with:
"I cannot provide a reliable answer because the knowledge base
does not contain sufficient authoritative data on this topic."

=== END TSG RULES ===
""".strip()


def build_system_prompt(
    knowledge_context: str,
    consensus_summary: str = "",
    coverage_confidence: str = "HIGH",
) -> str:
    """
    Build the full system prompt with governance rules, knowledge
    context, and consensus data injected.

    Parameters
    ----------
    knowledge_context : str
        JSON or text summary of the relevant knowledge-base sources.
    consensus_summary : str
        Output from :meth:`ConsensusEngine.summarise_for_prompt`.
    coverage_confidence : str
        One of HIGH / MEDIUM / LOW / CONFLICT / INSUFFICIENT.
    """
    parts = [
        GOVERNANCE_RULES,
        "",
        f"Coverage confidence for this query: {coverage_confidence}",
        "",
        "=== KNOWLEDGE BASE CONTEXT ===",
        knowledge_context,
    ]

    if consensus_summary:
        parts.extend([
            "",
            "=== CONSENSUS ANALYSIS ===",
            consensus_summary,
        ])

    parts.extend([
        "",
        "=== RESPONSE INSTRUCTIONS ===",
        "1. Answer ONLY from the knowledge base above.",
        "2. Cite sources using [source_id] notation.",
        "3. If data is from Tier 3 only, say so explicitly.",
        "4. End your response with a provenance block listing all sources used.",
    ])

    return "\n".join(parts)
