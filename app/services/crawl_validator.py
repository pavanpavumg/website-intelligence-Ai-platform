from __future__ import annotations

from urllib.parse import urlparse


class CrawlValidator:

    @staticmethod
    def validate_url(url: str) -> None:

        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Invalid URL scheme.")

        if not parsed.netloc:
            raise ValueError("Invalid domain.")

    @staticmethod
    def validate_response(
        response: dict,
    ) -> None:

        if response is None:
            raise ValueError("Empty crawl response.")

        if "html" not in response:
            raise ValueError("Missing HTML.")

        if not response["html"]:
            raise ValueError("Empty HTML.")
