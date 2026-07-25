from __future__ import annotations

import asyncio
import time

from firecrawl import FirecrawlApp
from loguru import logger

from app.config import settings
from app.providers.crawl_provider import CrawlProvider


class CrawlProviderError(Exception):
    """Exception raised when a crawl provider fails."""


class FirecrawlProvider(CrawlProvider):

    def __init__(self):
        
        api_key = (
            settings.FIRECRAWL_API_KEY.get_secret_value()
            if hasattr(settings.FIRECRAWL_API_KEY, "get_secret_value")
            else settings.FIRECRAWL_API_KEY
        )

        if not api_key:
            raise ValueError("FIRECRAWL_API_KEY is not configured.")

        self.client = FirecrawlApp(
            api_key=api_key,
        )
        self._health_cache = {}

    async def crawl(
        self,
        url: str,
    ) -> dict:
        logger.info("Starting crawl", extra={"url": url})

        last_error = None
        for attempt in range(3):
            try:
                result = await asyncio.wait_for(
                    asyncio.to_thread(
                        self.client.scrape,
                        url,
                        formats=["markdown", "html"],
                    ),
                    timeout=60,
                )

                logger.info(
                    "Crawl completed",
                    extra={
                        "url": url,
                        "provider": "firecrawl",
                    },
                )

                res_dict = result.model_dump() if hasattr(result, "model_dump") else (result if isinstance(result, dict) else {})
                return {
                    "url": url,
                    "markdown": res_dict.get("markdown"),
                    "html": res_dict.get("html"),
                    "metadata": res_dict.get("metadata", {}),
                }
            except Exception as exc:
                last_error = exc
                if attempt == 2:
                    break
                logger.warning(
                    "Crawl attempt {} failed for {}: {}. Retrying...",
                    attempt + 1,
                    url,
                    exc
                )
                await asyncio.sleep(2 ** attempt)

        raise CrawlProviderError(
            f"Failed to crawl {url} after 3 attempts"
        ) from last_error

    async def health_check(self) -> bool:
        cache_key = "status"
        now = time.time()
        
        cached = self._health_cache.get(cache_key)
        if cached:
            timestamp, result = cached
            if now - timestamp < 60:
                return result

        try:
            await asyncio.wait_for(
                asyncio.to_thread(
                    self.client.scrape,
                    "https://example.com",
                ),
                timeout=10,
            )
            self._health_cache[cache_key] = (now, True)
            return True
        except Exception:
            self._health_cache[cache_key] = (now, False)
            return False
