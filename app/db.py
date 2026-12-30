import os

import psycopg
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from psycopg_pool import ConnectionPool

_ALLOWED_MSGPACK_MODULES = [
    ("app.cv", "CVProfile"),
    ("app.matching", "Requirement"),
    ("app.matching", "MatchResult"),
]

_POOL: ConnectionPool | None = None
_SAVER: BaseCheckpointSaver | None = None


def check_db() -> bool:
    url = os.getenv("DATABASE_URL")
    if not url:
        return False
    try:
        with psycopg.connect(url, connect_timeout=2) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return True
    except Exception:
        return False


def get_checkpointer() -> BaseCheckpointSaver:
    """Return a PostgresSaver when DATABASE_URL is configured, else MemorySaver."""
    global _POOL, _SAVER
    if _SAVER is not None:
        return _SAVER

    serde = JsonPlusSerializer(allowed_msgpack_modules=_ALLOWED_MSGPACK_MODULES)
    url = os.getenv("DATABASE_URL", "").strip()
    if url:
        _POOL = ConnectionPool(
            conninfo=url,
            kwargs={"autocommit": True},
            open=True,
        )
        saver = PostgresSaver(_POOL, serde=serde)
        saver.setup()
        _SAVER = saver
        return _SAVER

    _SAVER = MemorySaver(serde=serde)
    return _SAVER
