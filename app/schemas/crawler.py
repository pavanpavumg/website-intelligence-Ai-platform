from pydantic import BaseModel
from .common import BaseAgentInput, BaseAgentOutput


class PageMetadata(BaseModel):
    title: str | None = None
    description: str | None = None
    h1: str | None = None


class CrawledPage(BaseModel):
    url: str
    markdown: str
    metadata: PageMetadata


class CrawlerInput(BaseAgentInput):
    include_blog: bool = True


class CrawlerOutput(BaseAgentOutput):
    pages: list[CrawledPage]
    total_pages: int
