"""
Competitor discovery enums.
"""

from enum import Enum


class DiscoveryStatus(str, Enum):
    """Overall discovery result status."""

    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class CompetitorType(str, Enum):
    """Relationship to the target company."""

    DIRECT = "direct"
    INDIRECT = "indirect"
    ALTERNATIVE = "alternative"


class DiscoveryProvider(str, Enum):
    """Source of competitor discovery."""

    SEARCH = "search"
    LLM = "llm"
    HYBRID = "hybrid"
