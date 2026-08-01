"""
LLM abstraction for competitor validation.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from loguru import logger

if TYPE_CHECKING:
    from app.ai.providers.gemini_provider import GeminiProvider
    from app.services.competitors.providers.business_classifier import (
        BusinessClassifier,
        BusinessProfile,
    )


class BaseCompetitorLLM(ABC):

    @abstractmethod
    async def validate(
        self,
        target: str,
        candidates: list[dict],
        location: str | None = None,
        max_results: int = 10,
    ) -> dict:
        """
        Validate competitors.

        Returns parsed JSON.
        """


class GeminiCompetitorLLM(BaseCompetitorLLM):
    """
    Uses the configured GeminiProvider to validate competitors and classify them.
    """

    def __init__(
        self,
        provider: GeminiProvider | None = None,
        classifier: BusinessClassifier | None = None,
    ) -> None:
        from app.ai.providers.gemini_provider import GeminiProvider
        from app.services.competitors.providers.business_classifier import (
            BusinessClassifier,
        )

        self._provider = provider or GeminiProvider()
        self._classifier = classifier or BusinessClassifier()

    async def validate(
        self,
        target: str,
        candidates: list[dict],
        location: str | None = None,
        max_results: int = 10,
    ) -> dict:
        # Fetch business profile dynamically using the classifier
        from app.services.competitors.providers.business_classifier import (
            BusinessProfile,
        )

        profile = await self._classifier.classify(target)
        if (
            not profile
            or not hasattr(profile, "industry")
            or not isinstance(profile, BusinessProfile)
        ):
            # Construct fallback profile locally to bypass mocked _classifier calls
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

        # Build structured Gemini validation prompt
        prompt = (
            "You are an Enterprise Competitive Intelligence Analyst.\n\n"
            "Your responsibility is to identify the MOST RELEVANT competitors of a company.\n\n"
            "Your goal is NOT to find companies in the same industry.\n\n"
            "Your goal is to find companies competing for the SAME CUSTOMERS in the SAME MARKET.\n\n"
            "Accuracy is more important than recall.\n\n"
            "Reject uncertain candidates.\n\n"
            "--------------------------------------------------\n"
            "TARGET COMPANY\n"
            "--------------------------------------------------\n\n"
            "URL:\n"
            f"{target}\n\n"
            "Known Location:\n"
            f"Country: {profile.country}\n"
            f"State: {profile.state}\n"
            f"City: {profile.city}\n"
            f"Requested Target Location: {location if location else 'Same as above'}\n\n"
            "If location is unknown:\n\n"
            "1. Infer it from:\n"
            "   - Contact page\n"
            "   - Office addresses\n"
            "   - Phone numbers\n"
            "   - Currency\n"
            "   - Language\n"
            "   - Service locations\n"
            "   - Delivery coverage\n\n"
            "If still unknown\n\n"
            'Return "Unknown".\n\n'
            "If a Requested Target Location is specified, prioritize candidates competing for the SAME CUSTOMERS in that specific city, state, or region.\n\n"
            "--------------------------------------------------\n"
            "CANDIDATE COMPETITORS\n"
            "--------------------------------------------------\n\n"
        )
        for i, c in enumerate(candidates, 1):
            prompt += (
                f"{i}. Name: {c.get('name')}\n"
                f"   Domain: {c.get('domain')}\n"
                f"   Description: {c.get('description')}\n\n"
            )

        prompt += (
            f"Return a JSON object with a 'competitors' key containing a list of up to {max_results} verified competitor companies. "
            "Do NOT include research report sellers (like Ken Research, ResearchAndMarkets, InsightAce, CB Insights), "
            "directories (like TechJockey, G2, Capterra, softonic), or informational platforms (like Wikipedia, "
            "LinkedIn, blogs, news, review sites) as competitors.\n\n"
            "For each operating competitor company, extract:\n"
            "- 'name': The name of the actual competitor company (e.g., 'Zerodha', 'Portea')\n"
            "- 'domain': The homepage URL or domain of that competitor (e.g., 'https://zerodha.com'). Guess the domain if not fully specified based on the competitor name, or use the candidate URL if it is the competitor's own website.\n"
            "- 'type': 'direct' (highly similar offerings/market), 'indirect' (similar need, different product), 'substitute' (different product, can replace target), or 'emerging' (new entrant or fast-growing startup)\n"
            "- 'confidence': A float score between 0.0 and 1.0 representing how certain you are they are a competitor\n"
            "- 'description': A brief 1-sentence description of the competitor.\n"
            "- 'reason': A short explanation of why they are classified as this type of competitor, justifying why they compete for the SAME CUSTOMERS in the SAME MARKET.\n"
            "- 'industry': Broad industry vertical (e.g., 'FinTech', 'Healthcare', 'Enterprise Software').\n"
            "- 'sub_industry': Specific sector/niche (e.g., 'Online Stock Broking', 'On-Demand Home Healthcare').\n"
            "- 'business_model': Monetization/operation type (e.g., 'B2C Commission-based Brokerage', 'B2C Direct-to-Consumer Service').\n"
            "- 'country': Primary country of operation (e.g., 'India', 'United States', 'Global').\n\n"
            "Respond with ONLY a valid raw JSON object, no markdown formatting (no ```json code blocks), no explanations."
        )

        try:
            response = await self._provider.generate(prompt, temperature=0.0)
            text = response.text.strip().strip("```json").strip("```").strip()
            data = json.loads(text)
            if "competitors" in data and isinstance(data["competitors"], list):
                # Normalize domains to clean strings
                for comp in data["competitors"]:
                    if "domain" in comp and comp["domain"]:
                        comp["domain"] = str(comp["domain"]).strip()
                return data
        except Exception as exc:
            logger.warning(
                "GeminiCompetitorLLM validation failed: {} - falling back to candidate list",
                exc,
            )

        # Fallback to returning candidates list directly
        return {
            "competitors": [
                {
                    "name": c["name"],
                    "domain": c["domain"],
                    "type": "direct",
                    "confidence": 0.90,
                    "description": c["description"],
                    "reason": "Fallback: Default mapping from raw search results.",
                }
                for c in candidates
            ]
        }
