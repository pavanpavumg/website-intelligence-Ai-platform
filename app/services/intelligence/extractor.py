"""
Website content extraction service.

Transforms raw Firecrawl responses into WebsiteSnapshot models.
"""

from __future__ import annotations

from urllib.parse import urlparse

from bs4 import BeautifulSoup
from loguru import logger

from app.services.intelligence.models import (
    SEOData,
    WebsiteSnapshot,
)

from .exceptions import ExtractionException


class ContentExtractor:
    """
    Converts crawler output into a normalized WebsiteSnapshot.

    Responsibilities
    ----------------
    ✓ Normalize HTML
    ✓ Extract plain text
    ✓ Extract metadata
    ✓ Extract headings
    ✓ Extract navigation
    ✓ Extract structured data

    Does NOT
    --------
    ✗ Detect technologies
    ✗ Extract business features
    ✗ Score SEO
    ✗ Call LLMs
    """

    async def extract(
        self,
        crawl_result: dict,
    ) -> WebsiteSnapshot:

        logger.info("Extracting website snapshot")

        try:

            metadata = crawl_result.get("metadata", {})
            html = crawl_result.get("html", "")
            markdown = crawl_result.get("markdown", "")

            soup = BeautifulSoup(html, "html.parser")

            url = metadata.get("sourceURL") or metadata.get("url")

            snapshot = WebsiteSnapshot(
                url=url,
                domain=urlparse(url).netloc,
                title=self._title(soup),
                description=self._description(soup),
                language=self._language(soup),
                raw_content=markdown,
                metadata={
                    "headings": self._headings(soup),
                    "navigation": self._navigation(soup),
                    "structured_data": self._structured_data(soup),
                    "html": html,
                },
                seo=SEOData(
                    title=self._title(soup),
                    meta_description=self._description(soup),
                    canonical_url=self._canonical(soup),
                    robots=self._robots(soup),
                    h1_count=len(soup.find_all("h1")),
                    h2_count=len(soup.find_all("h2")),
                    structured_data=bool(
                        self._structured_data(soup)
                    ),
                ),
            )

            logger.success(
                "Website snapshot created [{}]",
                snapshot.domain,
            )

            return snapshot

        except Exception as ex:
            logger.exception(ex)
            raise ExtractionException(
                "Failed to extract website snapshot."
            ) from ex

    def _title(self, soup: BeautifulSoup) -> str | None:
        return soup.title.string.strip() if soup.title and soup.title.string else None

    def _description(self, soup: BeautifulSoup) -> str | None:
        tag = soup.find("meta", attrs={"name": "description"})
        return tag.get("content") if tag else None

    def _language(self, soup: BeautifulSoup) -> str | None:
        html = soup.find("html")
        return html.get("lang") if html else None

    def _canonical(self, soup: BeautifulSoup):
        tag = soup.find("link", rel="canonical")
        return tag.get("href") if tag else None

    def _robots(self, soup: BeautifulSoup):
        tag = soup.find("meta", attrs={"name": "robots"})
        return tag.get("content") if tag else None

    def _headings(
        self,
        soup: BeautifulSoup,
    ) -> dict[str, list[str]]:

        return {
            "h1": [
                h.get_text(strip=True)
                for h in soup.find_all("h1")
            ],
            "h2": [
                h.get_text(strip=True)
                for h in soup.find_all("h2")
            ],
            "h3": [
                h.get_text(strip=True)
                for h in soup.find_all("h3")
            ],
        }

    def _navigation(
        self,
        soup: BeautifulSoup,
    ) -> list[str]:

        nav = soup.find("nav")

        if nav is None:
            return []

        return [
            link.get_text(strip=True)
            for link in nav.find_all("a")
            if link.get_text(strip=True)
        ]

    def _structured_data(
        self,
        soup: BeautifulSoup,
    ) -> list[str]:

        scripts = soup.find_all(
            "script",
            attrs={"type": "application/ld+json"},
        )

        return [
            script.get_text(strip=True)
            for script in scripts
            if script.get_text(strip=True)
        ]
