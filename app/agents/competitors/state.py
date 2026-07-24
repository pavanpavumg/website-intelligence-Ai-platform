"""
Execution state for Competitor Discovery Agent.
"""

from enum import Enum


class AgentState(str, Enum):
    """Lifecycle of the discovery agent."""

    CREATED = "created"

    RUNNING = "running"

    COMPLETED = "completed"

    FAILED = "failed"
