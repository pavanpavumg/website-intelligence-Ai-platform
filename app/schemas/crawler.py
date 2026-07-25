from pydantic import BaseModel, HttpUrl

from app.services.crawler.enums import (
    CrawlProvider,
    CrawlStrategy,
)
from app.services.crawler.models import CrawlResult


class CrawlerInput(BaseModel):
    url: HttpUrl
    max_pages: int = 50
    follow_links: bool = True
    provider: CrawlProvider = CrawlProvider.FIRECRAWL
    strategy: CrawlStrategy = CrawlStrategy.FULL_SITE
    use_cache: bool = True


class CrawlerOutput(BaseModel):
    crawl_result: CrawlResult
    execution_time: float = 0.0
