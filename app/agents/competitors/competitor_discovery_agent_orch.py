from __future__ import annotations

from typing import ClassVar
from app.agents.base.agent import BaseAgent, AgentMetadata, WorkflowContext
from app.services.competitors.manager import DiscoveryManager
from app.services.competitors.models import CompetitorDiscoveryRequest


class OrchestratedCompetitorDiscoveryAgent(BaseAgent):
    """Orchestrated agent that discovers competitor domains."""

    metadata: ClassVar[AgentMetadata] = AgentMetadata(
        name="competitor_discovery",
        depends_on=(),
        timeout_seconds=90.0,
    )

    async def run(self, input_data: any, context: WorkflowContext) -> dict:
        url = input_data.get("url") if isinstance(input_data, dict) else getattr(input_data, "url", None)
        if not url:
            raise ValueError("No target URL provided to competitor discovery agent")
        
        max_results = input_data.get("max_results", 5) if isinstance(input_data, dict) else 5
        location = input_data.get("location") if isinstance(input_data, dict) else getattr(input_data, "location", None)

        request = CompetitorDiscoveryRequest(
            target_url=str(url),
            max_results=max_results,
            location=location,
        )
        
        manager = DiscoveryManager()
        result = await manager.discover(request)
        return result.model_dump()
