from __future__ import annotations

from typing import Any, Protocol


class CrawlManagerProtocol(Protocol):
    async def crawl(self, url: str, **options: Any) -> dict[str, Any]: ...


class ContentExtractorProtocol(Protocol):
    async def extract(self, crawl_result: dict[str, Any]) -> dict[str, Any]: ...


class FeatureExtractorProtocol(Protocol):
    async def extract(self, content: dict[str, Any]) -> dict[str, Any]: ...


class TechnologyDetectorProtocol(Protocol):
    async def detect(self, content: dict[str, Any]) -> list[dict[str, Any]]: ...


class SEOAnalyzerProtocol(Protocol):
    async def analyze(self, content: dict[str, Any]) -> dict[str, Any]: ...


class PerformanceAnalyzerProtocol(Protocol):
    async def analyze(self, url: str) -> dict[str, Any]: ...


class DiscoveryManagerProtocol(Protocol):
    async def discover(self, url: str, max_results: int) -> list[dict[str, Any]]: ...


class CompetitorCrawlerProtocol(Protocol):
    async def crawl_many(self, competitor_urls: list[str]) -> list[dict[str, Any]]: ...


class ComparisonEngineProtocol(Protocol):
    async def compare(self, target: dict[str, Any], competitor_pages: list[dict[str, Any]]) -> dict[str, Any]: ...


class InsightGeneratorProtocol(Protocol):
    async def generate(self, comparison: dict[str, Any] | None, state_summary: dict[str, Any]) -> dict[str, Any]: ...


class ReportGeneratorProtocol(Protocol):
    async def generate(self, state_summary: dict[str, Any]) -> dict[str, Any]: ...
