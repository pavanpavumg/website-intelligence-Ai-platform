from __future__ import annotations

import google.generativeai as genai

from app.config import settings
from .base import LLMProvider


class GeminiProvider(LLMProvider):

    def __init__(self):
        
        api_key = (
            settings.GEMINI_API_KEY.get_secret_value()
            if hasattr(settings.GEMINI_API_KEY, "get_secret_value")
            else settings.GEMINI_API_KEY
        )

        genai.configure(
            api_key=api_key,
        )

        self.model = genai.GenerativeModel(
            "gemini-2.5-pro"
        )

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
    ) -> str:

        response = await self.model.generate_content_async(
            prompt,
            generation_config={
                "temperature": temperature,
            },
        )

        return response.text

    async def health_check(self) -> bool:

        try:

            await self.model.generate_content_async("Hello")

            return True

        except Exception:

            return False
