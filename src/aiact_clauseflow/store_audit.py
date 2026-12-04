"""Append-only, tamper-evident audit log.

The log is a per-tenant hash chain. Each event stores
    entry_hash = sha256(prev_hash + canonical(body))
so rewriting, reordering or deleting history breaks `verify()`.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from . import store_tx

GENESIS = "GENESIS"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class AuditLog:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS audit_events (
                   seq        INTEGER PRIMARY KEY AUTOINCREMENT,
                   tenant_id  TEXT NOT NULL,
                   case_id    TEXT NOT NULL,
                   event_type TEXT NOT NULL,
                   actor_id   TEXT NOT NULL,
                   actor_role TEXT NOT NULL,
                   from_state TEXT,
                   to_state   TEXT,
                   payload    TEXT NOT NULL,
                   created_at TEXT NOT NULL,
                   prev_hash  TEXT NOT NULL,
                   entry_hash TEXT NOT NULL
               )"""
        )
        self.conn.commit()

    def append(self, *, tenant_id: str, case_id: str, event_type: str, actor_id: str,
               actor_role: str, from_state: str | None, to_state: str | None,
               payload: dict[str, Any] | None = None) -> dict[str, Any]:
        row = self.conn.execute(
            "SELECT entry_hash FROM audit_events WHERE tenant_id=? ORDER BY seq DESC LIMIT 1",
            (tenant_id,),
        ).fetchone()
        prev_hash = row[0] if row else GENESIS
        body = {
            "tenant_id": tenant_id, "case_id": case_id, "event_type": event_type,
            "actor_id": actor_id, "actor_role": actor_role,
            "from_state": from_state, "to_state": to_state,
            "payload": payload or {}, "created_at": _now(),
        }
        entry_hash = hashlib.sha256((prev_hash + _canonical(body)).encode("utf-8")).hexdigest()
        self.conn.execute(
            "INSERT INTO audit_events (tenant_id, case_id, event_type, actor_id, actor_role,"
            " from_state, to_state, payload, created_at, prev_hash, entry_hash)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (tenant_id, case_id, event_type, actor_id, actor_role, from_state, to_state,
             _canonical(body["payload"]), body["created_at"], prev_hash, entry_hash),
        )
        store_tx.commit_if_idle(self.conn)
        return {**body, "prev_hash": prev_hash, "entry_hash": entry_hash}

    def events(self, tenant_id: str, case_id: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT event_type, actor_id, actor_role, from_state, to_state,"
            " created_at, entry_hash FROM audit_events"
            " WHERE tenant_id=? AND case_id=? ORDER BY seq ASC",
            (tenant_id, case_id),
        ).fetchall()
        keys = ("event_type", "actor_id", "actor_role", "from_state", "to_state",
                "created_at", "entry_hash")
        return [dict(zip(keys, r)) for r in rows]

    def verify(self, tenant_id: str | None = None) -> tuple[bool, int | None]:
        """Recompute the chain. Returns (ok, first_bad_seq)."""
        if tenant_id is not None:
            return self._verify_tenant(tenant_id)
        tenants = [r[0] for r in self.conn.execute(
            "SELECT DISTINCT tenant_id FROM audit_events")]
        for tid in tenants:
            ok, bad = self._verify_tenant(tid)
            if not ok:
                return False, bad
        return True, None

    def _verify_tenant(self, tenant_id: str) -> tuple[bool, int | None]:
        prev_hash = GENESIS
        rows = self.conn.execute(
            "SELECT seq, tenant_id, case_id, event_type, actor_id, actor_role,"
            " from_state, to_state, payload, created_at, prev_hash, entry_hash"
            " FROM audit_events WHERE tenant_id=? ORDER BY seq ASC",
            (tenant_id,),
        )
        for row in rows:
            (seq, tid, case_id, event_type, actor_id, actor_role,
             from_state, to_state, payload, created_at, stored_prev, stored_hash) = row
            body = {
                "tenant_id": tid, "case_id": case_id, "event_type": event_type,
                "actor_id": actor_id, "actor_role": actor_role,
                "from_state": from_state, "to_state": to_state,
                "payload": json.loads(payload), "created_at": created_at,
            }
            digest = hashlib.sha256(
                (prev_hash + _canonical(body)).encode("utf-8")).hexdigest()
            if stored_prev != prev_hash or stored_hash != digest:
                return False, seq
            prev_hash = stored_hash
        return True, None
