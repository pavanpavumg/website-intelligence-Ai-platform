from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from loguru import logger

from .interfaces import (
    ComparisonEngineProtocol,
    CompetitorCrawlerProtocol,
    ContentExtractorProtocol,
    CrawlManagerProtocol,
    DiscoveryManagerProtocol,
    FeatureExtractorProtocol,
    InsightGeneratorProtocol,
    PerformanceAnalyzerProtocol,
    ReportGeneratorProtocol,
    SEOAnalyzerProtocol,
    TechnologyDetectorProtocol,
)
from .state import AnalysisState

NodeFn = Callable[[AnalysisState], Awaitable[dict[str, Any]]]


@dataclass
class PipelineDependencies:
    crawl_manager: CrawlManagerProtocol
    content_extractor: ContentExtractorProtocol
    feature_extractor: FeatureExtractorProtocol
    technology_detector: TechnologyDetectorProtocol
    seo_analyzer: SEOAnalyzerProtocol
    performance_analyzer: PerformanceAnalyzerProtocol
    discovery_manager: DiscoveryManagerProtocol
    competitor_crawler: CompetitorCrawlerProtocol
    comparison_engine: ComparisonEngineProtocol
    insight_generator: InsightGeneratorProtocol
    report_generator: ReportGeneratorProtocol


