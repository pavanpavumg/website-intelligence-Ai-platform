from __future__ import annotations

import asyncio
import time

from google import genai
from google.genai import types
from loguru import logger

from app.config import settings

from .base import LLMProvider, LLMProviderError, LLMResponse


class GeminiProvider(LLMProvider):
    provider_name = "gemini"

    def __init__(self):
        
        api_key = (
            settings.GEMINI_API_KEY.get_secret_value()
            if hasattr(settings.GEMINI_API_KEY, "get_secret_value")
            else settings.GEMINI_API_KEY
        )

        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing.")

        self.client = genai.Client(
            api_key=api_key,
        )

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
    ) -> LLMResponse:
        
        start = time.perf_counter()
        last_error = None
        
        for attempt in range(3):
            try:
                response = await asyncio.wait_for(
                    self.client.aio.models.generate_content(
                        model=settings.GEMINI_MODEL,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            temperature=temperature,
                        ),
                    ),
                    timeout=60,
                )

                text = getattr(response, "text", None)
                if not text:
                    raise LLMProviderError("Gemini returned an empty response.")

                latency_ms = int((time.perf_counter() - start) * 1000)
                
                return LLMResponse(
                    text=text,
                    model=settings.GEMINI_MODEL,
                    provider="gemini",
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                last_error = exc
                logger.warning(
                    f"Gemini generation attempt {attempt + 1} failed: {exc}. Retrying..."
                )
                if attempt == 2:
                    break
                await asyncio.sleep(2 ** attempt)

        raise LLMProviderError("Gemini generation failed after 3 attempts.") from last_error

    async def health_check(self) -> bool:

        try:
            await asyncio.wait_for(
                self.client.aio.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents="Hello",
                ),
                timeout=10,
            )
            return True
        except Exception:
            return False
