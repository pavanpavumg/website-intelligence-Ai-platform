from enum import Enum


class CrawlProvider(str, Enum):
    FIRECRAWL = "firecrawl"
    CRAWL4AI = "crawl4ai"


class CrawlStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"


class CrawlStrategy(str, Enum):
    SINGLE_PAGE = "single_page"
    FULL_SITE = "full_site"
    SITEMAP = "sitemap"
