import asyncio
import time
from typing import Protocol

from app.services.crawler.cache import CrawlerCache
from app.services.crawler.enums import CrawlStatus
from app.services.crawler.factory import CrawlerFactory
from app.services.crawler.models import CrawlRequest, CrawlResult
from app.utils.logger import get_logger

logger = get_logger("CrawlerManager")


class CrawlProviderError(Exception):
    """Exception raised when a crawler provider fails or returns invalid output."""


class CrawlInput(Protocol):
    url: str
    max_pages: int
    follow_links: bool
    provider: str
    strategy: str
    use_cache: bool


class CrawlerManager:

    def __init__(self, factory: CrawlerFactory = None):
        self.factory = factory or CrawlerFactory()
        self._locks: dict[str, asyncio.Lock] = {}
        self._locks_lock = asyncio.Lock()

    async def _get_url_lock(self, url: str) -> asyncio.Lock:
        async with self._locks_lock:
            if url not in self._locks:
                self._locks[url] = asyncio.Lock()
            return self._locks[url]

    async def crawl(
        self,
        request: CrawlRequest | CrawlInput | str,
        bypass_cache: bool = False,
    ) -> CrawlResult:
        # Normalize CrawlInput or str to CrawlRequest if needed (avoids circular imports)
        if isinstance(request, str):
            request = CrawlRequest(
                url=request,
                max_pages=50,
                follow_links=True,
                provider="firecrawl",
                strategy="full_site",
                use_cache=True
            )
        elif not isinstance(request, CrawlRequest):
            request = CrawlRequest(
                url=request.url,
                max_pages=getattr(request, "max_pages", 50),
                follow_links=getattr(request, "follow_links", True),
                provider=getattr(request, "provider", "firecrawl"),
                strategy=getattr(request, "strategy", "full_site"),
                use_cache=getattr(request, "use_cache", True)
            )

        url_str = str(request.url)
        lock = await self._get_url_lock(url_str)

        async with lock:
            logger.info(f"Starting crawl for {request.url}")

            # 1. Cache lookup
            if not bypass_cache and request.use_cache:
                cached_output = CrawlerCache.get(request)
                if cached_output:
                    logger.success(f"Cache hit. Returning cached results for {request.url}")
                    return cached_output

            # 2. Choose provider via factory
            provider = self.factory.create(request.provider)

            # 3. Execute crawl with retries, timeouts, and metrics
            start = time.perf_counter()
            result = None
            last_error = None
            
            for attempt in range(3):
                try:
                    result = await asyncio.wait_for(
                        provider.crawl(request),
                        timeout=60
                    )
                    
                    # 4. Validate Provider Output
                    if result is None:
                        raise CrawlProviderError("Crawler returned None.")
                    if result.status is None:
                        raise CrawlProviderError("Invalid crawler response.")
                        
                    # Verify target domain consistency & check for third-party checkout contamination
                    if result.pages:
                        from urllib.parse import urlparse
                        try:
                            resolved_url = result.pages[0].url
                            requested_domain = urlparse(str(request.url)).netloc.lower().removeprefix("www.")
                            resolved_domain = urlparse(str(resolved_url)).netloc.lower().removeprefix("www.")
                            
                            # Subdomain/domain redirect compatibility
                            domains_match = (
                                resolved_domain == requested_domain
                                or resolved_domain.endswith("." + requested_domain)
                                or requested_domain.endswith("." + resolved_domain)
                            )
                            
                            page_title = result.pages[0].title or ""
                            page_html = result.pages[0].html or ""
                            
                            third_party_clues = ["razorpay checkout", "stripe checkout", "paypal checkout"]
                            is_third_party = any(clue in page_title.lower() for clue in third_party_clues)
                            
                            if not domains_match:
                                raise CrawlProviderError(
                                    f"Crawl resolved to inconsistent domain: '{resolved_domain}' (expected target: '{requested_domain}')"
                                )
                            if is_third_party:
                                raise CrawlProviderError(
                                    f"Crawl returned third-party payment checkout widget (title: '{page_title}')"
                                )
                        except Exception as parse_exc:
                            if isinstance(parse_exc, CrawlProviderError):
                                raise
                            logger.warning(f"Cache contamination checks skipped due to: {parse_exc}")
                    break
                except Exception as exc:
                    last_error = exc
                    logger.warning(
                        f"Crawl attempt {attempt + 1} failed for {request.url}: {exc}. Retrying..."
                    )
                    if attempt == 2:
                        logger.exception(
                            "Crawler failed after all retries",
                            extra={
                                "url": request.url,
                                "provider": request.provider,
                            },
                        )
                        raise
                    await asyncio.sleep(2 ** attempt)

            elapsed = time.perf_counter() - start
            logger.info(f"Crawl finished in {elapsed:.2f}s")

            # 5. Save to cache on success
            if result.status == CrawlStatus.SUCCESS and result.pages:
                CrawlerCache.set(request, result)

            logger.success(f"Crawled {len(result.pages)} pages successfully.")
            return result


# Expose a default instance of CrawlerManager
crawler_manager = CrawlerManager()
