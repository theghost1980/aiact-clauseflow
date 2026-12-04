"""Application service: the single seam the API calls.

Every mutation runs inside one database transaction, so the case write and its
audit event commit together or roll back together: a state change can never
exist without its audit record (and vice versa).
"""
from __future__ import annotations

from .clauses.base import ClauseRegistry
from .domain import Case, Risk, Role, Severity, State
from .store import Database


class RiskWorkflowService:
    def __init__(self, db: Database, clauses: ClauseRegistry):
        self.db = db
        self.clauses = clauses

    def create_case(self, *, tenant_id: str, title: str, author_id: str,
                    clause_id: str) -> Case:
        clause = self.clauses.get(clause_id)  # raises UnknownClause
        case = Case.new(tenant_id, title, author_id, clause.id)
        with self.db.transaction():
            self.db.cases.save(case)
            self.db.audit.append(
                tenant_id=tenant_id, case_id=case.id, event_type="CASE_CREATED",
                actor_id=author_id, actor_role=Role.AUTHOR.value,
                from_state=None, to_state=case.state.value,
                payload={"title": title, "clause_id": clause.id},
            )
        return case

    def add_risk(self, *, tenant_id: str, case_id: str, actor_id: str, actor_role: str,
                 title: str, severity: str, legal_citation: str,
                 mitigation: str | None = None, tested: bool = False) -> Risk:
        with self.db.transaction():
            case = self.db.cases.get(tenant_id, case_id)
            risk = Risk.new(title, Severity(severity), legal_citation, mitigation, tested)
            case.risks.append(risk)
            self.db.cases.save(case)
            self.db.audit.append(
                tenant_id=tenant_id, case_id=case_id, event_type="RISK_ADDED",
                actor_id=actor_id, actor_role=actor_role,
                from_state=case.state.value, to_state=case.state.value,
                payload={"risk_id": risk.id, "severity": risk.severity.value,
                         "legal_citation": risk.legal_citation},
            )
        return risk

    def transition(self, *, tenant_id: str, case_id: str, to_state: str,
                   actor_id: str, actor_role: str) -> Case:
        with self.db.transaction():
            case = self.db.cases.get(tenant_id, case_id)
            from_state = case.state
            clause = self.clauses.get(case.clause_id)
            case.transition(State(to_state), actor_id, Role(actor_role), policy=clause)
            self.db.cases.save(case)
            self.db.audit.append(
                tenant_id=tenant_id, case_id=case_id, event_type="STATE_CHANGED",
                actor_id=actor_id, actor_role=actor_role,
                from_state=from_state.value, to_state=case.state.value, payload={},
            )
        return case

    def sign_off(self, *, tenant_id: str, case_id: str, actor_id: str,
                 actor_role: str) -> Case:
        return self.transition(tenant_id=tenant_id, case_id=case_id,
                               to_state=State.SIGNED_OFF.value,
                               actor_id=actor_id, actor_role=actor_role)

    def get_case(self, tenant_id: str, case_id: str) -> Case:
        return self.db.cases.get(tenant_id, case_id)

    def audit_trail(self, tenant_id: str, case_id: str) -> list[dict]:
        self.db.cases.get(tenant_id, case_id)  # tenant-scoped existence check
        return self.db.audit.events(tenant_id, case_id)
