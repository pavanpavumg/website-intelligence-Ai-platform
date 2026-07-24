"""
Rule-based feature detection.
"""

from app.services.intelligence.enums import FeatureCategory

FEATURE_MAPPING = {
    "authentication": FeatureCategory.AUTHENTICATION,
    "dashboard": FeatureCategory.DASHBOARD,
    "pricing": FeatureCategory.PAYMENT,
    "api": FeatureCategory.API,
    "documentation": FeatureCategory.CONTENT,
    "blog": FeatureCategory.CONTENT,
    "contact": FeatureCategory.SUPPORT,
    "analytics": FeatureCategory.ANALYTICS,
    "ai": FeatureCategory.AI,
    "integrations": FeatureCategory.OTHER,
    "testimonials": FeatureCategory.MARKETING,
}
