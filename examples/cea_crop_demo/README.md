# TSG Middleware Demo — Controlled Environment Agriculture

A working demonstration of [Tiered Source Governance (TSG)](https://github.com/kjwolter/tsg-middleware) applied to controlled environment agriculture (CEA) crop science data.

## What This Demo Shows

TSG prevents LLM hallucinations by forcing the model to act **only as an explanation engine** over a human-curated, tiered knowledge base.  This demo runs the full TSG pipeline end-to-end:

1. **Coverage Checker** — determines whether the knowledge base has enough authoritative data to answer the query
2. **Knowledge Retrieval** — loads relevant sources from the tiered knowledge base (Tier 1 = authoritative, Tier 2 = verified, Tier 3 = contextual only)
3. **Consensus Engine** — computes safe ranges and **explicitly surfaces conflicts** between sources
4. **Governance Rules** — injects mandatory constraints into the LLM system prompt (cite sources, no extrapolation, refuse when uncertain)
5. **Governed Generation** — produces a response grounded entirely in the knowledge base
6. **Audit Logger** — writes an immutable SQLite record with full provenance

## Three Scenarios

| Scenario | What Happens | Expected Outcome |
|----------|-------------|-----------------|
| Good coverage | Query matches multiple Tier 1 sources | Governed response with citations and confidence tag |
| Conflict | Sources disagree on a value | Conflict is surfaced explicitly, not averaged away |
| No coverage | No Tier 1 data for the topic | **TSG refuses to generate** rather than hallucinate |

## Quick Start

```bash
cd examples/cea_crop_demo
python run_demo.py
```

No API keys or LLM access required — the demo runs in `local` mode to demonstrate the middleware pipeline itself.

## Data Source

The knowledge base uses a small subset of publicly available, peer-reviewed crop science literature (Li et al., 2025) covering light quality, photoperiod, and color temperature effects on indoor crop production.  No proprietary data is included.

## Directory Structure

```
cea_crop_demo/
├── run_demo.py              # Main entry point — run this
├── tsg_wrapper.py           # TSG orchestration layer
├── coverage_checker.py      # Pre-generation coverage check
├── consensus_engine.py      # Multi-source consensus + conflict detection
├── governance_rules.py      # Mandatory LLM prompt constraints
├── audit_logger.py          # Immutable SQLite audit trail
└── knowledge_base/
    ├── tier1_authoritative/  # Peer-reviewed data (primary evidence)
    ├── tier2_verified/       # Corroborating research
    └── tier3_contextual/     # Industry framing (context only)
```

## Connecting to a Real LLM

To use TSG with an actual language model:

```python
from tsg_wrapper import TSGWrapper

tsg = TSGWrapper(
    knowledge_base_path="./knowledge_base",
    audit_db_path="tsg_audit.db",
    llm_provider="ollama",  # or "anthropic", "azure_openai"
)

response = tsg.generate(
    user_prompt="What light spectrum maximises crop yield indoors?",
    target_variable="total_dry_weight_g_per_plant",
)

print(response["content"])       # Governed, source-cited response
print(response["confidence"])    # HIGH / MEDIUM / LOW / CONFLICT
print(response["sources_used"])  # Full provenance
print(response["audit_id"])      # Immutable audit record
```

Implement the provider adapter in `tsg_wrapper._llm_generate()` to connect to your preferred LLM backend.

## License

MIT — see [LICENSE](../../LICENSE) for details.
