"""Persistence: SQLite cases + a tamper-evident, append-only audit log.

Design notes:
  * Tenant isolation is enforced in the query: `get()` filters by `tenant_id`
    and a cross-tenant read is indistinguishable from "does not exist".
  * The audit log is a per-tenant hash chain. Each event stores
        entry_hash = sha256(prev_hash + canonical(body))
    so rewriting, reordering or deleting history breaks `verify()`.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .domain import Case, Risk, Severity, State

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
        self.conn.commit()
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


class CaseRepository:
    """Stores the case aggregate. Risks are a JSON blob inside the row:
    pragmatic for this slice; a normalised risks table is a later step."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS cases (
                   id          TEXT PRIMARY KEY,
                   tenant_id   TEXT NOT NULL,
                   title       TEXT NOT NULL,
                   author_id   TEXT NOT NULL,
                   clause_id   TEXT NOT NULL,
                   state       TEXT NOT NULL,
                   reviewer_id TEXT,
                   risks       TEXT NOT NULL,
                   updated_at  TEXT NOT NULL
               )"""
        )
        self.conn.commit()

    @staticmethod
    def _risks_to_json(risks: list[Risk]) -> str:
        return json.dumps([
            {"id": r.id, "title": r.title, "severity": r.severity.value,
             "legal_citation": r.legal_citation, "mitigation": r.mitigation,
             "tested": r.tested}
            for r in risks
        ])

    @staticmethod
    def _row_to_case(row: tuple[Any, ...]) -> Case:
        cid, tid, title, author_id, clause_id, state, reviewer_id, risks_json = row
        risks = [
            Risk(id=r["id"], title=r["title"], severity=Severity(r["severity"]),
                 legal_citation=r["legal_citation"], mitigation=r["mitigation"],
                 tested=r["tested"])
            for r in json.loads(risks_json)
        ]
        return Case(id=cid, tenant_id=tid, title=title, author_id=author_id,
                    clause_id=clause_id, state=State(state), reviewer_id=reviewer_id,
                    risks=risks)

    def save(self, case: Case) -> None:
        self.conn.execute(
            "INSERT INTO cases (id, tenant_id, title, author_id, clause_id, state,"
            " reviewer_id, risks, updated_at) VALUES (?,?,?,?,?,?,?,?,?)"
            " ON CONFLICT(id) DO UPDATE SET title=excluded.title, state=excluded.state,"
            " reviewer_id=excluded.reviewer_id, risks=excluded.risks,"
            " updated_at=excluded.updated_at",
            (case.id, case.tenant_id, case.title, case.author_id, case.clause_id,
             case.state.value, case.reviewer_id, self._risks_to_json(case.risks), _now()),
        )
        self.conn.commit()

    def get(self, tenant_id: str, case_id: str) -> Case:
        row = self.conn.execute(
            "SELECT id, tenant_id, title, author_id, clause_id, state, reviewer_id, risks"
            " FROM cases WHERE id=? AND tenant_id=?",
            (case_id, tenant_id),
        ).fetchone()
        if row is None:
            raise KeyError(case_id)
        return self._row_to_case(row)

    def list(self, tenant_id: str) -> list[Case]:
        rows = self.conn.execute(
            "SELECT id, tenant_id, title, author_id, clause_id, state, reviewer_id, risks"
            " FROM cases WHERE tenant_id=? ORDER BY updated_at ASC",
            (tenant_id,),
        ).fetchall()
        return [self._row_to_case(r) for r in rows]


class Database:
    """Small facade: one connection, cases + audit."""

    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.cases = CaseRepository(self.conn)
        self.audit = AuditLog(self.conn)

    def close(self) -> None:
        self.conn.close()
