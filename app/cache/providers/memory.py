from __future__ import annotations

import asyncio
import time
from typing import Any

from .base import CacheProvider


class MemoryCache(CacheProvider):

    def __init__(self):

        self._cache: dict[str, tuple[Any, float | None]] = {}

        self._lock = asyncio.Lock()

    async def get(
        self,
        key: str,
    ) -> Any | None:

        async with self._lock:

            item = self._cache.get(key)

            if item is None:
                return None

            value, expires = item

            if expires is not None and expires < time.time():

                del self._cache[key]

                return None

            return value

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
    ) -> None:

        expiry = None

        if ttl:

            expiry = time.time() + ttl

        async with self._lock:

            self._cache[key] = (
                value,
                expiry,
            )

    async def delete(
        self,
        key: str,
    ) -> None:

        async with self._lock:

            self._cache.pop(
                key,
                None,
            )

    async def exists(
        self,
        key: str,
    ) -> bool:

        return await self.get(key) is not None

    async def clear(self):

        async with self._lock:

            self._cache.clear()
