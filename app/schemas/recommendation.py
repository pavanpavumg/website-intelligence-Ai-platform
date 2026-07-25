from pydantic import BaseModel

from .common import BaseAgentOutput


class Recommendation(BaseModel):
    category: str  # e.g., "SEO", "Performance", "Content"
    priority: str  # e.g., "High", "Medium", "Low"
    title: str
    description: str
    action_item: str


class RecommendationOutput(BaseAgentOutput):
    recommendations: list[Recommendation]
