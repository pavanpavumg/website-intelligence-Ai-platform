from __future__ import annotations

import uuid
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver

from .builder import build_graph
from .nodes import PipelineDependencies
from .state import AnalysisState, initial_state


class AnalysisExecutor:
    def __init__(self, deps: PipelineDependencies, checkpointer: BaseCheckpointSaver | None = None) -> None:
        self._graph = build_graph(deps, checkpointer=checkpointer)

    async def run_analysis(
        self, target_url: str, options: dict[str, Any] | None = None, *, thread_id: str | None = None
    ) -> AnalysisState:
        """Run the full pipeline synchronously and return the final state."""
        thread_id = thread_id or str(uuid.uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        return await self._graph.ainvoke(initial_state(target_url, options), config)

    async def get_status(self, thread_id: str) -> AnalysisState | None:
        """Poll the checkpointed state for a previously started (or completed) run."""
        config = {"configurable": {"thread_id": thread_id}}
        snapshot = await self._graph.aget_state(config)
        return snapshot.values if snapshot else None
