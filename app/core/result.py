from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class AgentResult(BaseModel, Generic[T]):
    """Envelope for agent execution results."""
    success: bool
    data: T | None = None
    error: str | None = None
