"""
Custom exceptions for competitor discovery.
"""


class CompetitorDiscoveryException(Exception):
    """Base exception."""


class InvalidDomainException(CompetitorDiscoveryException):
    """Invalid domain supplied."""


class DiscoveryFailedException(CompetitorDiscoveryException):
    """Discovery process failed."""


class ProviderException(CompetitorDiscoveryException):
    """Provider error."""
