"""Transaction helper shared by the repositories.

`Database.transaction()` marks the connection as "in a transaction" so that
`CaseRepository.save()` and `AuditLog.append()` defer their commit: the case
write and its audit event then commit together, or roll back together. Outside a
transaction each write commits on its own, so the repositories stay usable
standalone.

Not reentrant: nest only through `Database.transaction()` if you also handle the
depth. Kept intentionally simple for this slice.
"""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

_in_tx: set[int] = set()


def commit_if_idle(conn: sqlite3.Connection) -> None:
    """Commit now, unless a `transaction()` block owns the commit."""
    if id(conn) not in _in_tx:
        conn.commit()


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[None]:
    _in_tx.add(id(conn))
    try:
        yield
    except BaseException:
        conn.rollback()
        _in_tx.discard(id(conn))
        raise
    _in_tx.discard(id(conn))
    conn.commit()
