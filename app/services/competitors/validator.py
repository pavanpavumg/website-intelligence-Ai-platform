"""
Competitor validator - v2.
"""

from collections import OrderedDict
from urllib.parse import urlparse

from .enums import CompetitorType
from .llm import GeminiCompetitorLLM
from .models import Competitor
from .providers.models import SearchCandidate

BLOCKLIST_DOMAINS = frozenset(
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
        "substack.com",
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
        "investopedia.com",
        "bloomberg.com",
        "reuters.com",
        "cnbc.com",
        "forbes.com",
        "yahoo.com",
        "marketwatch.com",
        "businesswire.com",
        "prnewswire.com",
        "researchandmarkets.com",
        "kenresearch.com",
        "insightaceanalytic.com",
        "custommarketinsights.com",
        "grandviewresearch.com",
        "reportsanddata.com",
        "verifiedmarketresearch.com",
        "alliedmarketresearch.com",
        "marketresearchfuture.com",
        "mordorintelligence.com",
        "emergenresearch.com",
    }
)


class CompetitorValidator:
    """
    Validates raw search candidates.
    """

    def __init__(self):
        self.llm = GeminiCompetitorLLM()

    def _normalize_domain(self, url: str) -> str:
        if not url or " " in url:
            return ""
        try:
            netloc = urlparse(url).netloc or urlparse(f"//{url}").netloc
            domain = netloc.lower().removeprefix("www.")
        except Exception:  # noqa: BLE001
            return ""
        return domain

    def _is_blocklisted(self, domain: str) -> bool:
        return any(domain == d or domain.endswith(f".{d}") for d in BLOCKLIST_DOMAINS)

    def _is_blog_or_report_url(self, url: str) -> bool:
        path = url.lower()
        path_segments = [
            "/blog/",
            "/blogs/",
            "/news/",
            "/press/",
            "/wiki/",
            "/report/",
            "/reports/",
            "/review/",
            "/reviews/",
            "/article/",
            "/articles/",
        ]
        return any(segment in path for segment in path_segments)

    def _remove_duplicates(
        self,
        candidates: list[SearchCandidate],
    ) -> list[SearchCandidate]:
        unique = OrderedDict()
        for candidate in candidates:
            domain = self._normalize_domain(str(candidate.url))
            if domain and domain not in unique:
                unique[domain] = candidate
        return list(unique.values())

    def _remove_self(
        self,
        target_domain: str,
        candidates: list[SearchCandidate],
    ) -> list[SearchCandidate]:
        cleaned_target = target_domain.lower().removeprefix("www.")
        return [
            c
            for c in candidates
            if cleaned_target not in self._normalize_domain(str(c.url))
        ]

    def _similarity(self, s1: str | None, s2: str | None) -> float:
        if not s1 or not s2:
            return 0.0
        w1 = set(str(s1).lower().split())
        w2 = set(str(s2).lower().split())
        if not w1 or not w2:
            return 0.0
        return len(w1.intersection(w2)) / len(w1.union(w2))

    async def validate(
        self,
        target: str,
        candidates: list[SearchCandidate],
        location: str | None = None,
        max_results: int = 10,
    ) -> list[Competitor]:
        # Extract target domain for filtering self
        target_domain = self._normalize_domain(target)

        # 1. Clean and filter candidates
        filtered_candidates = []
        for c in candidates:
            url_str = str(c.url)
            domain = self._normalize_domain(url_str)
            if not domain:
                continue
            if target_domain and target_domain in domain:
                continue
            if self._is_blocklisted(domain):
                continue
            if self._is_blog_or_report_url(url_str):
                continue
            filtered_candidates.append(c)

        # 2. Remove duplicate candidates by domain name
        deduped = self._remove_duplicates(filtered_candidates)

        if not deduped:
            return []

        # 3. Retrieve target profile for similarity checks
        from app.services.competitors.providers.business_classifier import (
            BusinessProfile,
        )

        profile = await self.llm._classifier.classify(target)
        if (
            not profile
            or not hasattr(profile, "industry")
            or not isinstance(profile, BusinessProfile)
        ):
            # Construct fallback profile locally
            from urllib.parse import urlparse

            try:
                parsed = urlparse(target)
                netloc = parsed.netloc or urlparse(f"//{target}").netloc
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

        # 4. LLM validation step
        llm_result = await self.llm.validate(
            target,
            [
                {
                    "name": c.title,
                    "domain": str(c.url),
                    "description": c.snippet,
                }
                for c in deduped
            ],
            location=location,
            max_results=max_results,
        )

        competitors_with_scores = []
        for item in llm_result["competitors"]:
            try:
                comp_type = CompetitorType(item.get("type", "direct"))
            except ValueError:
                comp_type = CompetitorType.DIRECT

            # Compute similarities
            industry_sim = self._similarity(item.get("industry"), profile.industry)
            country_sim = self._similarity(item.get("country"), profile.country)
            service_sim = self._similarity(
                item.get("sub_industry"), profile.sub_industry
            )
            bm_sim = self._similarity(
                item.get("business_model"), profile.business_model
            )
            confidence = item.get("confidence", 0.90)

            # Combined score: 20% weight on each of the 5 criteria
            score = (
                (industry_sim * 0.2)
                + (country_sim * 0.2)
                + (service_sim * 0.2)
                + (bm_sim * 0.2)
                + (confidence * 0.2)
            )

            comp = Competitor(
                name=item["name"],
                domain=item["domain"],
                competitor_type=comp_type,
                confidence=confidence,
                description=item.get("description", ""),
                location=item.get("country") or location,
            )
            competitors_with_scores.append((comp, score))

        # Sort by similarity score descending
        competitors_with_scores.sort(key=lambda x: x[1], reverse=True)
        return [c[0] for c in competitors_with_scores]
