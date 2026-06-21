"""LangGraph checkpointer factory — persists graph state to Postgres or memory."""
from __future__ import annotations

import os
from langgraph.checkpoint.memory import MemorySaver


def get_checkpointer():
    """
    Return a LangGraph checkpointer based on env config.

    - LANGGRAPH_CHECKPOINT_BACKEND=postgres → AsyncPostgresSaver
    - LANGGRAPH_CHECKPOINT_BACKEND=memory   → MemorySaver (dev only)
    """
    backend = os.getenv("LANGGRAPH_CHECKPOINT_BACKEND", "memory")

    if backend == "postgres":
        try:
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
            db_url = os.environ["DATABASE_URL"].replace("+asyncpg", "")
            return AsyncPostgresSaver.from_conn_string(db_url)
        except ImportError:
            return MemorySaver()

    return MemorySaver()
