import hashlib

from loguru import logger

from app.services.storage import CACHE, storage

from .models import CrawlRequest, CrawlResult


class CrawlerCache:
    """
    Cache layer for crawler outputs, persisting results to storage/cache.
    """
    
    @staticmethod
    def _generate_key(request: CrawlRequest) -> str:
        input_str = f"{request.url}_{request.strategy}_{request.max_pages}_{request.follow_links}_{request.include_subdomains}_{request.provider}"
        return hashlib.md5(input_str.encode("utf-8")).hexdigest()

    @classmethod
    def get(cls, request: CrawlRequest) -> CrawlResult | None:
        key = cls._generate_key(request)
        cache_path = CACHE / f"crawl_{key}.json"
        
        if cache_path.exists():
            try:
                logger.info(f"Cache hit for crawl target: {request.url}")
                result = storage.load_model(cache_path, CrawlResult)
                
                # Auto-invalidate caches from crawler version < 3 or with incorrect options
                if (
                    getattr(result, "crawler_version", 1) < 3
                    or not result.firecrawl_options
                    or result.firecrawl_options.get("only_main_content") is not False
                ):
                    logger.warning(f"Cache invalidated for {request.url} due to old crawler version or options.")
                    return None
                
                return result
            except Exception as e:
                logger.warning(f"Failed to load crawl cache: {e}")
                
        return None

    @classmethod
    def set(cls, request: CrawlRequest, result: CrawlResult) -> None:
        key = cls._generate_key(request)
        cache_path = CACHE / f"crawl_{key}.json"
        try:
            storage.save_model(cache_path, result)
            logger.info(f"Cached crawl results to {cache_path}")
        except Exception as e:
            logger.error(f"Failed to save crawl cache: {e}")
