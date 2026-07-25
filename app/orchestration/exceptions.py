from __future__ import annotations


class OrchestrationError(Exception):
    """Base class for all registry/planner/orchestrator errors."""


class AgentAlreadyRegisteredError(OrchestrationError):
    def __init__(self, name: str) -> None:
        super().__init__(f"Agent '{name}' is already registered")


class AgentNotFoundError(OrchestrationError):
    def __init__(self, name: str) -> None:
        super().__init__(f"Agent '{name}' is not registered")


class PlanningError(OrchestrationError):
    """Raised when a requested set of agents can't be turned into a valid plan."""


class CircularDependencyError(PlanningError):
    def __init__(self, involved: list[str]) -> None:
        self.involved = involved
        super().__init__(f"Circular dependency detected among agents: {involved}")


class AgentExecutionError(OrchestrationError):
    """Wraps whatever a single agent's run() raised, after retries are exhausted."""

    def __init__(self, agent_name: str, message: str, *, cause: Exception | None = None) -> None:
        self.agent_name = agent_name
        self.cause = cause
        super().__init__(f"[{agent_name}] {message}")
