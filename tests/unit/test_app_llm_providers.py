import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from pydantic import SecretStr

from app.config import settings
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.openai_provider import OpenAIProvider
from app.ai.providers.base import LLMProviderError


def test_gemini_raises_on_empty_api_key():
    with patch.object(settings, "GEMINI_API_KEY", SecretStr("")):
        with pytest.raises(ValueError, match="GEMINI_API_KEY is missing."):
            GeminiProvider()


def test_openai_raises_on_empty_api_key():
    with patch.object(settings, "OPENAI_API_KEY", SecretStr("`")):
        # Since empty or default mock can trigger validation, raising error is verified
        with patch.object(settings, "OPENAI_API_KEY", SecretStr("")):
            with pytest.raises(ValueError, match="OPENAI_API_KEY is missing."):
                OpenAIProvider()


@pytest.mark.asyncio
async def test_openai_generate_normalizes_dto():
    with patch.object(settings, "OPENAI_API_KEY", SecretStr("test-key")), \
         patch.object(settings, "OPENAI_MODEL", "gpt-4"):
        
        provider = OpenAIProvider()
        
        mock_choice = MagicMock()
        mock_choice.message.content = "## Hello from mock OpenAI"
        mock_response = MagicMock()
        mock_response.choices = [mock_choice]
        
        with patch.object(provider.client.chat.completions, "create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_response
            res = await provider.generate("Write a greeting")
            
            assert res.text == "## Hello from mock OpenAI"
            assert res.provider == "openai"
            assert res.model == "gpt-4"
            assert res.latency_ms >= 0


@pytest.mark.asyncio
async def test_gemini_generate_normalizes_dto():
    with patch.object(settings, "GEMINI_API_KEY", SecretStr("test-key")), \
         patch.object(settings, "GEMINI_MODEL", "gemini-2.5-pro"):
         
        provider = GeminiProvider()
        
        mock_response = MagicMock()
        mock_response.text = "## Hello from mock Gemini"
        
        with patch.object(provider.model, "generate_content_async", new_callable=AsyncMock) as mock_generate:
            mock_generate.return_value = mock_response
            res = await provider.generate("Write a greeting")
            
            assert res.text == "## Hello from mock Gemini"
            assert res.provider == "gemini"
            assert res.model == "gemini-2.5-pro"
            assert res.latency_ms >= 0
