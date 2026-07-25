import asyncio
from datetime import UTC, datetime

from loguru import logger
from pydantic import HttpUrl

from app.config import settings
from app.services.crawler.enums import CrawlProvider, CrawlStatus
from app.services.crawler.exceptions import InvalidURLException, ProviderException
from app.services.crawler.models import (
    CrawledPage,
    CrawlRequest,
    CrawlResult,
    CrawlStatistics,
)

from .base import BaseCrawlerProvider
from .utils import extract_metadata_from_html

try:
    from firecrawl import FirecrawlApp
except ImportError:
    FirecrawlApp = None


class FirecrawlProvider(BaseCrawlerProvider):
    name = "firecrawl"

    def __init__(self):
        self.logger = logger.bind(agent=self.name)
        
        api_key = settings.FIRECRAWL_API_KEY.get_secret_value()
        if api_key and FirecrawlApp:
            try:
                self.client = FirecrawlApp(api_key=api_key)
            except Exception as e:
                self.logger.error(f"Failed to initialize Firecrawl SDK: {e}")
                self.client = None
        else:
            self.client = None

    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        started_at = datetime.now(UTC)
        self.logger.info(f"Starting crawl | Target URL: {request.url}")

        self._validate_request(request)
        options = self._build_options(request)

        try:
            response = await self._execute(request.url, options)
            result = self._build_result(request, response, started_at)
            self.logger.success(f"Crawl completed | Target: {request.url} | Status: {result.status.value}")
            return result
        except Exception as exc:
            self.logger.error(f"Crawl execution failed | Target: {request.url} | Error: {exc}")
            raise

    def _validate_request(self, request: CrawlRequest) -> None:
        if request.max_pages <= 0:
            raise InvalidURLException("max_pages must be greater than 0")
            
        if request.url.scheme not in ("http", "https"):
            raise InvalidURLException(f"Invalid URL protocol scheme: {request.url.scheme}")

    def _build_options(self, request: CrawlRequest) -> dict:
        return {
            "limit": request.max_pages,
            "scrapeOptions": {
                "formats": ["markdown", "html"],
                "onlyMainContent": True
            }
        }

    async def _execute(self, url: HttpUrl, options: dict) -> dict:
        if not self.client:
            await asyncio.sleep(0.5)  # Simulate network latency asynchronously
            return {
                "success": True,
                "data": {
                    "url": str(url),
                    "markdown": f"# Mock Page\n\nWelcome to the mock page for {url}.\n\nThis content is generated as a fallback.",
                    "html": "<h1>Mock Audited Page</h1>",
                    "metadata": {
                        "title": f"Mocked Page - {url}",
                        "description": "Mock description because the API key is not configured."
                    }
                }
            }

        try:
            scrape_opts = options.get("scrapeOptions", {})
            formats = scrape_opts.get("formats", ["markdown", "html"])
            only_main_content = scrape_opts.get("onlyMainContent", True)

            doc = await asyncio.to_thread(
                self.client.scrape,
                str(url),
                formats=formats,
                only_main_content=only_main_content,
            )
            
            doc_dict = doc.model_dump() if hasattr(doc, "model_dump") else (doc if isinstance(doc, dict) else {})
            return {
                "success": True,
                "data": {
                    "url": str(url),
                    "markdown": doc_dict.get("markdown"),
                    "html": doc_dict.get("html"),
                    "metadata": doc_dict.get("metadata", {}),
                }
            }
        except Exception as e:
            err_msg = str(e)
            if "unauthorized" in err_msg.lower() or "401" in err_msg:
                self.logger.error("Authentication failed with Firecrawl API.")
            raise ProviderException(f"Firecrawl API execution failure: {e}") from e

    def _parse_response(self, response: dict) -> list[CrawledPage]:
        if not response or not response.get("success"):
            return []

        raw_data = response.get("data", {})
        
        # Support both single-page scraping (dict) and multi-page crawls (list)
        if isinstance(raw_data, list):
            data_items = raw_data
        else:
            data_items = [raw_data]

        pages = []
        for data in data_items:
            markdown_content = data.get("markdown", "")
            html_content = data.get("html", "")
            metadata = data.get("metadata", {})

            extracted = extract_metadata_from_html(html_content) if html_content else {}

            page = CrawledPage(
                url=HttpUrl(data.get("url") or metadata.get("url") or ""),
                title=metadata.get("title") or extracted.get("title"),
                description=metadata.get("description") or extracted.get("description"),
                markdown=markdown_content,
                html=html_content,
                status_code=200,
                metadata=metadata
            )
            pages.append(page)

        return pages

    def _build_result(self, request: CrawlRequest, response: dict, started_at: datetime) -> CrawlResult:
        completed_at = datetime.now(UTC)
        duration = (completed_at - started_at).total_seconds()
        errors = []

        try:
            pages = self._parse_response(response)
            status = CrawlStatus.SUCCESS if pages else CrawlStatus.FAILED
        except Exception as e:
            self.logger.error(f"Failed to parse provider response: {e}")
            pages = []
            status = CrawlStatus.FAILED
            errors.append(f"Parsing error: {e}")

        stats = CrawlStatistics(
            total_pages=len(pages),
            successful_pages=len(pages),
            failed_pages=1 if status == CrawlStatus.FAILED else 0,
            crawl_duration=duration
        )

        return CrawlResult(
            status=status,
            provider=CrawlProvider.FIRECRAWL,
            root_url=request.url,
            pages=pages,
            statistics=stats,
            started_at=started_at,
            completed_at=completed_at,
            errors=errors
        )
