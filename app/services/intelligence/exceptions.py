"""
Exceptions for Website Intelligence.
"""


class IntelligenceException(Exception):
    """Base intelligence exception."""


class ExtractionException(IntelligenceException):
    """Content extraction failed."""


class FeatureExtractionException(IntelligenceException):
    """Feature extraction failed."""


class TechnologyDetectionException(IntelligenceException):
    """Technology detection failed."""


class ComparisonException(IntelligenceException):
    """Comparison engine failed."""


class ReportGenerationException(IntelligenceException):
    """Report generation failed."""
