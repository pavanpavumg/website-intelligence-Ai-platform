from __future__ import annotations

import operator
from typing import Annotated, Any, NotRequired, TypedDict


class AnalysisState(TypedDict):
    # ---- input, set once at the start ----
    target_url: str
    options: dict[str, Any]

    # ---- owned by exactly one node each (plain overwrite is correct) ----
    crawl_result: NotRequired[dict[str, Any]]
    extracted_content: NotRequired[dict[str, Any]]
    detected_features: NotRequired[dict[str, Any]]
    detected_technologies: NotRequired[list[dict[str, Any]]]
    seo_analysis: NotRequired[dict[str, Any]]
    performance_metrics: NotRequired[dict[str, Any]]
    competitors: NotRequired[list[dict[str, Any]]]
    competitor_pages: NotRequired[list[dict[str, Any]]]
    comparison_result: NotRequired[dict[str, Any] | None]
    ai_summary: NotRequired[dict[str, Any] | None]
    final_report: NotRequired[dict[str, Any]]

    # ---- written by MULTIPLE nodes concurrently -> reducer required ----
    execution_logs: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]


def initial_state(target_url: str, options: dict[str, Any] | None = None) -> AnalysisState:
    return AnalysisState(
        target_url=target_url,
        options=options or {},
        execution_logs=[],
        errors=[],
        ai_summary=None,
    )
