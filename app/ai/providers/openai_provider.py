from __future__ import annotations

from openai import AsyncOpenAI

from app.config import settings
from .base import LLMProvider


class OpenAIProvider(LLMProvider):
    """OpenAI implementation."""

    def __init__(self):
        
        api_key = (
            settings.OPENAI_API_KEY.get_secret_value()
            if hasattr(settings.OPENAI_API_KEY, "get_secret_value")
            else settings.OPENAI_API_KEY
        )

        self.client = AsyncOpenAI(
            api_key=api_key
        )

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
        **kwargs,
    ) -> str:

        response = await self.client.chat.completions.create(
            model=kwargs.get("model", "gpt-4"),
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            temperature=kwargs.get("temperature", temperature),
        )

        return response.choices[0].message.content or ""

    async def health_check(self) -> bool:
        return bool(settings.OPENAI_API_KEY)
