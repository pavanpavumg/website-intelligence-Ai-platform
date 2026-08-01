"""
Business Classifier - Module 5's structured business classification.

Extracts Company Name, Industry, Sub Industry, Business Model, Target Audience,
and Country from homepage title, meta description, and H1 tags.
"""

from __future__ import annotations

import json
from html.parser import HTMLParser

import httpx
from loguru import logger
from pydantic import BaseModel, Field

from app.ai.providers.factory import AIProviderFactory

DEFAULT_TIMEOUT_SECONDS = 10.0
MAX_HTML_BYTES = (
    50_000  # homepage only - no need to parse the whole page for title/meta/h1
)


class BusinessProfile(BaseModel):
    """
    Structured profile of a company classified from its homepage content.
    """

    company_name: str = Field(description="The clean, canonical name of the company.")
    industry: str = Field(
        description="Broad industry group (e.g., FinTech, Healthcare, E-Commerce)."
    )
    sub_industry: str = Field(
        description="More specific category (e.g., Online Stock Broking, On-Demand Home Healthcare)."
    )
    business_model: str = Field(
        description="Monetization or operational structure (e.g., B2C commission, Subscription)."
    )
    target_audience: str = Field(
        description="Primary user segment (e.g., Retail investors, Home care patients)."
    )
    country: str = Field(
        description="Main operational country or 'Global' if not specified."
    )
    state: str | None = Field(
        default="Unknown",
        description="Primary state or region of operation."
    )
    city: str | None = Field(
        default="Unknown",
        description="Primary city of operation."
    )


class _HomepageMetaParser(HTMLParser):
    """Extracts <title>, <meta name="description">, and the first <h1> only."""

    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.description = ""
        self.h1 = ""
        self._in_title = False
        self._in_h1 = False
        self._h1_captured = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (attrs_dict.get("name") or attrs_dict.get("property") or "").lower()
            if name in ("description", "og:description") and not self.description:
                self.description = attrs_dict.get("content") or ""
        elif tag == "h1" and not self._h1_captured:
            self._in_h1 = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False
            self._h1_captured = True

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        elif self._in_h1:
            self.h1 += data


class BusinessClassifier:
    def __init__(self, *, timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS) -> None:
        self._timeout_seconds = timeout_seconds

    async def classify(self, url: str) -> BusinessProfile:
        """Returns a structured BusinessProfile. Falls back to domain-name guessing on failure."""
        html = await self._fetch_homepage(url)
        if html is None:
            return self._fallback_profile(url)

        parser = _HomepageMetaParser()
        try:
            parser.feed(html)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Homepage parsing failed for {}: {} - using fallback", url, exc
            )
            return self._fallback_profile(url)

        title, description, h1 = (
            parser.title.strip(),
            parser.description.strip(),
            parser.h1.strip(),
        )
        if not (title or description or h1):
            return self._fallback_profile(url)

        profile = await self._classify_with_llm(title, description, h1)
        if profile is None:
            return self._fallback_profile(url)

        return profile

    async def _fetch_homepage(self, url: str) -> str | None:
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout_seconds, follow_redirects=True
            ) as client:
                response = await client.get(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (compatible; WebsiteIntelligenceBot/1.0)"
                    },
                )
                response.raise_for_status()
                return response.text[:MAX_HTML_BYTES]
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Homepage fetch failed for {}: {} - using fallback", url, exc
            )
            return None

    async def _classify_with_llm(
        self, title: str, description: str, h1: str
    ) -> BusinessProfile | None:
        prompt = (
            "Analyze the company's homepage content below and extract its "
            "canonical profile. You must output a JSON object containing these keys:\n"
            "- 'company_name': The clean name of the company/startup (e.g., 'Groww', 'Tez Health').\n"
            "- 'industry': Broad industry vertical (e.g., 'FinTech', 'Healthcare', 'Enterprise Software').\n"
            "- 'sub_industry': Specific sector/niche (e.g., 'Online Stock Broking', 'On-Demand Home Healthcare').\n"
            "- 'business_model': Monetization/operation type (e.g., 'B2C Commission-based Brokerage', 'B2C Direct-to-Consumer Service').\n"
            "- 'target_audience': Main user segments (e.g., 'Retail Investors', 'Patients needing home nursing or physiotherapy').\n"
            "- 'country': Primary country of operation (e.g., 'India', 'United States', 'Global'). Use local currency references, address details, or domain suffixes to infer this.\n"
            "- 'state': Primary state of operation (e.g., 'Karnataka', 'California') or 'Unknown'.\n"
            "- 'city': Primary city of operation (e.g., 'Bengaluru', 'San Francisco') or 'Unknown'.\n\n"
            f"Title: {title}\n"
            f"Meta description: {description}\n"
            f"H1: {h1}\n\n"
            "Return ONLY a valid JSON object matching the keys above. No markdown formatting (no ```json code blocks), no explanations."
        )
        try:
            provider = AIProviderFactory.create()
            response = await provider.generate(prompt, temperature=0.0)
            text = response.text.strip().strip("```json").strip("```").strip()
            data = json.loads(text)
            return BusinessProfile(**data)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Business classification LLM call failed: {} - using fallback", exc
            )
            return None

    def _fallback_profile(self, url: str) -> BusinessProfile:
        from urllib.parse import urlparse

        try:
            parsed = urlparse(url)
            netloc = parsed.netloc or urlparse(f"//{url}").netloc
            domain = netloc.lower().removeprefix("www.")
        except Exception:  # noqa: BLE001
            domain = "unknown"

        company_name = domain.split(".")[0].replace("-", " ").title()

        # Check domain suffix for country guess
        country = (
            "India" if domain.endswith(".in") or domain.endswith(".co.in") else "Global"
        )

        return BusinessProfile(
            company_name=company_name,
            industry="General Business",
            sub_industry="General Services",
            business_model="Unknown",
            target_audience="General Public",
            country=country,
            state="Unknown",
            city="Unknown",
        )
