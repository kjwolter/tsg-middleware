"""
TSG Middleware — Basic Usage Example

Demonstrates how to initialize TSGWrapper and run a governed generation.
Replace the llm_provider with your actual provider (e.g., 'azure_openai').
"""

from tsg_middleware import TSGWrapper

# Initialize with default stub provider (replace with a real provider)
tsg = TSGWrapper(
    llm_provider="azure_openai",
    knowledge_base_path="./knowledge_base",
    audit_db_path="tsg_audit.db",
)

# Example context data with Tier 1 sources
context_data = {
    "tier1_sources": [
        "The PDR Pocket Guide to Prescription Drugs",
        "The PDR Pocket Guide to Prescription Drugs",
        "Drugs & Medications A to Z",
    ],
    "domain": "Medications",
}

# Run a governed generation
response = tsg.generate(
    user_prompt="What are the minimum dosage for drug xx?",
    context_data=context_data,
)

print("=== TSG Response ===")
print(f"Content:    {response['content']}")
print(f"Confidence: {response['confidence']}")
print(f"Coverage:   {response['coverage_score']}")
print(f"Sources:    {response['sources_used']}")
