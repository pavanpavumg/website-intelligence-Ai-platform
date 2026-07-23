class AgentError(Exception):
    """Base exception for all agents."""


class ValidationError(AgentError):
    """Raised when agent input validation fails."""


class ExecutionError(AgentError):
    """Raised when agent execution fails."""
