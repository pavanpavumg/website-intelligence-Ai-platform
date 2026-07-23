import hashlib
from pathlib import Path
from loguru import logger
from app.services.storage import storage, CACHE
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
                return storage.load_model(cache_path, CrawlResult)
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
