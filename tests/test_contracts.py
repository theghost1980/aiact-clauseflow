"""Contract and invariant tests.

1. Every registered clause satisfies `ClauseProtocol`.
2. Every mutation writes exactly one audit event, and the chain stays valid.
"""
from __future__ import annotations

import pytest

from aiact_clauseflow.clauses import ClauseProtocol, registry
from aiact_clauseflow.domain import Case
from aiact_clauseflow.service import RiskWorkflowService
from aiact_clauseflow.store import Database


@pytest.mark.parametrize("clause", registry.all(), ids=lambda c: c.id)
def test_registered_clause_satisfies_protocol(clause: ClauseProtocol) -> None:
    assert isinstance(clause, ClauseProtocol)
    assert clause.id and clause.framework and clause.reference and clause.title
    states = clause.states()
    assert isinstance(states, tuple) and states
    assert isinstance(clause.severity_requires_mitigation(), frozenset)
    assert isinstance(clause.required_risk_fields(), tuple)
    # blockers must accept a case and return a list
    empty = Case.new("t1", "c", "alice", clause.id)
    assert isinstance(clause.blockers(empty), list)


def test_every_registered_clause_is_reachable_by_id() -> None:
    for clause in registry.all():
        assert registry.get(clause.id) is clause


def test_exactly_one_audit_event_per_mutation() -> None:
    db = Database(":memory:")
    svc = RiskWorkflowService(db, registry)
    case = svc.create_case(tenant_id="t1", title="Art. 9 RM", author_id="alice",
                           clause_id="EU_AIA_ART_9")

    def events() -> list[dict]:
        return db.audit.events("t1", case.id)

    assert len(events()) == 1 and events()[0]["event_type"] == "CASE_CREATED"

    svc.add_risk(tenant_id="t1", case_id=case.id, actor_id="alice", actor_role="AUTHOR",
                 title="Discriminatory scoring", severity="HIGH",
                 legal_citation="Art. 9(2)(a)", mitigation="Red-team", tested=True)
    assert len(events()) == 2 and events()[-1]["event_type"] == "RISK_ADDED"

    for state in ("RISK_IDENTIFIED", "ASSESSED", "MITIGATION_PLANNED", "PENDING_SIGNOFF"):
        svc.transition(tenant_id="t1", case_id=case.id, to_state=state,
                       actor_id="alice", actor_role="AUTHOR")
    assert len(events()) == 6
    assert [e["event_type"] for e in events()].count("STATE_CHANGED") == 4

    svc.sign_off(tenant_id="t1", case_id=case.id, actor_id="bob", actor_role="REVIEWER")
    assert len(events()) == 7 and events()[-1]["to_state"] == "SIGNED_OFF"

    # A full lifecycle never breaks the chain.
    assert db.audit.verify("t1") == (True, None)
    db.close()


def test_failed_mutation_does_not_write_an_event() -> None:
    db = Database(":memory:")
    svc = RiskWorkflowService(db, registry)
    case = svc.create_case(tenant_id="t1", title="x", author_id="alice",
                           clause_id="EU_AIA_ART_9")
    before = len(db.audit.events("t1", case.id))
    with pytest.raises(Exception):
        # Illegal transition (skip states) must not persist anything.
        svc.transition(tenant_id="t1", case_id=case.id, to_state="SIGNED_OFF",
                       actor_id="bob", actor_role="REVIEWER")
    assert len(db.audit.events("t1", case.id)) == before
    db.close()
