"""
Competitor Discovery API.
"""

from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from loguru import logger

from app.agents.competitors import (
    CompetitorAgentContext,
    CompetitorDiscoveryAgent,
)
from app.schemas.competitors import (
    CompetitorDiscoverRequest,
    CompetitorDiscoverResponse,
    CompetitorResponse,
)
from app.services.competitors.models import (
    CompetitorDiscoveryRequest,
)

router = APIRouter(
    prefix="/competitors",
    tags=["Competitors"],
)

agent = CompetitorDiscoveryAgent()


@router.post(
    "/discover",
    response_model=CompetitorDiscoverResponse,
)
async def discover_competitors(
    request: CompetitorDiscoverRequest,
):
    """
    Discover competitors for a website.
    """

    logger.info(
        "Incoming discovery request {}",
        request.url,
    )

    context = CompetitorAgentContext(
        request_id=str(uuid4()),
        started_at=datetime.now(UTC),
        request=CompetitorDiscoveryRequest(
            target_url=request.url,
            max_results=request.max_results,
            provider=request.provider,
            location=request.location,
        ),
    )

    try:

        result = await agent.execute(context)

        return CompetitorDiscoverResponse(
            company=result.target_url,
            competitors=[
                CompetitorResponse(
                    name=c.name,
                    domain=c.domain,
                    confidence=c.confidence,
                    competitor_type=c.competitor_type.value,
                    description=c.description,
                    location=c.location,
                )
                for c in result.competitors
            ],
            total=len(result.competitors),
            duration_seconds=result.statistics.duration_seconds,
        )

    except Exception as ex:

        logger.exception(ex)

        raise HTTPException(
            status_code=500,
            detail="Competitor discovery failed.",
        )
