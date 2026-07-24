from __future__ import annotations

import asyncio

from loguru import logger

from app.providers.crawl_provider import CrawlProvider

from .crawl_cache import CrawlCache
from .crawl_validator import CrawlValidator


class CrawlManager:

    def __init__(
        self,
        provider: CrawlProvider,
    ):

        self.provider = provider

        self.cache = CrawlCache()

    async def crawl(
        self,
        url: str,
    ):

        CrawlValidator.validate_url(url)

        cached = self.cache.get(url)

        if cached:

            logger.info(
                "Cache hit {}",
                url,
            )

            return cached

        logger.info(
            "Crawling {}",
            url,
        )

        result = await self.provider.crawl(url)

        CrawlValidator.validate_response(result)

        self.cache.set(
            url,
            result,
        )

        return result

    async def crawl_many(
        self,
        urls: list[str],
    ):

        tasks = [
            self.crawl(url)
            for url in urls
        ]

        return await asyncio.gather(
            *tasks,
            return_exceptions=True,
        )
