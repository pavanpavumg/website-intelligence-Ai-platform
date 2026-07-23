from loguru import logger
from .models import CrawlRequest, CrawlResult
from .base import BaseCrawlerProvider
from .firecrawl import FirecrawlProvider
from .crawl4ai import Crawl4AIProvider
from .cache import CrawlerCache
from .enums import CrawlStatus


class CrawlerManager:
    """
    Manager that acts as the entrypoint for web crawling services,
    handling caching and provider selection.
    """
    
    def __init__(self):
        self.providers: dict[str, BaseCrawlerProvider] = {
            "firecrawl": FirecrawlProvider(),
            "crawl4ai": Crawl4AIProvider()
        }

    async def crawl(self, request: CrawlRequest, bypass_cache: bool = False) -> CrawlResult:
        """
        Orchestrate crawling using cache check and provider execution.
        """
        # 1. Check cache first if not bypassed
        if not bypass_cache and request.use_cache:
            cached_output = CrawlerCache.get(request)
            if cached_output:
                return cached_output
                
        # 2. Get provider
        provider_name = request.provider.lower()
        if provider_name not in self.providers:
            logger.warning(f"Unsupported crawler provider: '{provider_name}'. Defaulting to 'firecrawl'.")
            provider_name = "firecrawl"
            
        provider = self.providers[provider_name]
        
        # 3. Execute crawl
        result = await provider.crawl(request)
        
        # 4. Save to cache on success
        if result.status == CrawlStatus.SUCCESS and result.pages:
            CrawlerCache.set(request, result)
            
        return result


# Expose a default instance of CrawlerManager
crawler_manager = CrawlerManager()
