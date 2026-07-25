from __future__ import annotations

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver


def get_checkpointer(environment: str, *, database_url: str | None = None) -> BaseCheckpointSaver:
    if environment == "production":
        if not database_url:
            raise ValueError("database_url is required for production checkpointing")
        from langgraph.checkpoint.postgres import PostgresSaver

        return PostgresSaver.from_conn_string(database_url)

    return InMemorySaver()
