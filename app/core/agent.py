from abc import ABC, abstractmethod
from time import perf_counter
from typing import Generic, TypeVar

from pydantic import BaseModel

from app.utils import get_logger
from .context import AgentContext

InputModel = TypeVar("InputModel", bound=BaseModel)
OutputModel = TypeVar("OutputModel", bound=BaseModel)


class BaseAgent(ABC, Generic[InputModel, OutputModel]):
    """
    Base class for all platform agents.
    """

    name: str = "BaseAgent"
    description: str = "Base Agent"

    def __init__(self):
        self.logger = get_logger(self.name)

    async def run(self, context: AgentContext, data: InputModel) -> OutputModel:
        """
        Common execution lifecycle.
        """
        self.logger.info(f"Starting {self.name}")
        start = perf_counter()

        try:
            result = await self.execute(context, data)
            elapsed = perf_counter() - start

            if hasattr(result, "execution_time"):
                result.execution_time = round(elapsed, 4)

            self.logger.success(
                f"{self.name} completed in {elapsed:.2f}s"
            )
            return result

        except Exception as exc:
            self.logger.exception(exc)
            raise

    @abstractmethod
    async def execute(self, context: AgentContext, data: InputModel) -> OutputModel:
        """
        Business logic implemented by child classes.
        """
        pass
