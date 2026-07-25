"""
AI Provider Factory — UPDATED.

The original was already config-driven (not hardcoded to a mock —
good), but had three gaps: no clear error if AI_PROVIDER is
unset/misconfigured, provider construction failures propagated raw
instead of using the already-defined LLMProviderError, and no
fallback between providers despite both API keys being configured.
"""

from __future__ import annotations

from loguru import logger

from app.config import settings

from .base import LLMProvider, LLMProviderError
from .gemini_provider import GeminiProvider
from .openai_provider import OpenAIProvider

_PROVIDER_REGISTRY: dict[str, type[LLMProvider]] = {
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
}


class AIProviderFactory:
    """Creates the configured AI provider."""

    @staticmethod
    def create(provider_name: str | None = None) -> LLMProvider:
        """
        Args:
            provider_name: overrides settings.AI_PROVIDER for this call —
                lets FallbackLLMProvider construct a specific secondary
                provider without touching global config.
        """
        name = (provider_name or getattr(settings, "AI_PROVIDER", None) or "").lower()

        if not name:
            raise LLMProviderError(
                "AI_PROVIDER is not configured — set it in your environment/config "
                f"(supported: {', '.join(_PROVIDER_REGISTRY)})",
                provider_name="factory",
            )

        try:
            provider_cls = _PROVIDER_REGISTRY[name]
        except KeyError as exc:
            raise LLMProviderError(
                f"Unsupported AI provider: {name!r} (supported: {', '.join(_PROVIDER_REGISTRY)})",
                provider_name="factory",
            ) from exc

        try:
            return provider_cls()
        except (
            Exception
        ) as exc:  # noqa: BLE001 - normalize any provider-specific construction failure
            raise LLMProviderError(
                f"failed to initialize: {exc}", provider_name=name, cause=exc
            ) from exc

    @classmethod
    def register(cls, name: str, provider_cls: type[LLMProvider]) -> None:
        _PROVIDER_REGISTRY[name.lower()] = provider_cls

    @staticmethod
    def create_with_fallback(
        primary: str | None = None, fallback: str | None = None
    ) -> LLMProvider:
        """
        Build the configured primary provider wrapped with automatic
        fallback to a secondary provider on failure. Only useful (and
        only used) when you actually have both providers' API keys
        configured — with both OPENAI_API_KEY and GEMINI_API_KEY set,
        this means a Gemini outage/rate-limit no longer takes down
        every AI-dependent node in the graph.
        """
        primary_name = (primary or getattr(settings, "AI_PROVIDER", None) or "").lower()
        fallback_name = fallback or next(
            (n for n in _PROVIDER_REGISTRY if n != primary_name), None
        )

        primary_provider = AIProviderFactory.create(primary_name)
        if not fallback_name or fallback_name == primary_name:
            logger.warning(
                "No distinct fallback provider available — running without fallback"
            )
            return primary_provider

        fallback_provider = AIProviderFactory.create(fallback_name)
        return FallbackLLMProvider(primary_provider, fallback_provider)


class FallbackLLMProvider(LLMProvider):
    """
    Wraps two LLMProviders: tries `primary`, and on LLMProviderError
    falls back to `secondary` once. Does not retry indefinitely or
    alternate — one fallback attempt is enough to survive a transient
    outage without masking a persistent problem with both providers.
    """

    provider_name = "fallback"

    def __init__(self, primary: LLMProvider, secondary: LLMProvider) -> None:
        self._primary = primary
        self._secondary = secondary

    async def generate(self, prompt: str, temperature: float = 0.2):
        try:
            return await self._primary.generate(prompt, temperature)
        except LLMProviderError as exc:
            logger.warning(
                "Primary provider '{}' failed ({}), falling back to '{}'",
                self._primary.provider_name,
                exc,
                self._secondary.provider_name,
            )
            return await self._secondary.generate(prompt, temperature)

    async def health_check(self) -> bool:
        primary_ok = await self._primary.health_check()
        if primary_ok:
            return True
        return await self._secondary.health_check()
