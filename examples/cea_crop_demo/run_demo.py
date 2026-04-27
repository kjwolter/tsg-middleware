#!/usr/bin/env python3
"""
TSG Middleware Demo — Controlled Environment Agriculture (CEA)
==============================================================

Demonstrates the full Tiered Source Governance pipeline using
publicly available crop science literature data.

Three scenarios are shown:

  1. ANSWERABLE QUERY — sufficient Tier 1 data exists.
     TSG generates a governed, source-cited response.

  2. CONFLICT DETECTION — sources disagree on a value.
     TSG surfaces the conflict explicitly instead of averaging.

  3. INSUFFICIENT COVERAGE — no authoritative data.
     TSG refuses to generate rather than hallucinate.

Usage:
    python run_demo.py

No API keys or LLM access required — the demo runs in "local"
mode to show the middleware pipeline itself.

Part of: https://github.com/kjwolter/tsg-middleware
"""

import json
import sys
import os

# Ensure the demo directory is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tsg_wrapper import TSGWrapper


DIVIDER = "=" * 70


def print_response(label: str, response: dict) -> None:
    """Pretty-print a TSG response."""
    print(f"\n{DIVIDER}")
    print(f"  SCENARIO: {label}")
    print(DIVIDER)
    print(response["content"])
    print(f"\n  Confidence tag : {response['confidence']}")
    print(f"  Sources used   : {response['sources_used']}")
    print(f"  Conflicts      : {response.get('conflicts', [])}")
    print(f"  Audit ID       : {response['audit_id']}")
    print(f"  Coverage       : {json.dumps(response.get('coverage', {}), indent=2)}")
    print(DIVIDER)


def main():
    print("\n" + DIVIDER)
    print("  TSG MIDDLEWARE DEMO — Controlled Environment Agriculture")
    print("  Tiered Source Governance for hallucination-resistant AI")
    print(DIVIDER)

    # Resolve paths relative to THIS script, not the caller's cwd
    demo_dir = os.path.dirname(os.path.abspath(__file__))

    # Initialise TSG with the demo knowledge base
    tsg = TSGWrapper(
        knowledge_base_path=os.path.join(demo_dir, "knowledge_base"),
        audit_db_path=os.path.join(demo_dir, "demo_audit.db"),
        llm_provider="local",  # No LLM needed for demo
    )

    # ----- Scenario 1: Answerable query (good coverage) -----
    print("\n▶ Scenario 1: Query with good Tier 1 coverage")
    r1 = tsg.generate(
        user_prompt="What is the effect of light quality on crop yield?",
        target_variable="total_dry_weight_g_per_plant",
    )
    print_response("Answerable — Light Quality Effects", r1)

    # ----- Scenario 2: Query that surfaces a conflict -----
    print("\n▶ Scenario 2: Query where sources may conflict")
    r2 = tsg.generate(
        user_prompt="What light regime produces the best crop yield?",
        target_variable="yield_g_per_m2",
    )
    print_response("Consensus / Conflict — Light Regime vs Yield", r2)

    # ----- Scenario 3: Insufficient coverage → refusal -----
    print("\n▶ Scenario 3: Query with NO authoritative coverage")
    r3 = tsg.generate(
        user_prompt="What is the optimal pH for hydroponic strawberries?",
    )
    print_response("REFUSAL — No Tier 1 Data", r3)

    # ----- Show the governed system prompt that would go to an LLM -----
    print(f"\n{DIVIDER}")
    print("  BONUS: Full governed system prompt (for LLM integration)")
    print(DIVIDER)
    prompt = r1.get("system_prompt_used", "N/A")
    # Show first 60 lines to keep output manageable
    lines = prompt.split("\n")
    for line in lines[:60]:
        print(f"  | {line}")
    if len(lines) > 60:
        print(f"  | ... ({len(lines) - 60} more lines)")
    print(DIVIDER)

    # ----- Audit trail -----
    print(f"\n{DIVIDER}")
    print("  AUDIT TRAIL — Last 3 records")
    print(DIVIDER)
    for rec in tsg.audit.recent(3):
        print(f"  [{rec['audit_id'][:8]}...] "
              f"{rec['timestamp']} | "
              f"confidence={rec['confidence_tag']} | "
              f"sources={rec['sources_used']}")
    print(DIVIDER)

    print("\n✓ Demo complete. Audit database written to: demo_audit.db")
    print("  To integrate with a real LLM, change llm_provider to")
    print("  'ollama', 'anthropic', or 'azure_openai' and implement")
    print("  the provider adapter in tsg_wrapper._llm_generate().\n")


if __name__ == "__main__":
    main()
