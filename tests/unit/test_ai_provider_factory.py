"""
Tests for AIProviderFactory / FallbackLLMProvider.

Registers stub providers directly into the factory's registry rather
than importing real Gemini/OpenAI SDKs — keeps these fast and
network-free.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from app.ai.providers.base import LLMProvider, LLMProviderError, LLMResponse
from app.ai.providers.factory import AIProviderFactory, FallbackLLMProvider


class _StubProvider(LLMProvider):
    def __init__(self, name: str, *, fail: bool = False, healthy: bool = True, construct_fail: bool = False):
        if construct_fail:
            raise RuntimeError("bad API key")
        self.provider_name = name
        self._fail = fail
        self._healthy = healthy

    async def generate(self, prompt: str, temperature: float = 0.2) -> LLMResponse:
        if self._fail:
            raise LLMProviderError("simulated failure", provider_name=self.provider_name)
        return LLMResponse(text=f"{self.provider_name}-response", model="stub", provider=self.provider_name, latency_ms=1)

    async def health_check(self) -> bool:
        return self._healthy


def _working_provider(name: str, fail: bool = False):
    return lambda: _StubProvider(name, fail=fail)


def test_missing_provider_setting_raises_clear_error():
    with patch("app.ai.providers.factory.settings") as mock_settings:
        mock_settings.AI_PROVIDER = None
        with pytest.raises(LLMProviderError, match="AI_PROVIDER is not configured"):
            AIProviderFactory.create()


def test_unsupported_provider_name_raises():
    with pytest.raises(LLMProviderError, match="Unsupported AI provider"):
        AIProviderFactory.create("not-a-real-provider")


def test_provider_construction_failure_is_wrapped():
    with patch.dict(
        "app.ai.providers.factory._PROVIDER_REGISTRY",
        {"broken": lambda: _StubProvider("broken", construct_fail=True)},
        clear=True,
    ):
        with pytest.raises(LLMProviderError, match="failed to initialize"):
            AIProviderFactory.create("broken")


def test_create_succeeds_for_registered_provider():
    with patch.dict(
        "app.ai.providers.factory._PROVIDER_REGISTRY", {"stub": lambda: _StubProvider("stub")}, clear=True
    ):
        provider = AIProviderFactory.create("stub")
        assert provider.provider_name == "stub"


@pytest.mark.asyncio
async def test_fallback_provider_uses_primary_when_it_succeeds():
    primary = _StubProvider("primary", fail=False)
    secondary = _StubProvider("secondary", fail=False)
    fallback = FallbackLLMProvider(primary, secondary)

    result = await fallback.generate("hello")

    assert result.provider == "primary"


@pytest.mark.asyncio
async def test_fallback_provider_falls_back_on_primary_failure():
    primary = _StubProvider("primary", fail=True)
    secondary = _StubProvider("secondary", fail=False)
    fallback = FallbackLLMProvider(primary, secondary)

    result = await fallback.generate("hello")

    assert result.provider == "secondary"


@pytest.mark.asyncio
async def test_fallback_provider_lets_secondary_failure_propagate():
    primary = _StubProvider("primary", fail=True)
    secondary = _StubProvider("secondary", fail=True)
    fallback = FallbackLLMProvider(primary, secondary)

    with pytest.raises(LLMProviderError, match="secondary"):
        await fallback.generate("hello")


@pytest.mark.asyncio
async def test_fallback_health_check_true_if_either_provider_healthy():
    primary = _StubProvider("primary", healthy=False)
    secondary = _StubProvider("secondary", healthy=True)
    fallback = FallbackLLMProvider(primary, secondary)

    assert await fallback.health_check() is True


@pytest.mark.asyncio
async def test_fallback_health_check_false_if_both_unhealthy():
    primary = _StubProvider("primary", healthy=False)
    secondary = _StubProvider("secondary", healthy=False)
    fallback = FallbackLLMProvider(primary, secondary)

    assert await fallback.health_check() is False
