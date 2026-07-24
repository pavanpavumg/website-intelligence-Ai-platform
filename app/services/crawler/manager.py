from typing import Any
from app.utils.logger import get_logger
from app.services.crawler.factory import CrawlerFactory
from app.services.crawler.models import CrawlRequest, CrawlResult
from app.services.crawler.cache import CrawlerCache
from app.services.crawler.enums import CrawlStatus

logger = get_logger("CrawlerManager")


class CrawlerManager:
    async def crawl(
        self,
        request: CrawlRequest | Any,
        bypass_cache: bool = False,
    ) -> CrawlResult:
        # Normalize CrawlerInput to CrawlRequest if needed (avoids circular imports)
        if not isinstance(request, CrawlRequest):
            request = CrawlRequest(
                url=request.url,
                max_pages=getattr(request, "max_pages", 50),
                follow_links=getattr(request, "follow_links", True),
                provider=getattr(request, "provider", "firecrawl"),
                strategy=getattr(request, "strategy", "full_site"),
                use_cache=getattr(request, "use_cache", True)
            )

        logger.info(f"Starting crawl for {request.url}")

        # 1. Cache lookup
        if not bypass_cache and request.use_cache:
            cached_output = CrawlerCache.get(request)
            if cached_output:
                logger.success(f"Cache hit. Returning cached results for {request.url}")
                return cached_output

        # 2. Choose provider via factory
        provider = CrawlerFactory.create(request.provider)

        # 3. Execute crawl
        result = await provider.crawl(request)

        # 4. Save to cache on success
        if result.status == CrawlStatus.SUCCESS and result.pages:
            CrawlerCache.set(request, result)

        logger.success(f"Crawled {len(result.pages)} pages successfully.")
        return result


# Expose a default instance of CrawlerManager
crawler_manager = CrawlerManager()
