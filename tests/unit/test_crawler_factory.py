from app.services.crawler.enums import CrawlProvider
from app.services.crawler.factory import CrawlerFactory
from app.services.crawler.firecrawl import FirecrawlProvider


def test_factory_returns_firecrawl():
    provider = CrawlerFactory.create(
        CrawlProvider.FIRECRAWL
    )

    assert isinstance(provider, FirecrawlProvider)
