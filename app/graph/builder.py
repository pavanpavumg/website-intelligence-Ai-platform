from __future__ import annotations

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from .conditional_edges import route_after_comparison
from .nodes import PipelineDependencies, build_nodes
from .state import AnalysisState

FAN_IN_TO_COMPARISON = ("feature", "technology", "seo", "performance", "competitor_crawl")


def build_graph(deps: PipelineDependencies, *, checkpointer: BaseCheckpointSaver | None = None):
    nodes = build_nodes(deps)
    graph = StateGraph(AnalysisState)

    for name, fn in nodes.items():
        graph.add_node(name, fn)

    # Fan-out from START: independent entry points.
    graph.add_edge(START, "crawl")
    graph.add_edge(START, "competitor_discovery")
    graph.add_edge(START, "performance")

    # Crawl -> content -> {feature, technology, seo} (fan-out).
    graph.add_edge("crawl", "content")
    graph.add_edge("content", "feature")
    graph.add_edge("content", "technology")
    graph.add_edge("content", "seo")

    # Competitor branch.
    graph.add_edge("competitor_discovery", "competitor_crawl")

    # Fan-in: comparison waits for all five branches above.
    for source in FAN_IN_TO_COMPARISON:
        graph.add_edge(source, "comparison")

    # Conditional: skip AI insight generation if disabled for this request.
    graph.add_conditional_edges("comparison", route_after_comparison, ["ai_insight", "report"])

    graph.add_edge("ai_insight", "report")
    graph.add_edge("report", END)

    return graph.compile(checkpointer=checkpointer)