def build_nodes(deps: PipelineDependencies) -> dict[str, NodeFn]:
    async def crawl_node(state: AnalysisState) -> dict[str, Any]:
        try:
            result = await deps.crawl_manager.crawl(state["target_url"], **state.get("options", {}))
            if result.get("status") == "failed":
                return {
                    "crawl_result": result,
                    "errors": ["crawl failed: returned failed status"],
                    "execution_logs": ["crawl: failed (status)"]
                }
            return {"crawl_result": result, "execution_logs": ["crawl: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("crawl_node failed: {}", exc)
            return {
                "crawl_result": {"status": "failed"},
                "errors": [f"crawl failed: {exc}"],
                "execution_logs": ["crawl: failed"],
            }

    async def content_node(state: AnalysisState) -> dict[str, Any]:
        if state.get("crawl_result", {}).get("status") == "failed":
            return {"extracted_content": {}, "execution_logs": ["content: skipped (crawl failed)"]}
        try:
            content = await deps.content_extractor.extract(state["crawl_result"])
            return {"extracted_content": content, "execution_logs": ["content: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("content_node failed: {}", exc)
            return {"extracted_content": {}, "errors": [f"content extraction failed: {exc}"], "execution_logs": ["content: failed"]}

    async def feature_node(state: AnalysisState) -> dict[str, Any]:
        if not state.get("extracted_content"):
            return {"detected_features": {}, "execution_logs": ["features: skipped (no content)"]}
        try:
            features = await deps.feature_extractor.extract(state.get("extracted_content", {}))
            return {"detected_features": features, "execution_logs": ["features: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("feature_node failed: {}", exc)
            return {"detected_features": {}, "errors": [f"feature extraction failed: {exc}"], "execution_logs": ["features: failed"]}

    async def technology_node(state: AnalysisState) -> dict[str, Any]:
        if not state.get("extracted_content"):
            return {"detected_technologies": [], "execution_logs": ["technology: skipped (no content)"]}
        try:
            tech = await deps.technology_detector.detect(state.get("extracted_content", {}))
            return {"detected_technologies": tech, "execution_logs": ["technology: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("technology_node failed: {}", exc)
            return {"detected_technologies": [], "errors": [f"technology detection failed: {exc}"], "execution_logs": ["technology: failed"]}

    async def seo_node(state: AnalysisState) -> dict[str, Any]:
        if not state.get("extracted_content"):
            return {"seo_analysis": {}, "execution_logs": ["seo: skipped (no content)"]}
        try:
            seo = await deps.seo_analyzer.analyze(state.get("extracted_content", {}))
            return {"seo_analysis": seo, "execution_logs": ["seo: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("seo_node failed: {}", exc)
            return {"seo_analysis": {}, "errors": [f"SEO analysis failed: {exc}"], "execution_logs": ["seo: failed"]}

    async def performance_node(state: AnalysisState) -> dict[str, Any]:
        if not state.get("options", {}).get("include_performance", True):
            return {"performance_metrics": {}, "execution_logs": ["performance: skipped (disabled)"]}
        try:
            perf = await deps.performance_analyzer.analyze(state["target_url"])
            return {"performance_metrics": perf, "execution_logs": ["performance: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("performance_node failed: {}", exc)
            return {"performance_metrics": {}, "errors": [f"performance analysis failed: {exc}"], "execution_logs": ["performance: failed"]}

    async def competitor_discovery_node(state: AnalysisState) -> dict[str, Any]:
        max_results = state.get("options", {}).get("max_competitors", 5)
        try:
            competitors = await deps.discovery_manager.discover(state["target_url"], max_results)
            return {"competitors": competitors, "execution_logs": [f"competitor_discovery: found {len(competitors)}"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("competitor_discovery_node failed: {}", exc)
            return {"competitors": [], "errors": [f"competitor discovery failed: {exc}"], "execution_logs": ["competitor_discovery: failed"]}

    async def competitor_crawl_node(state: AnalysisState) -> dict[str, Any]:
        competitors = state.get("competitors", [])
        if not competitors:
            return {"competitor_pages": [], "execution_logs": ["competitor_crawl: skipped (no competitors)"]}
        try:
            urls = [c["domain"] for c in competitors]
            pages = await deps.competitor_crawler.crawl_many(urls)
            return {"competitor_pages": pages, "execution_logs": [f"competitor_crawl: crawled {len(pages)}"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("competitor_crawl_node failed: {}", exc)
            return {"competitor_pages": [], "errors": [f"competitor crawl failed: {exc}"], "execution_logs": ["competitor_crawl: failed"]}

    async def comparison_node(state: AnalysisState) -> dict[str, Any]:
        competitor_pages = state.get("competitor_pages", [])
        if not competitor_pages:
            return {"comparison_result": None, "execution_logs": ["comparison: skipped (no competitor data)"]}
        try:
            comparison = await deps.comparison_engine.compare(
                target={"url": state["target_url"], "content": state.get("extracted_content", {})},
                competitor_pages=competitor_pages,
            )
            return {"comparison_result": comparison, "execution_logs": ["comparison: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("comparison_node failed: {}", exc)
            return {"comparison_result": None, "errors": [f"comparison failed: {exc}"], "execution_logs": ["comparison: failed"]}

    async def ai_insight_node(state: AnalysisState) -> dict[str, Any]:
        if not state.get("options", {}).get("include_ai_insights", True):
            return {"ai_summary": None, "execution_logs": ["ai_insight: skipped (disabled)"]}
        try:
            summary = await deps.insight_generator.generate(state.get("comparison_result"), _summary(state))
            return {"ai_summary": summary, "execution_logs": ["ai_insight: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("ai_insight_node failed: {}", exc)
            return {"ai_summary": None, "errors": [f"AI insight generation failed: {exc}"], "execution_logs": ["ai_insight: failed"]}

    async def report_node(state: AnalysisState) -> dict[str, Any]:
        try:
            report = await deps.report_generator.generate(_summary(state))
            return {"final_report": report, "execution_logs": ["report: ok"]}
        except Exception as exc:  # noqa: BLE001
            logger.error("report_node failed: {}", exc)
            return {
                "final_report": {"status": "failed", "errors": state.get("errors", []) + [str(exc)]},
                "errors": [f"report generation failed: {exc}"],
                "execution_logs": ["report: failed"],
            }

    return {
        "crawl": crawl_node,
        "content": content_node,
        "feature": feature_node,
        "technology": technology_node,
        "seo": seo_node,
        "performance": performance_node,
        "competitor_discovery": competitor_discovery_node,
        "competitor_crawl": competitor_crawl_node,
        "comparison": comparison_node,
        "ai_insight": ai_insight_node,
        "report": report_node,
    }


def _summary(state: AnalysisState) -> dict[str, Any]:
    """Everything the report/insight nodes need, gathered in one place."""
    return {
        "target_url": state["target_url"],
        "crawl_result": state.get("crawl_result", {}),
        "detected_features": state.get("detected_features", {}),
        "detected_technologies": state.get("detected_technologies", []),
        "seo_analysis": state.get("seo_analysis", {}),
        "performance_metrics": state.get("performance_metrics", {}),
        "competitors": state.get("competitors", []),
        "comparison_result": state.get("comparison_result"),
        "errors": state.get("errors", []),
    }
