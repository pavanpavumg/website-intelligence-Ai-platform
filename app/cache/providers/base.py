from __future__ import annotations

from abc import ABC
from abc import abstractmethod
from typing import Any


class CacheProvider(ABC):
    """
    Base interface for every cache backend.
    """

    @abstractmethod
    async def get(
        self,
        key: str,
    ) -> Any | None:
        ...

    @abstractmethod
    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
    ) -> None:
        ...

    @abstractmethod
    async def delete(
        self,
        key: str,
    ) -> None:
        ...

    @abstractmethod
    async def exists(
        self,
        key: str,
    ) -> bool:
        ...

    @abstractmethod
    async def clear(self) -> None:
        ...
