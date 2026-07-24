from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CrawlProvider(ABC):
    """
    Base interface for all crawl providers.

    Examples:
        - Firecrawl
        - Playwright
        - Selenium
        - Custom crawler
    """

    @abstractmethod
    async def crawl(
        self,
        url: str,
    ) -> dict[str, Any]:
        """
        Crawl a website.

        Returns a normalized dictionary.
        """

    @abstractmethod
    async def health_check(
        self,
    ) -> bool:
        """
        Verify provider availability.
        """
