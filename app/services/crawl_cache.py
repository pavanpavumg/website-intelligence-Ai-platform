from __future__ import annotations

import time


class CrawlCache:

    def __init__(self):

        self.cache = {}

        self.ttl = 3600

    def get(
        self,
        url: str,
    ):

        value = self.cache.get(url)

        if value is None:
            return None

        timestamp, data = value

        if time.time() - timestamp > self.ttl:

            del self.cache[url]

            return None

        return data

    def set(
        self,
        url: str,
        data,
    ):

        self.cache[url] = (
            time.time(),
            data,
        )
