from pydantic import BaseModel, Field


class AgentContext(BaseModel):
    """Context information passed during agent execution."""
    session_id: str = Field(default="default-session", description="Session unique tracking ID")
