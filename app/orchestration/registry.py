from __future__ import annotations

import asyncio

from loguru import logger

from ..agents.base import AgentMetadata, BaseAgent
from .exceptions import AgentAlreadyRegisteredError, AgentNotFoundError


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, type[BaseAgent]] = {}

    def register(self, agent_cls: type[BaseAgent]) -> None:
        name = agent_cls.metadata.name
        if name in self._agents:
            raise AgentAlreadyRegisteredError(name)
        self._agents[name] = agent_cls
        logger.info("Registered agent '{}' (depends_on={})", name, agent_cls.metadata.depends_on)

    def unregister(self, name: str) -> None:
        self._agents.pop(name, None)

    def get(self, name: str) -> type[BaseAgent]:
        try:
            return self._agents[name]
        except KeyError as exc:
            raise AgentNotFoundError(name) from exc

    def has(self, name: str) -> bool:
        return name in self._agents

    def all_metadata(self) -> dict[str, AgentMetadata]:
        return {name: cls.metadata for name, cls in self._agents.items()}

    async def health_check_all(self) -> dict[str, bool]:
        """
        Run every registered agent's health_check() concurrently.
        """

        async def _check(name: str, cls: type[BaseAgent]) -> tuple[str, bool]:
            try:
                instance = cls()
                healthy = await instance.health_check()
                return name, healthy
            except Exception as exc:  # noqa: BLE001
                logger.warning("Health check failed for '{}': {}", name, exc)
                return name, False

        results = await asyncio.gather(*(_check(n, c) for n, c in self._agents.items()))
        return dict(results)
