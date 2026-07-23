from app.agents.base import BaseAgent
from app.schemas.common import AgentStatus
from app.schemas.crawler import (
    CrawlerInput,
    CrawlerOutput,
)


class DemoCrawlerAgent(
    BaseAgent[CrawlerInput, CrawlerOutput]
):
    name = "DemoCrawler"
    description = "Demo crawler"

    def execute(
        self,
        data: CrawlerInput,
    ) -> CrawlerOutput:
        # In a real agent, this is where the business logic goes.
        return CrawlerOutput(
            status=AgentStatus.SUCCESS,
            execution_time=0.0,
            total_pages=0,
            pages=[],
        )
