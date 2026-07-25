from __future__ import annotations

import asyncio

import pytest

from app.agents.base import AgentMetadata, BaseAgent, WorkflowContext
from app.orchestration.exceptions import (
    AgentAlreadyRegisteredError,
    AgentNotFoundError,
    CircularDependencyError,
    PlanningError,
)
from app.orchestration.orchestrator import AgentOrchestrator, AgentRunStatus
from app.orchestration.planner import WorkflowPlanner
from app.orchestration.registry import AgentRegistry


class _Agent(BaseAgent):
    """Generic test agent — records that it ran and returns a fixed value."""

    def __init__(self, name: str, depends_on: tuple[str, ...] = (), fail: bool = False, delay: float = 0.0):
        self.metadata = AgentMetadata(name=name, depends_on=depends_on)
        self._fail = fail
        self._delay = delay

    async def run(self, input_data, context: WorkflowContext):
        if self._delay:
            await asyncio.sleep(self._delay)
        if self._fail:
            raise RuntimeError(f"{self.metadata.name} failed on purpose")
        return f"{self.metadata.name}-output"


def _agent_cls(name: str, depends_on: tuple[str, ...] = (), fail: bool = False, max_retries: int = 0):
    """Build a one-off BaseAgent subclass with the given metadata."""
    metadata = AgentMetadata(name=name, depends_on=depends_on, max_retries=max_retries, timeout_seconds=5.0)

    if fail:
        class _Cls(BaseAgent):
            async def run(self, input_data, context):
                raise RuntimeError(f"{name} failed")
    else:
        class _Cls(BaseAgent):
            async def run(self, input_data, context):
                return f"{name}-output"

    _Cls.metadata = metadata
    _Cls.__name__ = f"Agent_{name}"
    return _Cls


# ---------- Registry ----------

def test_register_and_get():
    registry = AgentRegistry()
    registry.register(_agent_cls("a"))
    assert registry.has("a")
    assert registry.get("a").metadata.name == "a"


def test_duplicate_registration_raises():
    registry = AgentRegistry()
    registry.register(_agent_cls("a"))
    with pytest.raises(AgentAlreadyRegisteredError):
        registry.register(_agent_cls("a"))


def test_get_unknown_agent_raises():
    registry = AgentRegistry()
    with pytest.raises(AgentNotFoundError):
        registry.get("nope")


# ---------- Planner ----------

def _registry_with_diamond() -> AgentRegistry:
    """web_crawler -> {competitor_discovery, competitor_crawler} -> seo_audit -> performance"""
    registry = AgentRegistry()
    registry.register(_agent_cls("web_crawler"))
    registry.register(_agent_cls("competitor_discovery", depends_on=("web_crawler",)))
    registry.register(_agent_cls("competitor_crawler", depends_on=("web_crawler",)))
    registry.register(
        _agent_cls("seo_audit", depends_on=("competitor_discovery", "competitor_crawler"))
    )
    registry.register(_agent_cls("performance", depends_on=("seo_audit",)))
    return registry


def test_plan_diamond_dependency_produces_correct_stages():
    registry = _registry_with_diamond()
    planner = WorkflowPlanner(registry)

    plan = planner.plan(["performance"])

    assert plan.stages[0] == ("web_crawler",)
    assert set(plan.stages[1]) == {"competitor_crawler", "competitor_discovery"}
    assert plan.stages[2] == ("seo_audit",)
    assert plan.stages[3] == ("performance",)


def test_plan_pulls_in_transitive_dependencies_automatically():
    registry = _registry_with_diamond()
    planner = WorkflowPlanner(registry)

    plan = planner.plan(["seo_audit"])

    assert "web_crawler" in plan.all_agents
    assert "performance" not in plan.all_agents  # not requested, not a dependency of seo_audit


def test_plan_requesting_independent_agents_puts_them_in_same_stage():
    registry = AgentRegistry()
    registry.register(_agent_cls("a"))
    registry.register(_agent_cls("b"))
    planner = WorkflowPlanner(registry)

    plan = planner.plan(["a", "b"])

    assert len(plan.stages) == 1
    assert set(plan.stages[0]) == {"a", "b"}


