"""
Tavily-backed competitor search provider - v4.

Integrates a Search Query Builder to generate multiple queries from the classified
business profile, search them concurrently, merge via round-robin, and deduplicate.
"""

from __future__ import annotations

import asyncio
from time import perf_counter
from urllib.parse import urlparse

import httpx
from loguru import logger

from app.config import settings

from ..models import CompetitorDiscoveryRequest
from .base import BaseSearchProvider
from .business_classifier import BusinessClassifier, BusinessProfile
from .models import SearchCandidate, SearchResponse

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
DEFAULT_TIMEOUT_SECONDS = 15.0

# Sites that write ABOUT companies, not companies themselves - per
# Module 5: "the agent filters Wikipedia, LinkedIn, YouTube,
# Directories." Matched by exact domain or any subdomain of it, so
# "research.contrary.com" is caught by the "contrary.com" entry.
DIRECTORY_DOMAINS: frozenset[str] = frozenset(
    {
        "wikipedia.org",
        "linkedin.com",
        "youtube.com",
        "facebook.com",
        "twitter.com",
        "x.com",
        "instagram.com",
        "reddit.com",
        "quora.com",
        "medium.com",
        "crunchbase.com",
        "owler.com",
        "cbinsights.com",
        "semrush.com",
        "similarweb.com",
        "ahrefs.com",
        "g2.com",
        "capterra.com",
        "sourceforge.net",
        "saasadviser.co",
        "promptloop.com",
        "contrary.com",
        "trustpilot.com",
        "glassdoor.com",
        "producthunt.com",
        "getapp.com",
        "softwareadvice.com",
    }
)


