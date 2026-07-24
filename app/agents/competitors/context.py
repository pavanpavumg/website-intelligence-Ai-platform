"""
Agent execution context.
"""

from dataclasses import dataclass
from datetime import datetime

from app.services.competitors.models import (
    CompetitorDiscoveryRequest,
)


@dataclass(slots=True)
class CompetitorAgentContext:

    request: CompetitorDiscoveryRequest

    request_id: str

    started_at: datetime
