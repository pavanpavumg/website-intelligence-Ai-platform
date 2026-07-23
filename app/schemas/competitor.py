from pydantic import BaseModel
from .common import BaseAgentInput, BaseAgentOutput


class Competitor(BaseModel):
    domain: str
    company_name: str | None = None
    score: float | None = None


class CompetitorDiscoveryInput(BaseAgentInput):
    max_results: int = 5


class CompetitorDiscoveryOutput(BaseAgentOutput):
    competitors: list[Competitor]
