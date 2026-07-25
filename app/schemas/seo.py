from pydantic import BaseModel

from .common import BaseAgentOutput


class SEOIssue(BaseModel):
    url: str
    severity: str
    message: str


class SEOOutput(BaseAgentOutput):
    issues: list[SEOIssue]
