from __future__ import annotations

from loguru import logger

from .context import IntelligenceContext
from .pipeline import IntelligencePipeline


class IntelligenceManager:

    def __init__(
        self,
        pipeline: IntelligencePipeline,
    ):

        self.pipeline = pipeline

    async def analyze(
        self,
        target_url: str,
        competitors: list[str],
    ):

        logger.info(
            "Starting website intelligence analysis."
        )

        context = IntelligenceContext(
            target_url=target_url,
            competitor_urls=competitors,
        )

        context = await self.pipeline.run(
            context
        )

        logger.success(
            "Analysis completed."
        )

        return context.report
