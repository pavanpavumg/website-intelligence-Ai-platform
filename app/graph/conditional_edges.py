from __future__ import annotations

from langgraph.graph import END

from .state import AnalysisState


def route_after_crawl(state: AnalysisState) -> str:
    """If crawling failed outright, there's nothing to analyze — skip straight to the report."""
    if state.get("crawl_result", {}).get("status") == "failed":
        return "report"
    return "content"


def route_after_comparison(state: AnalysisState) -> str:
    """AI insight generation is optional and configurable per-request."""
    if not state.get("options", {}).get("include_ai_insights", True):
        return "report"
    return "ai_insight"
