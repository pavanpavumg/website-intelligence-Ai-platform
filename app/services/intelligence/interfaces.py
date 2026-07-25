from abc import ABC, abstractmethod

from .context import IntelligenceContext


class PipelineStep(ABC):

    @abstractmethod
    async def execute(
        self,
        context: IntelligenceContext,
    ) -> IntelligenceContext:
        """
        Executes one pipeline step.
        """
