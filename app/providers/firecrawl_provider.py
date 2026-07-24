from __future__ import annotations

import asyncio

from firecrawl import FirecrawlApp

from app.config import settings
from app.providers.crawl_provider import CrawlProvider


class FirecrawlProvider(CrawlProvider):

    def __init__(self):
        
        api_key = (
            settings.FIRECRAWL_API_KEY.get_secret_value()
            if hasattr(settings.FIRECRAWL_API_KEY, "get_secret_value")
            else settings.FIRECRAWL_API_KEY
        )

        self.client = FirecrawlApp(
            api_key=api_key,
        )

    async def crawl(
        self,
        url: str,
    ) -> dict:

        result = await asyncio.to_thread(
            self.client.scrape_url,
            url,
            formats=["markdown", "html"],
        )

        return result

    async def health_check(self) -> bool:

        try:

            await asyncio.to_thread(
                self.client.scrape_url,
                "https://example.com",
            )

            return True

        except Exception:

            return False
