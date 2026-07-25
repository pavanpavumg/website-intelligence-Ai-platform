from pydantic import BaseModel
from typing import Optional


class WebsiteReport(BaseModel):
    url: str
    crawl: dict
    seo: Optional[dict] = None
    technology: Optional[dict] = None
    competitors: Optional[dict] = None
    ai_summary: Optional[str] = None
