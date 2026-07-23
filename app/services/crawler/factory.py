from app.services.crawler.base import BaseCrawlerProvider
from app.services.crawler.enums import CrawlProvider
from app.services.crawler.firecrawl import FirecrawlProvider
from app.services.crawler.crawl4ai import Crawl4AIProvider


class CrawlerFactory:
    """Creates crawler provider instances."""

    @staticmethod
    def create(provider: CrawlProvider) -> BaseCrawlerProvider:
        providers = {
            CrawlProvider.FIRECRAWL: FirecrawlProvider,
            CrawlProvider.CRAWL4AI: Crawl4AIProvider,
        }

        provider_cls = providers.get(provider)

        if provider_cls is None:
            raise ValueError(f"Unsupported provider: {provider}")

        return provider_cls()
