import pytest

from app.cache.cache_keys import CacheKeys
from app.cache.cache_manager import CacheManager
from app.cache.providers.memory import MemoryCache
from app.cache.serializer import JsonSerializer


@pytest.mark.asyncio
async def test_cache_system():
    cache = MemoryCache()
    manager = CacheManager(cache)

    key = CacheKeys.snapshot("https://example.com")
    
    # 1. Test loader fallback (miss)
    loader_calls = 0
    async def dummy_loader():
        nonlocal loader_calls
        loader_calls += 1
        return {"data": "snapshot-1"}

    val1 = await manager.get_or_set(key, dummy_loader, ttl=10)
    assert val1 == {"data": "snapshot-1"}
    assert loader_calls == 1

    # 2. Test cache hit
    val2 = await manager.get_or_set(key, dummy_loader, ttl=10)
    assert val2 == {"data": "snapshot-1"}
    assert loader_calls == 1  # Loader should not be called again!

    # 3. Test delete and exists
    assert await cache.exists(key) is True
    await cache.delete(key)
    assert await cache.exists(key) is False

    # 4. Test serialization
    serialized = JsonSerializer.dumps({"nested": [1, 2, 3]})
    deserialized = JsonSerializer.loads(serialized)
    assert deserialized == {"nested": [1, 2, 3]}
