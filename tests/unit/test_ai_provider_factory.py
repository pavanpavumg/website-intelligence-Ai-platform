from unittest.mock import patch

import pytest
from pydantic import SecretStr

from app.ai.providers.factory import AIProviderFactory
from app.ai.providers.gemini_provider import GeminiProvider
from app.ai.providers.openai_provider import OpenAIProvider
from app.config import settings


def test_factory_creates_correct_provider():
    with patch.object(settings, "GEMINI_API_KEY", SecretStr("test-key")), \
         patch.object(settings, "OPENAI_API_KEY", SecretStr("test-key")):
         
        # 1. Test Gemini creation
        settings.AI_PROVIDER = "gemini"
        provider = AIProviderFactory.create()
        assert isinstance(provider, GeminiProvider)

        # 2. Test OpenAI creation
        settings.AI_PROVIDER = "openai"
        provider = AIProviderFactory.create()
        assert isinstance(provider, OpenAIProvider)

        # 3. Test unsupported provider raises ValueError
        settings.AI_PROVIDER = "unsupported"
        with pytest.raises(ValueError, match="Unsupported AI provider: unsupported"):
            AIProviderFactory.create()
            
        # Reset back to gemini default
        settings.AI_PROVIDER = "gemini"
