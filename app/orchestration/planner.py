from __future__ import annotations

from dataclasses import dataclass

from .exceptions import AgentNotFoundError, CircularDependencyError, PlanningError
from .registry import AgentRegistry


@dataclass(frozen=True, slots=True)
class ExecutionPlan:
    stages: tuple[tuple[str, ...], ...]

    @property
    def all_agents(self) -> tuple[str, ...]:
        return tuple(name for stage in self.stages for name in stage)


class WorkflowPlanner:
    def __init__(self, registry: AgentRegistry) -> None:
        self._registry = registry

    def plan(self, requested_agents: list[str]) -> ExecutionPlan:
        """
        Build an execution plan for `requested_agents`.
        """
        if not requested_agents:
            raise PlanningError("Cannot plan an empty set of agents")

        required = self._resolve_transitive_dependencies(requested_agents)
        return ExecutionPlan(stages=self._topological_stages(required))

    def _resolve_transitive_dependencies(self, requested: list[str]) -> set[str]:
        required: set[str] = set()
        stack = list(requested)

        while stack:
            name = stack.pop()
            if name in required:
                continue
            if not self._registry.has(name):
                raise AgentNotFoundError(name)

            required.add(name)
            metadata = self._registry.get(name).metadata
            for dep in metadata.depends_on:
                if not self._registry.has(dep):
                    raise AgentNotFoundError(dep)
                stack.append(dep)

        return required

    def _topological_stages(self, agent_names: set[str]) -> tuple[tuple[str, ...], ...]:
        in_degree: dict[str, int] = {}
        dependents: dict[str, list[str]] = {name: [] for name in agent_names}

        for name in agent_names:
            deps_in_scope = [d for d in self._registry.get(name).metadata.depends_on if d in agent_names]
            in_degree[name] = len(deps_in_scope)
            for dep in deps_in_scope:
                dependents[dep].append(name)

        stages: list[tuple[str, ...]] = []
        remaining = set(agent_names)

        while remaining:
            ready = sorted(name for name in remaining if in_degree[name] == 0)

            if not ready:
                raise CircularDependencyError(sorted(remaining))

            stages.append(tuple(ready))

            for name in ready:
                remaining.discard(name)
                for dependent in dependents[name]:
                    in_degree[dependent] -= 1

        return tuple(stages)
