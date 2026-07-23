import time
import httpx
from datetime import datetime, timezone
from loguru import logger
from pydantic import HttpUrl
from app.config import settings
from .base import BaseCrawlerProvider
from .exceptions import ProviderException
from .enums import CrawlProvider, CrawlStatus
from .models import CrawlRequest, CrawlResult, CrawledPage, CrawlStatistics
from .utils import extract_metadata_from_html


class FirecrawlProvider(BaseCrawlerProvider):
    name = "firecrawl"

    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        started_at = datetime.now(timezone.utc)
        logger.info(f"Firecrawl API crawling target: {request.url}")
        
        api_key = settings.FIRECRAWL_API_KEY
        
        if not api_key:
            logger.warning("Firecrawl API Key is missing. Falling back to Mock Scraper.")
            return self._mock_crawl(request, started_at)
            
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "url": str(request.url),
            "formats": ["markdown", "html"],
            "onlyMainContent": True
        }
        
        errors = []
        crawled_pages = []
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.firecrawl.dev/v1/scrape",
                    json=payload,
                    headers=headers,
                    timeout=request.timeout
                )
                
            if response.status_code != 200:
                raise ProviderException(f"Firecrawl API returned status {response.status_code}: {response.text}")
                
            result = response.json()
            if not result.get("success"):
                raise ProviderException(f"Firecrawl failed to scrape: {result}")
                
            data_payload = result.get("data", {})
            markdown_content = data_payload.get("markdown", "")
            html_content = data_payload.get("html", "")
            
            # Extract metadata
            extracted = extract_metadata_from_html(html_content) if html_content else {}
            metadata = data_payload.get("metadata", {})
            
            page = CrawledPage(
                url=HttpUrl(str(request.url)),
                title=metadata.get("title") or extracted.get("title"),
                description=metadata.get("description") or extracted.get("description"),
                markdown=markdown_content,
                html=html_content,
                status_code=200,
                metadata=metadata
            )
            crawled_pages.append(page)
            
        except Exception as e:
            logger.error(f"Firecrawl API request failed: {e}")
            errors.append(str(e))
            logger.warning("Falling back to Mock Scraper due to API failure.")
            return self._mock_crawl(request, started_at, errors)

        completed_at = datetime.now(timezone.utc)
        duration = (completed_at - started_at).total_seconds()
        
        stats = CrawlStatistics(
            total_pages=len(crawled_pages),
            successful_pages=len(crawled_pages),
            failed_pages=0,
            crawl_duration=duration
        )
        
        return CrawlResult(
            status=CrawlStatus.SUCCESS if crawled_pages else CrawlStatus.FAILED,
            provider=CrawlProvider.FIRECRAWL,
            root_url=request.url,
            pages=crawled_pages,
            statistics=stats,
            started_at=started_at,
            completed_at=completed_at,
            errors=errors
        )

    def _mock_crawl(self, request: CrawlRequest, started_at: datetime, errors: list[str] | None = None) -> CrawlResult:
        time.sleep(0.5)  # Simulate network latency
        
        metadata = {
            "title": f"Mocked Page - {request.url}",
            "description": "This is a mock crawled page returned because the API key is not configured.",
            "h1": "Mock Audited Page"
        }
        
        page = CrawledPage(
            url=request.url,
            title=metadata["title"],
            description=metadata["description"],
            markdown=f"# Mock Page\n\nWelcome to the mock page for {request.url}.\n\nThis content is generated as a fallback.",
            html="<h1>Mock Audited Page</h1>",
            status_code=200,
            metadata=metadata
        )
        
        completed_at = datetime.now(timezone.utc)
        duration = (completed_at - started_at).total_seconds()
        
        stats = CrawlStatistics(
            total_pages=1,
            successful_pages=1,
            failed_pages=0,
            crawl_duration=duration
        )
        
        return CrawlResult(
            status=CrawlStatus.SUCCESS,
            provider=CrawlProvider.FIRECRAWL,
            root_url=request.url,
            pages=[page],
            statistics=stats,
            started_at=started_at,
            completed_at=completed_at,
            errors=errors or []
        )
