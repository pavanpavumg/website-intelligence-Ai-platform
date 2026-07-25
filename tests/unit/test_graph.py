from __future__ import annotations

import pytest

from app.graph.checkpoint import get_checkpointer
from app.graph.executor import AnalysisExecutor
from app.graph.nodes import PipelineDependencies


class _StubCrawlManager:
    def __init__(self, fail: bool = False):
        self._fail = fail

    async def crawl(self, url: str, **options):
        if self._fail:
            return {"status": "failed", "url": url}
        return {"status": "success", "url": url, "pages": [{"url": url, "html": "<html></html>"}]}


class _StubContentExtractor:
    async def extract(self, crawl_result):
        return {"title": "Example", "text": "some content"}


class _StubFeatureExtractor:
    async def extract(self, content):
        return {"features": ["signup_form"]}


class _StubTechnologyDetector:
    async def detect(self, content):
        return [{"name": "React", "confidence": 0.9}]


class _StubSEOAnalyzer:
    async def analyze(self, content):
        return {"score": 78}


class _StubPerformanceAnalyzer:
    async def analyze(self, url):
        return {"score": 85}


class _StubDiscoveryManager:
    def __init__(self, competitors=None):
        self._competitors = competitors if competitors is not None else [{"domain": "rival.com"}]

    async def discover(self, url, max_results):
        return self._competitors[:max_results]


class _StubCompetitorCrawler:
    async def crawl_many(self, competitor_urls):
        return [{"url": u, "html": "<html></html>"} for u in competitor_urls]


class _StubComparisonEngine:
    async def compare(self, target, competitor_pages):
        return {"target": target["url"], "compared_against": len(competitor_pages)}


class _StubInsightGenerator:
    async def generate(self, comparison, state_summary):
        return {"summary": "Looks solid overall."}


class _StubReportGenerator:
    async def generate(self, state_summary):
        return {"target_url": state_summary["target_url"], "sections": list(state_summary.keys())}


def _deps(**overrides) -> PipelineDependencies:
    defaults = dict(
        crawl_manager=_StubCrawlManager(),
        content_extractor=_StubContentExtractor(),
        feature_extractor=_StubFeatureExtractor(),
        technology_detector=_StubTechnologyDetector(),
        seo_analyzer=_StubSEOAnalyzer(),
        performance_analyzer=_StubPerformanceAnalyzer(),
        discovery_manager=_StubDiscoveryManager(),
        competitor_crawler=_StubCompetitorCrawler(),
        comparison_engine=_StubComparisonEngine(),
        insight_generator=_StubInsightGenerator(),
        report_generator=_StubReportGenerator(),
    )
    defaults.update(overrides)
    return PipelineDependencies(**defaults)


@pytest.mark.asyncio
async def test_full_pipeline_success():
    executor = AnalysisExecutor(_deps(), checkpointer=get_checkpointer("development"))
    result = await executor.run_analysis("https://example.com")

    assert result["final_report"]["target_url"] == "https://example.com"
    assert result["comparison_result"] is not None
    assert result["ai_summary"] is not None
    assert result["errors"] == []


@pytest.mark.asyncio
async def test_crawl_failure_degrades_but_still_produces_a_report():
    executor = AnalysisExecutor(
        _deps(crawl_manager=_StubCrawlManager(fail=True)), checkpointer=get_checkpointer("development")
    )
    result = await executor.run_analysis("https://example.com")

    assert result["final_report"] is not None
    assert any("crawl failed" in e for e in result["errors"])
    # content/feature/technology/seo should have degraded to empty, not crashed the run
    assert result["detected_features"] == {}


@pytest.mark.asyncio
async def test_no_competitors_skips_comparison_but_report_still_produced():
    executor = AnalysisExecutor(
        _deps(discovery_manager=_StubDiscoveryManager(competitors=[])),
        checkpointer=get_checkpointer("development"),
    )
    result = await executor.run_analysis("https://example.com")

    assert result["comparison_result"] is None
    assert result["final_report"] is not None


@pytest.mark.asyncio
async def test_ai_insights_disabled_skips_straight_to_report():
    executor = AnalysisExecutor(_deps(), checkpointer=get_checkpointer("development"))
    result = await executor.run_analysis("https://example.com", options={"include_ai_insights": False})

    assert result["ai_summary"] is None
    assert result["final_report"] is not None


@pytest.mark.asyncio
async def test_a_single_failing_node_does_not_crash_the_whole_run():
    class _BrokenSEOAnalyzer:
        async def analyze(self, content):
            raise RuntimeError("SEO service unavailable")

    executor = AnalysisExecutor(_deps(seo_analyzer=_BrokenSEOAnalyzer()), checkpointer=get_checkpointer("development"))
    result = await executor.run_analysis("https://example.com")

    assert result["seo_analysis"] == {}
    assert any("SEO analysis failed" in e for e in result["errors"])
    # everything independent of SEO should still have succeeded
    assert result["detected_technologies"]
    assert result["final_report"] is not None


@pytest.mark.asyncio
async def test_checkpoint_resume_returns_same_final_state():
    executor = AnalysisExecutor(_deps(), checkpointer=get_checkpointer("development"))
    thread_id = "test-thread-resume"

    result = await executor.run_analysis("https://example.com", thread_id=thread_id)
    status = await executor.get_status(thread_id)

    assert status["final_report"] == result["final_report"]
