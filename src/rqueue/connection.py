"""The asyncpg types rqueue accepts.

A connection borrowed from a pool is a `PoolConnectionProxy`, not an
`asyncpg.Connection`, so every call that takes a connection accepts both.
"""

from __future__ import annotations

from collections.abc import Mapping
from contextlib import AbstractAsyncContextManager
from typing import Any, Protocol

import asyncpg
from asyncpg.pool import PoolConnectionProxy

type Connection = asyncpg.Connection | PoolConnectionProxy

# A row from a query, or a plain mapping built by a test or the recording queue.
type Row = Mapping[str, Any] | asyncpg.Record


class ConnectionSource(Protocol):
    """Anything that lends a connection: an `asyncpg.Pool`, or one connection."""

    def acquire(self) -> AbstractAsyncContextManager[Connection]: ...
