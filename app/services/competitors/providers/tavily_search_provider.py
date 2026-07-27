"""
Tavily-backed competitor search provider.

Matches the real SearchCandidate(title, url, snippet, rank) /
SearchResponse(query, provider, duration_seconds, candidates, success)
models — same shape MockSearchProvider already returns, so this is a
drop-in replacement, not a new interface.
"""

from __future__ import annotations

from time import perf_counter
from urllib.parse import urlparse

import httpx
from loguru import logger

from app.config import settings

from ..models import CompetitorDiscoveryRequest
from .base import BaseSearchProvider
from .models import SearchCandidate, SearchResponse

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
DEFAULT_TIMEOUT_SECONDS = 15.0


class TavilySearchProvider(BaseSearchProvider):
    """Real competitor search backed by the Tavily API."""

    def __init__(self, *, api_key: str | None = None, timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS) -> None:
        self._api_key = api_key or getattr(settings, "TAVILY_API_KEY", None)
        if not self._api_key:
            raise ValueError(
                "TAVILY_API_KEY is not configured — set it in your environment/config."
            )
        self._timeout_seconds = timeout_seconds

    @property
    def provider_name(self) -> str:
        return "tavily"

    async def search(self, request: CompetitorDiscoveryRequest) -> SearchResponse:
        start = perf_counter()

        target_domain = self._extract_domain(str(request.target_url))
        company_name = self._infer_company_name(target_domain)
        query = f"top competitors and alternatives to {company_name}"
        max_results = getattr(request, "max_results", 10)

        # Handle SecretStr wrapper if present
        api_key_str = self._api_key
        if hasattr(api_key_str, "get_secret_value"):
            api_key_str = api_key_str.get_secret_value()

        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            response = await client.post(
                TAVILY_SEARCH_URL,
                headers={
                    "Authorization": f"Bearer {api_key_str}",
                    "Content-Type": "application/json",
                },
                json={
                    "query": query,
                    "search_depth": "advanced",
                    "max_results": min(max_results * 2, 20),  # over-fetch; self/dup filtering below trims it
                    "exclude_domains": [target_domain] if target_domain else [],
                    "include_answer": False,
                    "include_raw_content": False,
                },
            )
            response.raise_for_status()
            payload = response.json()

        candidates = self._to_candidates(payload.get("results", []), target_domain)
        logger.info(
            "Tavily search for '{}': {} raw result(s) -> {} candidate(s) after filtering",
            query,
            len(payload.get("results", [])),
            len(candidates),
        )

        return SearchResponse(
            query=query,
            provider=self.provider_name,
            duration_seconds=perf_counter() - start,
            candidates=candidates[:max_results],
            success=True,
        )

    def _to_candidates(self, results: list[dict], target_domain: str) -> list[SearchCandidate]:
        candidates: list[SearchCandidate] = []
        seen_domains: set[str] = set()

        for rank, result in enumerate(results, start=1):
            url = result.get("url", "")
            domain = self._extract_domain(url)
            if not domain or domain == target_domain or domain in seen_domains:
                continue
            seen_domains.add(domain)

            try:
                candidates.append(
                    SearchCandidate(
                        title=result.get("title", domain),
                        url=url,
                        snippet=(result.get("content") or "")[:300],
                        rank=rank,
                    )
                )
            except Exception as exc:  # noqa: BLE001 - Pydantic HttpUrl validation can reject odd URLs
                logger.warning("Skipping malformed search result {!r}: {}", url, exc)
                continue

        return candidates

    @staticmethod
    def _extract_domain(url: str) -> str:
        if not url or " " in url:
            return ""
        try:
            netloc = urlparse(url).netloc or urlparse(f"//{url}").netloc
            domain = netloc.lower().removeprefix("www.")
        except Exception:  # noqa: BLE001
            return ""
        if "." not in domain or domain.endswith("."):
            return ""
        return domain

    @staticmethod
    def _infer_company_name(domain: str) -> str:
        if not domain:
            return ""
        name = domain.split(".")[0]
        return name.replace("-", " ").title()
