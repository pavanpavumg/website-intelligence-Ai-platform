from pydantic import BaseModel, HttpUrl

from app.services.competitors.enums import DiscoveryProvider
from app.services.competitors.models import CompetitorDiscoveryResult


class CompetitorDiscoveryInput(BaseModel):
    url: HttpUrl
    max_results: int = 10
    provider: DiscoveryProvider = DiscoveryProvider.HYBRID


class CompetitorDiscoveryOutput(BaseModel):
    discovery_result: CompetitorDiscoveryResult
    execution_time: float = 0.0
