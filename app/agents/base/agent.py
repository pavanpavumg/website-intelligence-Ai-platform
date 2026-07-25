from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, ClassVar, Generic, TypeVar

InputT = TypeVar("InputT")
OutputT = TypeVar("OutputT")


@dataclass(frozen=True, slots=True)
class AgentMetadata:
    """
    Declarative facts about an agent, used by the registry/planner.
    """

    name: str
    depends_on: tuple[str, ...] = field(default_factory=tuple)
    timeout_seconds: float = 30.0
    max_retries: int = 0
    retry_backoff_seconds: float = 1.0

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("AgentMetadata.name must be non-empty")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if self.max_retries < 0:
            raise ValueError("max_retries cannot be negative")


class WorkflowContext:
    """
    Carries outputs between agents within a single workflow run.
    """

    def __init__(self, *, request: Any) -> None:
        self.request = request
        self._outputs: dict[str, Any] = {}

    def set_output(self, agent_name: str, output: Any) -> None:
        self._outputs[agent_name] = output

    def get_output(self, agent_name: str) -> Any:
        try:
            return self._outputs[agent_name]
        except KeyError as exc:
            raise KeyError(
                f"No output recorded for agent '{agent_name}' — it either "
                "hasn't run yet or was skipped due to a failed dependency"
            ) from exc

    def has_output(self, agent_name: str) -> bool:
        return agent_name in self._outputs


class BaseAgent(ABC, Generic[InputT, OutputT]):
    """
    Base class for every agent in the platform.
    """

    metadata: ClassVar[AgentMetadata]

    @abstractmethod
    async def run(self, input_data: InputT, context: WorkflowContext) -> OutputT:
        ...

    async def health_check(self) -> bool:
        """
        Cheap liveness check. Default assumes healthy.
        """
        return True
