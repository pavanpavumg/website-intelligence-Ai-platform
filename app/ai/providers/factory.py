from app.config import settings

from .gemini_provider import GeminiProvider
from .openai_provider import OpenAIProvider


class AIProviderFactory:
    """Creates the configured AI provider."""

    @staticmethod
    def create():

        provider = settings.AI_PROVIDER.lower()

        if provider == "gemini":
            return GeminiProvider()

        if provider == "openai":
            return OpenAIProvider()

        raise ValueError(
            f"Unsupported AI provider: {provider}"
        )
