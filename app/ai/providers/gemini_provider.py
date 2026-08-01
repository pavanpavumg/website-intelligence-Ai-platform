from __future__ import annotations

import asyncio
import time

from google import genai
from google.genai import types
from loguru import logger

from app.config import settings

from .base import LLMProvider, LLMProviderError, LLMResponse

# Errors worth retrying: transient/rate-limit/timeout style failures.
# Anything else (bad API key, invalid argument, safety block) will fail
# identically on every attempt, so retrying just wastes latency.
_RETRYABLE_ERROR_NAMES = {
    "ResourceExhausted",
    "DeadlineExceeded",
    "ServiceUnavailable",
    "InternalServerError",
    "Aborted",
    "TimeoutError",
}


def _is_retryable(exc: Exception) -> bool:
    return type(exc).__name__ in _RETRYABLE_ERROR_NAMES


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
        json_mode: bool = False,
        response_schema: dict | type | None = None,
    ) -> LLMResponse:
        """
        Generate a response from Gemini.

        json_mode: if True, asks Gemini to return valid JSON natively
            (response_mime_type="application/json") instead of relying on
            prompt instructions + manual text parsing downstream.
        response_schema: optional schema (pydantic model or JSON schema
            dict) to constrain the JSON shape further. Implies json_mode.
        """
        start = time.perf_counter()
        last_error: Exception | None = None

        config_kwargs: dict = {"temperature": temperature}
        if json_mode or response_schema is not None:
            config_kwargs["response_mime_type"] = "application/json"
        if response_schema is not None:
            config_kwargs["response_schema"] = response_schema

        config = types.GenerateContentConfig(**config_kwargs)

        for attempt in range(3):
            try:
                response = await asyncio.wait_for(
                    self.client.aio.models.generate_content(
                        model=settings.GEMINI_MODEL,
                        contents=prompt,
                        config=config,
                    ),
                    timeout=60,
                )

                text = getattr(response, "text", None)
                if not text:
                    reason = self._diagnose_empty_response(response)
                    raise LLMProviderError(
                        f"Gemini returned an empty response ({reason})."
                    )

                latency_ms = int((time.perf_counter() - start) * 1000)

                return LLMResponse(
                    text=text,
                    model=settings.GEMINI_MODEL,
                    provider="gemini",
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                last_error = exc
                retryable = _is_retryable(exc)
                logger.warning(
                    "Gemini generation attempt {} failed: {} "
                    "(retryable={}).",
                    attempt + 1,
                    exc,
                    retryable,
                )

                if not retryable:
                    # Failing again in the exact same way 3 times wastes
                    # ~7s of backoff on an error retry can never fix.
                    raise LLMProviderError(
                        f"Gemini generation failed with a non-retryable error: {exc}"
                    ) from exc

                if attempt == 2:
                    break
                await asyncio.sleep(2**attempt)

        raise LLMProviderError(
            "Gemini generation failed after 3 attempts."
        ) from last_error

    @staticmethod
    def _diagnose_empty_response(response) -> str:
        """Best-effort explanation for why .text came back empty, so
        logs/errors point at the actual cause (safety block, truncation,
        recitation) instead of a generic 'empty response' message."""
        try:
            candidates = getattr(response, "candidates", None) or []
            if candidates:
                finish_reason = getattr(candidates[0], "finish_reason", None)
                if finish_reason:
                    return f"finish_reason={finish_reason}"
            prompt_feedback = getattr(response, "prompt_feedback", None)
            if prompt_feedback:
                block_reason = getattr(prompt_feedback, "block_reason", None)
                if block_reason:
                    return f"prompt_blocked={block_reason}"
        except Exception:
            pass
        return "unknown reason"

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