"""
Competitor Discovery Services.
"""

from .manager import DiscoveryManager

discovery_manager = DiscoveryManager()

__all__ = [
    "DiscoveryManager",
    "discovery_manager",
]