def test_circular_dependency_raises():
    registry = AgentRegistry()
    registry.register(_agent_cls("a", depends_on=("b",)))
    registry.register(_agent_cls("b", depends_on=("a",)))
    planner = WorkflowPlanner(registry)

    with pytest.raises(CircularDependencyError):
        planner.plan(["a"])


def test_missing_dependency_raises():
    registry = AgentRegistry()
    registry.register(_agent_cls("a", depends_on=("nonexistent",)))
    planner = WorkflowPlanner(registry)

    with pytest.raises(AgentNotFoundError):
        planner.plan(["a"])


def test_empty_request_raises():
    registry = AgentRegistry()
    planner = WorkflowPlanner(registry)
    with pytest.raises(PlanningError):
        planner.plan([])


# ---------- Orchestrator ----------

@pytest.mark.asyncio
async def test_orchestrator_runs_full_chain_successfully():
    registry = _registry_with_diamond()
    orchestrator = AgentOrchestrator(registry)

    result = await orchestrator.execute(["performance"], request={"url": "https://example.com"})

    assert result.all_succeeded
    assert result.results["performance"].output == "performance-output"


@pytest.mark.asyncio
async def test_failed_dependency_skips_downstream_agents():
    registry = AgentRegistry()
    registry.register(_agent_cls("a", fail=True))
    registry.register(_agent_cls("b", depends_on=("a",)))
    registry.register(_agent_cls("c", depends_on=("b",)))
    orchestrator = AgentOrchestrator(registry)

    result = await orchestrator.execute(["c"], request={})

    assert result.results["a"].status == AgentRunStatus.FAILURE
    assert result.results["b"].status == AgentRunStatus.SKIPPED
    assert result.results["c"].status == AgentRunStatus.SKIPPED


@pytest.mark.asyncio
async def test_independent_branch_still_succeeds_when_sibling_fails():
    registry = AgentRegistry()
    registry.register(_agent_cls("root"))
    registry.register(_agent_cls("bad_branch", depends_on=("root",), fail=True))
    registry.register(_agent_cls("good_branch", depends_on=("root",)))
    orchestrator = AgentOrchestrator(registry)

    result = await orchestrator.execute(["bad_branch", "good_branch"], request={})

    assert result.results["bad_branch"].status == AgentRunStatus.FAILURE
    assert result.results["good_branch"].status == AgentRunStatus.SUCCESS


@pytest.mark.asyncio
async def test_agent_retries_before_failing():
    registry = AgentRegistry()

    class _FlakyAgent(BaseAgent):
        metadata = AgentMetadata(name="flaky", max_retries=2, timeout_seconds=5.0, retry_backoff_seconds=0.01)
        attempts = 0

        async def run(self, input_data, context):
            _FlakyAgent.attempts += 1
            if _FlakyAgent.attempts < 3:
                raise RuntimeError("transient failure")
            return "recovered"

    registry.register(_FlakyAgent)
    orchestrator = AgentOrchestrator(registry)

    result = await orchestrator.execute(["flaky"], request={})

    assert result.results["flaky"].status == AgentRunStatus.SUCCESS
    assert result.results["flaky"].output == "recovered"
    assert result.results["flaky"].attempts == 3


@pytest.mark.asyncio
async def test_agent_timeout_is_reported_as_failure():
    registry = AgentRegistry()

    class _HangingAgent(BaseAgent):
        metadata = AgentMetadata(name="hanging", timeout_seconds=0.05)

        async def run(self, input_data, context):
            await asyncio.sleep(10)

    registry.register(_HangingAgent)
    orchestrator = AgentOrchestrator(registry)

    result = await orchestrator.execute(["hanging"], request={})

    assert result.results["hanging"].status == AgentRunStatus.FAILURE
    assert "timed out" in result.results["hanging"].error
