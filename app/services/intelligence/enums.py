"""
Enums for Website Intelligence.
"""

from enum import Enum


class WebsiteType(str, Enum):
    """
    Classification of a website.
    """

    CORPORATE = "corporate"
    ECOMMERCE = "ecommerce"
    SAAS = "saas"
    MARKETPLACE = "marketplace"
    BLOG = "blog"
    DOCUMENTATION = "documentation"
    UNKNOWN = "unknown"


class FeatureCategory(str, Enum):
    """
    Categories of website features.
    """

    AUTHENTICATION = "authentication"
    AI = "ai"
    ANALYTICS = "analytics"
    PAYMENT = "payment"
    DASHBOARD = "dashboard"
    API = "api"
    MARKETING = "marketing"
    SUPPORT = "support"
    CONTENT = "content"
    OTHER = "other"


class TechnologyCategory(str, Enum):
    """
    Technology categories.
    """

    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    CLOUD = "cloud"
    CDN = "cdn"
    PAYMENT = "payment"
    ANALYTICS = "analytics"
    AI = "ai"
    SECURITY = "security"
    OTHER = "other"


class ReportStatus(str, Enum):
    """
    Intelligence report lifecycle.
    """

    CREATED = "created"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
