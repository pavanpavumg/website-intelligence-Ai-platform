"""
Competitor Discovery Agent.
"""

from __future__ import annotations

from loguru import logger

from app.services.competitors.manager import DiscoveryManager
from app.services.competitors.models import (
    CompetitorDiscoveryResult,
)

from .context import CompetitorAgentContext
from .state import AgentState


class CompetitorDiscoveryAgent:
    """
    AI Agent responsible for discovering competitors.

    Responsibilities

    ✓ orchestrate workflow

    ✓ call manager

    ✓ persist results

    ✓ expose execution status

    Does NOT

    ✗ search

    ✗ validate

    ✗ rank

    ✗ call LLM directly
    """

    name = "competitor_discovery"

    def __init__(self):

        self.manager = DiscoveryManager()

        self.state = AgentState.CREATED

    async def execute(
        self,
        context: CompetitorAgentContext,
    ) -> CompetitorDiscoveryResult:

        logger.info(
            "CompetitorDiscoveryAgent started [{}]",
            context.request_id,
        )

        self.state = AgentState.RUNNING

        try:

            result = await self.manager.discover(
                context.request,
            )

            #
            # Sprint 3
            # Storage integration comes here.
            #

            logger.success(
                "Discovery completed [{}]",
                context.request_id,
            )

            self.state = AgentState.COMPLETED

            return result

        except Exception:

            self.state = AgentState.FAILED

            logger.exception(
                "Discovery failed [{}]",
                context.request_id,
            )

            raise
