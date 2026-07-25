from abc import ABC, abstractmethod

from .models import CrawlRequest, CrawlResult


class BaseCrawlerProvider(ABC):
    """Abstract crawler provider."""

    name: str

    @abstractmethod
    async def crawl(
        self,
        request: CrawlRequest,
    ) -> CrawlResult:
        """
        Crawl a website.

        Returns:
            CrawlResult
        """
        raise NotImplementedError
