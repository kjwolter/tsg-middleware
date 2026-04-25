# TSG Middleware — Tiered Source Governance

**TSG (Tiered Source Governance)** is a lightweight, domain-agnostic middleware layer that turns **any** Large Language Model (local or cloud) into a hallucination-resistant, auditable, and regulatorily defensible system.

Instead of letting the LLM act as both knowledge source and generator, TSG forces the model to act **only** as an explanation engine over a human-curated, structured knowledge base.

Created by **Kevin Wolter** — [GitHub](https://github.com/kjwolter)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Purpose

TSG solves one of the biggest problems with LLMs in high-stakes environments: **hallucinations** and lack of traceability.
It is especially useful for public safety, legal, medical, finance, government, and education systems that must produce reliable, auditable outputs.

## Core Idea — Governed Generation

- The LLM **never** generates facts from its training data.
- All factual content must come from a pre-approved, tiered knowledge base.
- Before every generation, TSG runs a coverage check.
- Strict governance rules are injected into the prompt.
- Every output includes full provenance (sources used) and a confidence tag.

## Architecture Overview

TSG sits as a thin middleware wrapper between your application and the LLM.
For every request it does the following:

1. Runs a **Coverage Checker** (checks if enough trusted data exists)
2. Loads relevant data from the **Tiered Knowledge Base**
3. Injects **strict governance rules** into the system prompt
4. Calls the LLM (Ollama, Azure OpenAI, Anthropic, etc.)
5. Post-processes the response with confidence tagging and logging
6. Writes an immutable audit record

## Key Components

| Component              | Description |
|------------------------|-------------|
| Tiered Knowledge Base  | Tier 1 = Authoritative (rules, standards)<br>Tier 2 = Verified research<br>Tier 3 = Contextual only |
| Coverage Checker       | Pre-generation check — refuses to answer if data is insufficient |
| Consensus Engine       | Calculates safe ranges and confidence scores |
| Governance Rules       | Mandatory prompt injection (cite sources, surface conflicts, no extrapolation) |
| Audit Logger           | Immutable records with full provenance |
| Confidence Tagger      | Tags every output: HIGH / MEDIUM / LOW / CONFLICT |

## How It Solves Hallucinations

- Prevents the model from inventing facts
- Forces explicit source citations
- Surfaces conflicts between sources
- Refuses to answer when coverage is too low
- Creates a complete audit trail for every decision

## Quick Start

```bash
git clone https://github.com/kjwolter/tsg-middleware.git
cd tsg-middleware
pip install -r requirements.txt
```

```python
from tsg_middleware import TSGWrapper

tsg = TSGWrapper(
    llm_provider="azure_openai",      # or "ollama", "anthropic", etc.
    knowledge_base_path="./knowledge_base",
    audit_db_path="tsg_audit.db"
)

response = tsg.generate(
    user_prompt="Explain the P25 talkgroup clustering rules...",
    context_data=your_domain_data   # your documents or structured data
)

print(response["content"])
print(response["confidence"])        # HIGH / MEDIUM / LOW / CONFLICT
print(response["sources_used"])      # full provenance
```

## Project Structure

```
tsg-middleware/
├── tsg_middleware/          # Core Python package
│   ├── __init__.py
│   ├── wrapper.py
│   ├── coverage_checker.py
│   ├── consensus_engine.py
│   ├── governance_rules.py
│   ├── audit_logger.py
│   └── providers/
├── knowledge_base/          # Your tiered knowledge base (examples included)
│   ├── tier1_authoritative/
│   ├── tier2_verified/
│   └── tier3_contextual/
├── examples/
│   └── basic_usage.py
├── tests/
├── LICENSE
├── README.md
├── requirements.txt
└── pyproject.toml
```

## License

MIT — see [LICENSE](LICENSE) for details.