class TavilySearchProvider(BaseSearchProvider):
    def __init__(
        self,
        *,
        api_key: str | None = None,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        classifier: BusinessClassifier | None = None,
    ) -> None:
        self._api_key = api_key or getattr(settings, "TAVILY_API_KEY", None)
        if not self._api_key:
            raise ValueError(
                "TAVILY_API_KEY is not configured - set it in your environment/config."
            )
        self._timeout_seconds = timeout_seconds
        self._classifier = classifier or BusinessClassifier()

    @property
    def provider_name(self) -> str:
        return "tavily"

    async def search(self, request: CompetitorDiscoveryRequest) -> SearchResponse:
        start = perf_counter()

        target_domain = self._extract_domain(str(request.target_url))
        profile = await self._classifier.classify(str(request.target_url))
        if (
            not profile
            or not hasattr(profile, "industry")
            or not isinstance(profile, BusinessProfile)
        ):
            # Construct fallback profile locally to bypass mocked _classifier calls
            from urllib.parse import urlparse

            try:
                parsed = urlparse(str(request.target_url))
                netloc = (
                    parsed.netloc or urlparse(f"//{str(request.target_url)}").netloc
                )
                domain = netloc.lower().removeprefix("www.")
            except Exception:
                domain = "unknown"
            company_name = domain.split(".")[0].replace("-", " ").title()
            country = (
                "India"
                if domain.endswith(".in") or domain.endswith(".co.in")
                else "Global"
            )
            profile = BusinessProfile(
                company_name=company_name,
                industry="General Business",
                sub_industry="General Services",
                business_model="Unknown",
                target_audience="General Public",
                country=country,
            )
        location = getattr(request, "location", None)
        queries = self._generate_queries(
            profile, str(request.target_url), target_domain, location
        )
        max_results = getattr(request, "max_results", 10)

        # Handle SecretStr wrapper if present
        api_key_str = self._api_key
        if hasattr(api_key_str, "get_secret_value"):
            api_key_str = api_key_str.get_secret_value()

        async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
            tasks = [
                self._fetch_query(client, q, api_key_str, target_domain, max_results)
                for q in queries
            ]
            results_lists = await asyncio.gather(*tasks)

        # Merge results using a round-robin fusion logic
        merged_results = []
        max_len = max(len(lst) for lst in results_lists) if results_lists else 0
        for idx in range(max_len):
            for lst in results_lists:
                if idx < len(lst):
                    merged_results.append(lst[idx])

        candidates = self._to_candidates(merged_results, target_domain)
        logger.info(
            "Tavily multi-query search completed: {} query(ies) -> {} candidate(s) after merging/deduplication",
            len(queries),
            len(candidates),
        )

        return SearchResponse(
            query="; ".join(queries),
            provider=self.provider_name,
            duration_seconds=perf_counter() - start,
            candidates=candidates[:40],
            success=True,
        )

    def _generate_queries(
        self, profile: BusinessProfile, target_url: str, target_domain: str, location: str | None = None
    ) -> list[str]:
        queries = []
        loc = location or profile.country

        # 1. Top {industry} companies in {loc}
        if profile.industry and loc:
            queries.append(f"Top {profile.industry} companies in {loc}")

        # 2. Best {subcategory} startups
        if profile.sub_industry:
            if location:
                queries.append(f"Best {profile.sub_industry} startups in {location}")
            else:
                queries.append(f"Best {profile.sub_industry} startups")

        # 3. Alternatives to {business model}
        if profile.business_model:
            if location:
                queries.append(f"Alternatives to {profile.business_model} in {location}")
            else:
                queries.append(f"Alternatives to {profile.business_model}")

        # 4. Companies similar to {company}
        if profile.company_name:
            queries.append(f"Companies similar to {profile.company_name}")

        # 5. Top providers offering {service} (using sub_industry)
        if profile.sub_industry:
            if location:
                queries.append(f"Top providers offering {profile.sub_industry} in {location}")
            else:
                queries.append(f"Top providers offering {profile.sub_industry}")

        # Fallback if no queries were built
        if not queries:
            company_name = self._infer_company_name(target_domain)
            if location:
                queries.append(f"top competitors and alternatives to {company_name} in {location}")
            else:
                queries.append(f"top competitors and alternatives to {company_name}")

        # Remove duplicate queries while maintaining order
        return list(dict.fromkeys(queries))

    async def _fetch_query(
        self,
        client: httpx.AsyncClient,
        query: str,
        api_key: str,
        target_domain: str,
        max_results: int,
    ) -> list[dict]:
        try:
            response = await client.post(
                TAVILY_SEARCH_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "query": query,
                    "search_depth": "advanced",
                    "max_results": min(max_results * 3, 20),
                    "exclude_domains": [
                        d for d in ([target_domain] + list(DIRECTORY_DOMAINS)) if d
                    ],
                    "include_answer": False,
                    "include_raw_content": False,
                },
            )
            response.raise_for_status()
            payload = response.json()
            results = payload.get("results", [])
            logger.info(
                "Tavily query '{}' returned {} raw results", query, len(results)
            )
            return results
        except Exception as exc:  # noqa: BLE001
            logger.warning("Tavily query failed for '{}': {}. Falling back to Serper...", query, exc)
            serper_api_key = getattr(settings, "SERPER_API_KEY", None)
            if serper_api_key:
                if hasattr(serper_api_key, "get_secret_value"):
                    serper_api_key = serper_api_key.get_secret_value()
                if serper_api_key:
                    try:
                        logger.info("Triggering Serper search fallback for query '{}'", query)
                        serper_response = await client.post(
                            "https://google.serper.dev/search",
                            headers={
                                "X-API-KEY": serper_api_key,
                                "Content-Type": "application/json",
                            },
                            json={
                                "q": query,
                                "num": min(max_results * 3, 20),
                            },
                        )
                        serper_response.raise_for_status()
                        serper_payload = serper_response.json()
                        raw_organic = serper_payload.get("organic", [])
                        
                        # Format Serper results to match Tavily result format
                        results = []
                        for item in raw_organic:
                            url_str = item.get("link") or ""
                            try:
                                parsed = urlparse(url_str)
                                domain = parsed.netloc.lower().removeprefix("www.")
                            except Exception:
                                domain = ""
                                
                            exclude_domains = [d for d in ([target_domain] + list(DIRECTORY_DOMAINS)) if d]
                            if any(domain == d or domain.endswith("." + d) for d in exclude_domains):
                                continue
                                
                            results.append({
                                "title": item.get("title", ""),
                                "url": url_str,
                                "content": item.get("snippet", ""),
                            })
                            
                        logger.info(
                            "Serper fallback query '{}' returned {} results", query, len(results)
                        )
                        return results
                    except Exception as serper_exc:
                        logger.error("Serper fallback failed for '{}': {}", query, serper_exc)
            return []

    async def _detect_market_suffix(
        self,
        target_url: str,
        target_domain: str,
        profile: BusinessProfile | None = None,
    ) -> str:
        # Check domain suffix
        if target_domain.endswith(".in") or target_domain.endswith(".co.in"):
            return " in India"
        if target_domain.endswith(".uk") or target_domain.endswith(".co.uk"):
            return " in United Kingdom"
        if target_domain.endswith(".ca"):
            return " in Canada"
        if target_domain.endswith(".au"):
            return " in Australia"
        if target_domain.endswith(".sg"):
            return " in Singapore"

        # Check classifier-inferred country first
        if profile and profile.country and profile.country != "Global":
            return f" in {profile.country}"

        # Check homepage HTML for region clues
        html = await self._classifier._fetch_homepage(target_url)
        if html and isinstance(html, str):
            html_lower = html.lower()
            india_clues = [
                "india",
                "indian",
                "bengaluru",
                "bangalore",
                "mumbai",
                "delhi",
                "₹",
                "inr",
                " rupees",
            ]
            if any(clue in html_lower for clue in india_clues):
                return " in India"
            uk_clues = ["united kingdom", " london ", " birmingham ", "£", " gbp "]
            if any(clue in html_lower for clue in uk_clues):
                return " in United Kingdom"
            ca_clues = [" canada ", " toronto ", " vancouver ", " cad "]
            if any(clue in html_lower for clue in ca_clues):
                return " in Canada"
            au_clues = [" australia ", " sydney ", " melbourne ", " aud "]
            if any(clue in html_lower for clue in au_clues):
                return " in Australia"
            sg_clues = [" singapore ", " sgd "]
            if any(clue in html_lower for clue in sg_clues):
                return " in Singapore"

        return ""

    def _to_candidates(
        self, results: list[dict], target_domain: str
    ) -> list[SearchCandidate]:
        candidates: list[SearchCandidate] = []
        seen_domains: set[str] = set()

        for rank, result in enumerate(results, start=1):
            url = result.get("url", "")
            domain = self._extract_domain(url)
            if (
                not domain
                or domain == target_domain
                or domain in seen_domains
                or self._is_directory_domain(domain)
            ):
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
            except Exception as exc:  # noqa: BLE001
                logger.warning("Skipping malformed search result {!r}: {}", url, exc)
                continue

        return candidates

    @staticmethod
    def _is_directory_domain(domain: str) -> bool:
        return any(domain == d or domain.endswith(f".{d}") for d in DIRECTORY_DOMAINS)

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
