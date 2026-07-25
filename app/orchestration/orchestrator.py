from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from time import perf_counter
from typing import Any

from loguru import logger

from ..agents.base import WorkflowContext
from .exceptions import AgentExecutionError
from .planner import ExecutionPlan, WorkflowPlanner
from .registry import AgentRegistry


class AgentRunStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED = "skipped"


@dataclass(slots=True)
class AgentRunResult:
    agent_name: str
    status: AgentRunStatus
    output: Any = None
    error: str | None = None
    duration_seconds: float = 0.0
    attempts: int = 0


@dataclass(slots=True)
class WorkflowResult:
    results: dict[str, AgentRunResult] = field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None

    @property
    def succeeded(self) -> dict[str, AgentRunResult]:
        return {k: v for k, v in self.results.items() if v.status == AgentRunStatus.SUCCESS}

    @property
    def failed(self) -> dict[str, AgentRunResult]:
        return {k: v for k, v in self.results.items() if v.status == AgentRunStatus.FAILURE}

    @property
    def all_succeeded(self) -> bool:
        return all(r.status == AgentRunStatus.SUCCESS for r in self.results.values())


class AgentOrchestrator:
    def __init__(self, registry: AgentRegistry, planner: WorkflowPlanner | None = None) -> None:
        self._registry = registry
        self._planner = planner or WorkflowPlanner(registry)

    async def execute(self, requested_agents: list[str], request: Any) -> WorkflowResult:
        plan = self._planner.plan(requested_agents)
        return await self.execute_plan(plan, request)

    async def execute_plan(self, plan: ExecutionPlan, request: Any) -> WorkflowResult:
        started = datetime.now(UTC)
        context = WorkflowContext(request=request)
        workflow_result = WorkflowResult(started_at=started)
        failed_or_skipped: set[str] = set()

        logger.info("Executing workflow: {} stage(s), {} agent(s)", len(plan.stages), len(plan.all_agents))

        for stage_index, stage in enumerate(plan.stages):
            logger.info("Stage {}: {}", stage_index, stage)

            runnable = []
            for agent_name in stage:
                deps = self._registry.get(agent_name).metadata.depends_on
                if any(dep in failed_or_skipped for dep in deps):
                    workflow_result.results[agent_name] = AgentRunResult(
                        agent_name=agent_name, status=AgentRunStatus.SKIPPED
                    )
                    failed_or_skipped.add(agent_name)
                    logger.warning("Skipping '{}' — a dependency failed", agent_name)
                else:
                    runnable.append(agent_name)

            if runnable:
                stage_results = await asyncio.gather(
                    *(self._run_agent_with_retries(name, context) for name in runnable)
                )
                for result in stage_results:
                    workflow_result.results[result.agent_name] = result
                    if result.status == AgentRunStatus.SUCCESS:
                        context.set_output(result.agent_name, result.output)
                    else:
                        failed_or_skipped.add(result.agent_name)

        workflow_result.completed_at = datetime.now(UTC)
        logger.info(
            "Workflow complete: {}/{} succeeded",
            len(workflow_result.succeeded),
            len(plan.all_agents),
        )
        return workflow_result

    async def _run_agent_with_retries(self, agent_name: str, context: WorkflowContext) -> AgentRunResult:
        agent_cls = self._registry.get(agent_name)
        metadata = agent_cls.metadata
        agent = agent_cls()

        attempts = 0
        last_error: Exception | None = None
        timer = perf_counter()

        while attempts <= metadata.max_retries:
            attempts += 1
            try:
                output = await asyncio.wait_for(
                    agent.run(context.request, context), timeout=metadata.timeout_seconds
                )
                return AgentRunResult(
                    agent_name=agent_name,
                    status=AgentRunStatus.SUCCESS,
                    output=output,
                    duration_seconds=perf_counter() - timer,
                    attempts=attempts,
                )
            except asyncio.TimeoutError as exc:
                last_error = AgentExecutionError(
                    agent_name, f"timed out after {metadata.timeout_seconds}s", cause=exc
                )
            except Exception as exc:  # noqa: BLE001
                last_error = AgentExecutionError(agent_name, str(exc), cause=exc)

            if attempts <= metadata.max_retries:
                logger.warning(
                    "Agent '{}' failed (attempt {}/{}), retrying: {}",
                    agent_name,
                    attempts,
                    metadata.max_retries + 1,
                    last_error,
                )
                await asyncio.sleep(metadata.retry_backoff_seconds * attempts)

        logger.error("Agent '{}' failed after {} attempt(s): {}", agent_name, attempts, last_error)
        return AgentRunResult(
            agent_name=agent_name,
            status=AgentRunStatus.FAILURE,
            error=str(last_error),
            duration_seconds=perf_counter() - timer,
            attempts=attempts,
        )
