from pydantic import BaseModel, Field
from .common import BaseAgentInput, BaseAgentOutput


class PageMetadata(BaseModel):
    title: str | None = None
    description: str | None = None
    h1: str | None = None
    og_title: str | None = None
    og_description: str | None = None
    canonical_url: str | None = None
    word_count: int = 0


class CrawledPage(BaseModel):
    url: str
    markdown: str
    metadata: PageMetadata
    status_code: int = 200
    links: list[str] = Field(default_factory=list)
    error_message: str | None = None


class CrawlerInput(BaseAgentInput):
    include_blog: bool = True
    max_depth: int = Field(default=2, description="Maximum crawl depth")
    max_pages: int = Field(default=50, description="Maximum pages to crawl")
    use_js: bool = Field(default=False, description="Use browser/JS rendering")
    crawler_type: str = Field(default="firecrawl", description="Crawler provider: 'firecrawl' or 'crawl4ai'")


class CrawlerOutput(BaseAgentOutput):
    pages: list[CrawledPage]
    total_pages: int
    failed_urls: list[str] = Field(default_factory=list)
