from __future__ import annotations

from app.orchestration.registry import AgentRegistry
from app.agents.crawler.web_crawler_agent_orch import OrchestratedWebCrawlerAgent
from app.agents.competitors.competitor_discovery_agent_orch import OrchestratedCompetitorDiscoveryAgent
from app.agents.competitors.competitor_crawler_agent import CompetitorCrawlerAgent
from app.agents.competitors.competitor_analysis_agent import CompetitorAnalysisAgent
from app.agents.seo.seo_agent import SeoAgent
from app.agents.performance.performance_agent import PerformanceAgent
from app.agents.content_gap.content_gap_agent import ContentGapAgent
from app.agents.recommendation.recommendation_agent import RecommendationAgent
from app.agents.report.report_agent import ReportAgent


def get_production_registry() -> AgentRegistry:
    """Builds and returns an AgentRegistry loaded with all production workflow agents."""
    registry = AgentRegistry()
    
    registry.register(OrchestratedWebCrawlerAgent)
    registry.register(OrchestratedCompetitorDiscoveryAgent)
    registry.register(CompetitorCrawlerAgent)
    registry.register(CompetitorAnalysisAgent)
    registry.register(SeoAgent)
    registry.register(PerformanceAgent)
    registry.register(ContentGapAgent)
    registry.register(RecommendationAgent)
    registry.register(ReportAgent)
    
    return registry
