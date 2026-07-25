from __future__ import annotations

import asyncio
import time

from loguru import logger
from openai import AsyncOpenAI

from app.config import settings

from .base import LLMProvider, LLMProviderError, LLMResponse


class OpenAIProvider(LLMProvider):
    """OpenAI implementation."""
    provider_name = "openai"

    def __init__(self):
        
        api_key = (
            settings.OPENAI_API_KEY.get_secret_value()
            if hasattr(settings.OPENAI_API_KEY, "get_secret_value")
            else settings.OPENAI_API_KEY
        )

        if not api_key:
            raise ValueError("OPENAI_API_KEY is missing.")

        self.client = AsyncOpenAI(
            api_key=api_key
        )

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.2,
        **kwargs,
    ) -> LLMResponse:
        
        start = time.perf_counter()
        last_error = None
        model = kwargs.get("model", settings.OPENAI_MODEL)
        
        for attempt in range(3):
            try:
                response = await asyncio.wait_for(
                    self.client.chat.completions.create(
                        model=model,
                        messages=[
                            {
                                "role": "user",
                                "content": prompt,
                            }
                        ],
                        temperature=kwargs.get("temperature", temperature),
                    ),
                    timeout=60,
                )

                text = response.choices[0].message.content
                if not text:
                    raise LLMProviderError("OpenAI returned an empty response.")

                latency_ms = int((time.perf_counter() - start) * 1000)
                
                return LLMResponse(
                    text=text,
                    model=model,
                    provider="openai",
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                last_error = exc
                logger.warning(
                    f"OpenAI generation attempt {attempt + 1} failed: {exc}. Retrying..."
                )
                if attempt == 2:
                    break
                await asyncio.sleep(2 ** attempt)

        raise LLMProviderError("OpenAI generation failed after 3 attempts.") from last_error

    async def health_check(self) -> bool:
        return bool(settings.OPENAI_API_KEY)
