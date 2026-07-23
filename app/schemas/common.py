from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    PARTIAL = "partial"
    RUNNING = "running"


class BaseAgentInput(BaseModel):
    target_url: str = Field(..., description="Website URL")


class BaseAgentOutput(BaseModel):
    status: AgentStatus
    execution_time: float
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
