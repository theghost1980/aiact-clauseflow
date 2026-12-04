"""Tenant-scoped case repository.

`get()` filters by `tenant_id`; a cross-tenant read is indistinguishable from
"does not exist". Risks are stored as a JSON blob inside the row (pragmatic for
this slice; a normalised risks table is a later step).
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any

from .domain import Case, Risk, Severity, State
from .store_audit import _now
from . import store_tx


class CaseRepository:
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
            " updated_at=excluded.updated_at"
            " WHERE cases.tenant_id = excluded.tenant_id",
            (case.id, case.tenant_id, case.title, case.author_id, case.clause_id,
             case.state.value, case.reviewer_id, self._risks_to_json(case.risks), _now()),
        )
        store_tx.commit_if_idle(self.conn)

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
