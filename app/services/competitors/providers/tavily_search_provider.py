"""
Tavily search provider.
"""

from __future__ import annotations

import time
import httpx
from pydantic import HttpUrl, TypeAdapter
from loguru import logger

from app.config import settings
from app.services.competitors.models import CompetitorDiscoveryRequest
from .base import BaseSearchProvider
from .models import SearchCandidate, SearchResponse


class TavilySearchProvider(BaseSearchProvider):
    """
    Tavily search provider using REST API.
    """

    @property
    def provider_name(self) -> str:
        return "tavily-search"

    async def search(
        self,
        request: CompetitorDiscoveryRequest,
    ) -> SearchResponse:
        start_time = time.perf_counter()
        
        api_key = settings.TAVILY_API_KEY.get_secret_value() if hasattr(settings.TAVILY_API_KEY, "get_secret_value") else settings.TAVILY_API_KEY
        if not api_key:
            logger.warning("TAVILY_API_KEY is not configured. Falling back to empty search response.")
            return SearchResponse(
                query=str(request.target_url),
                provider=self.provider_name,
                duration_seconds=time.perf_counter() - start_time,
                candidates=[],
                success=False
            )

        query = f"competitors and alternatives to {request.target_url}"
        
        payload = {
            "api_key": api_key,
            "query": query,
            "search_depth": "basic",
            "include_answer": False,
            "max_results": request.max_results,
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post("https://api.tavily.com/search", json=payload)
                response.raise_for_status()
                data = response.json()
                
            candidates = []
            results = data.get("results", [])
            for idx, res in enumerate(results):
                try:
                    title = res.get("title", "") or "Search Candidate"
                    url_str = res.get("url", "")
                    if not url_str:
                        continue
                    # Normalize and validate URL
                    url = TypeAdapter(HttpUrl).validate_python(url_str)
                    snippet = res.get("content", "") or ""
                    
                    candidates.append(
                        SearchCandidate(
                            title=title,
                            url=url,
                            snippet=snippet,
                            rank=idx + 1
                        )
                    )
                except Exception as parse_err:
                    logger.warning(f"Failed to parse Tavily candidate: {parse_err}")
                    continue

            return SearchResponse(
                query=query,
                candidates=candidates,
                provider=self.provider_name,
                duration_seconds=time.perf_counter() - start_time,
                success=True
            )
            
        except Exception as exc:
            logger.error(f"Tavily search request failed: {exc}")
            return SearchResponse(
                query=query,
                candidates=[],
                provider=self.provider_name,
                duration_seconds=time.perf_counter() - start_time,
                success=False
            )
