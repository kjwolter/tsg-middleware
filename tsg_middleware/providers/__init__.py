"""
LLM Provider abstraction layer.

Add provider modules here (e.g., azure_openai.py, ollama.py, anthropic.py)
and register them in the get_llm_provider function below.
"""

from typing import Any


class BaseLLMProvider:
    """Base class for LLM providers."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError("Subclasses must implement generate()")


class StubProvider(BaseLLMProvider):
    """Placeholder provider for testing. Replace with a real provider."""

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        return (
            "[StubProvider] No real LLM provider configured. "
            "Pass a valid llm_provider to TSGWrapper (e.g., 'azure_openai')."
        )


_PROVIDERS = {
    # Register real providers here, e.g.:
    # "azure_openai": AzureOpenAIProvider,
    # "ollama": OllamaProvider,
    # "anthropic": AnthropicProvider,
}


def get_llm_provider(provider_name: str, **kwargs: Any) -> BaseLLMProvider:
    """
    Factory function to return an LLM provider instance.

    Args:
        provider_name: Key from the _PROVIDERS registry.
        **kwargs: Provider-specific configuration (api_key, endpoint, etc.)

    Returns:
        An instance of the requested provider, or StubProvider if not found.
    """
    provider_cls = _PROVIDERS.get(provider_name)
    if provider_cls is None:
        import warnings
        warnings.warn(
            f"Provider '{provider_name}' not registered. Using StubProvider. "
            f"Available providers: {list(_PROVIDERS.keys()) or 'none yet'}",
            stacklevel=2,
        )
        return StubProvider()
    return provider_cls(**kwargs)
