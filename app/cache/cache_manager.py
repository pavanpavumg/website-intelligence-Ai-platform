from __future__ import annotations

from .providers.base import CacheProvider


class CacheManager:

    def __init__(
        self,
        provider: CacheProvider,
    ):

        self.provider = provider

    async def get_or_set(
        self,
        key: str,
        loader,
        ttl: int,
    ):

        cached = await self.provider.get(
            key,
        )

        if cached is not None:

            return cached

        value = await loader()

        await self.provider.set(
            key,
            value,
            ttl,
        )

        return value
