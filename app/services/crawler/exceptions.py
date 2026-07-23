class CrawlerException(Exception):
    """Base crawler exception."""


class InvalidURLException(CrawlerException):
    """Raised when the URL is invalid."""


class CrawlFailedException(CrawlerException):
    """Raised when crawling fails."""


class ProviderException(CrawlerException):
    """Raised when a crawler provider fails."""
