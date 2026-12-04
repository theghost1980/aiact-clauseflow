"""Persistence facade.

Re-exports the repositories so existing imports keep working:
    from aiact_clauseflow.store import Database
"""
from __future__ import annotations

import sqlite3

from .store_audit import GENESIS, AuditLog
from .store_cases import CaseRepository

__all__ = ["Database", "AuditLog", "CaseRepository", "GENESIS"]


class Database:
    """One connection, cases + audit."""

    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.cases = CaseRepository(self.conn)
        self.audit = AuditLog(self.conn)

    def close(self) -> None:
        self.conn.close()
