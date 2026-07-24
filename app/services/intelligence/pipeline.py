from __future__ import annotations

from .context import IntelligenceContext
from .interfaces import PipelineStep


class IntelligencePipeline:

    def __init__(
        self,
        steps: list[PipelineStep],
    ):

        self.steps = steps

    async def run(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:

        for step in self.steps:

            context = await step.execute(
                context
            )

        return context
