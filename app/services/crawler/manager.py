from app.utils.logger import get_logger
from app.services.crawler.factory import CrawlerFactory
from app.services.crawler.models import CrawlRequest, CrawlResult
from app.services.crawler.cache import CrawlerCache
from app.services.crawler.enums import CrawlStatus

logger = get_logger("CrawlerManager")


class CrawlerManager:
    async def crawl(
        self,
        request: CrawlRequest,
        bypass_cache: bool = False,
    ) -> CrawlResult:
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
