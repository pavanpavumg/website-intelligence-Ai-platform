from __future__ import annotations

import asyncio

from app.agents.base import AgentMetadata, BaseAgent, WorkflowContext
from app.orchestration import AgentOrchestrator, AgentRegistry


class WebCrawlerAgent(BaseAgent):
    metadata = AgentMetadata(name="web_crawler", timeout_seconds=30.0, max_retries=2)

    async def run(self, input_data, context: WorkflowContext):
        return {"pages": [{"url": input_data["url"], "title": "Example"}]}


class CompetitorDiscoveryAgent(BaseAgent):
    metadata = AgentMetadata(name="competitor_discovery", depends_on=("web_crawler",), timeout_seconds=20.0)

    async def run(self, input_data, context: WorkflowContext):
        crawl_output = context.get_output("web_crawler")
        return {"competitors": ["https://competitor-a.com", "https://competitor-b.com"]}


class CompetitorCrawlerAgent(BaseAgent):
    metadata = AgentMetadata(name="competitor_crawler", depends_on=("web_crawler",), timeout_seconds=30.0)

    async def run(self, input_data, context: WorkflowContext):
        return {"competitor_pages": []}


class SEOAuditAgent(BaseAgent):
    metadata = AgentMetadata(
        name="seo_audit", depends_on=("competitor_discovery", "competitor_crawler"), timeout_seconds=25.0
    )

    async def run(self, input_data, context: WorkflowContext):
        competitors = context.get_output("competitor_discovery")
        pages = context.get_output("competitor_crawler")
        return {"seo_score": 82}


class PerformanceAgent(BaseAgent):
    metadata = AgentMetadata(name="performance", depends_on=("seo_audit",), timeout_seconds=20.0)

    async def run(self, input_data, context: WorkflowContext):
        seo = context.get_output("seo_audit")
        return {"performance_score": 91}


def build_registry() -> AgentRegistry:
    registry = AgentRegistry()
    for agent_cls in (
        WebCrawlerAgent,
        CompetitorDiscoveryAgent,
        CompetitorCrawlerAgent,
        SEOAuditAgent,
        PerformanceAgent,
    ):
        registry.register(agent_cls)
    return registry


async def main() -> None:
    registry = build_registry()
    orchestrator = AgentOrchestrator(registry)

    result = await orchestrator.execute(
        requested_agents=["performance"],
        request={"url": "https://example.com"},
    )

    for name, run_result in result.results.items():
        print(f"{name}: {run_result.status.value} ({run_result.duration_seconds:.3f}s)")


if __name__ == "__main__":
    asyncio.run(main())
