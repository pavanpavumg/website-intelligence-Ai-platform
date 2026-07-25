from pydantic import BaseModel

from .common import BaseAgentOutput


class CoreWebVitals(BaseModel):
    lcp: float
    cls: float
    inp: float


class PerformanceOutput(BaseAgentOutput):
    mobile_score: int
    desktop_score: int
    vitals: CoreWebVitals
