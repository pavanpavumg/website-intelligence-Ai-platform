from abc import ABC
from abc import abstractmethod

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
