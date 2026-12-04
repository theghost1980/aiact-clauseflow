"""Persistence tests: tenant isolation and the tamper-evident audit chain."""
from __future__ import annotations

import pytest

from aiact_clauseflow.clauses import registry
from aiact_clauseflow.domain import Case, Risk, Severity, State
from aiact_clauseflow.service import RiskWorkflowService
from aiact_clauseflow.store import Database

CLAUSE_ID = "EU_AIA_ART_9"


@pytest.fixture()
def db() -> Database:
    database = Database(":memory:")
    yield database
    database.close()


def sample_case(tenant: str = "t1", author: str = "alice") -> Case:
    case = Case.new(tenant, "Art. 9 RM", author, CLAUSE_ID)
    case.risks.append(Risk.new("Discriminatory scoring", Severity.HIGH,
                               "EU AI Act Art. 9(2)(a)",
                               mitigation="Red-team + override", tested=True))
    return case


class TestCaseRepository:
    def test_save_and_get_roundtrip(self, db: Database) -> None:
        case = sample_case()
        case.state = State.PENDING_SIGNOFF
        db.cases.save(case)
        loaded = db.cases.get("t1", case.id)
        assert loaded.state is State.PENDING_SIGNOFF
        assert loaded.clause_id == CLAUSE_ID
        assert loaded.risks[0].severity is Severity.HIGH
        assert loaded.risks[0].tested is True

    def test_upsert_updates_state(self, db: Database) -> None:
        case = sample_case()
        db.cases.save(case)
        case.state = State.SIGNED_OFF
        case.reviewer_id = "bob"
        db.cases.save(case)
        loaded = db.cases.get("t1", case.id)
        assert loaded.state is State.SIGNED_OFF
        assert loaded.reviewer_id == "bob"

    def test_cross_tenant_get_is_not_found(self, db: Database) -> None:
        case = sample_case(tenant="t1")
        db.cases.save(case)
        with pytest.raises(KeyError):
            db.cases.get("t2", case.id)

    def test_list_is_scoped_to_tenant(self, db: Database) -> None:
        db.cases.save(sample_case(tenant="t1"))
        db.cases.save(sample_case(tenant="t2"))
        assert len(db.cases.list("t1")) == 1
        assert len(db.cases.list("t2")) == 1
        assert db.cases.list("t3") == []


class TestAuditChain:
    def _append(self, db: Database, tenant: str = "t1", case_id: str = "c1",
                event: str = "STATE_CHANGED") -> None:
        db.audit.append(tenant_id=tenant, case_id=case_id, event_type=event,
                        actor_id="alice", actor_role="AUTHOR",
                        from_state="DRAFT", to_state="RISK_IDENTIFIED",
                        payload={"n": 1})

    def test_valid_chain_verifies(self, db: Database) -> None:
        for _ in range(3):
            self._append(db)
        ok, bad = db.audit.verify("t1")
        assert ok is True and bad is None

    def test_empty_chain_verifies(self, db: Database) -> None:
        assert db.audit.verify("t1") == (True, None)

    def test_tampering_actor_is_detected(self, db: Database) -> None:
        self._append(db)
        self._append(db)
        db.conn.execute("UPDATE audit_events SET actor_id='mallory' WHERE seq=1")
        db.conn.commit()
        ok, bad = db.audit.verify("t1")
        assert ok is False
        assert bad == 1

    def test_tampering_payload_is_detected(self, db: Database) -> None:
        self._append(db)
        db.conn.execute("UPDATE audit_events SET payload='{\"n\":2}' WHERE seq=1")
        db.conn.commit()
        ok, _ = db.audit.verify("t1")
        assert ok is False

    def test_deleting_a_row_breaks_the_chain(self, db: Database) -> None:
        for _ in range(3):
            self._append(db)
        db.conn.execute("DELETE FROM audit_events WHERE seq=2")
        db.conn.commit()
        ok, bad = db.audit.verify("t1")
        assert ok is False
        assert bad == 3

    def test_reordering_is_detected(self, db: Database) -> None:
        self._append(db, case_id="c1")
        self._append(db, case_id="c2")
        # Swap the two rows' seq values to simulate reordering.
        db.conn.execute("UPDATE audit_events SET seq=-1 WHERE seq=1")
        db.conn.execute("UPDATE audit_events SET seq=1 WHERE seq=2")
        db.conn.execute("UPDATE audit_events SET seq=2 WHERE seq=-1")
        db.conn.commit()
        ok, _ = db.audit.verify("t1")
        assert ok is False

    def test_chains_are_independent_per_tenant(self, db: Database) -> None:
        self._append(db, tenant="t1")
        self._append(db, tenant="t2")
        db.conn.execute("UPDATE audit_events SET actor_id='mallory'"
                        " WHERE tenant_id='t1'")
        db.conn.commit()
        assert db.audit.verify("t1")[0] is False
        assert db.audit.verify("t2")[0] is True
        assert db.audit.verify()[0] is False  # verify-all catches it too

    def test_verify_all_true_when_every_chain_is_valid(self, db: Database) -> None:
        self._append(db, tenant="t1")
        self._append(db, tenant="t2")
        assert db.audit.verify() == (True, None)

    def test_events_are_scoped_by_tenant_and_case(self, db: Database) -> None:
        self._append(db, tenant="t1", case_id="c1")
        self._append(db, tenant="t1", case_id="c2")
        self._append(db, tenant="t2", case_id="c1")
        events = db.audit.events("t1", "c1")
        assert len(events) == 1
        assert events[0]["event_type"] == "STATE_CHANGED"
        assert "entry_hash" in events[0]


class TestTransactions:
    def test_mutation_rolls_back_when_audit_fails(self, db: Database, monkeypatch) -> None:
        svc = RiskWorkflowService(db, registry)
        case = svc.create_case(tenant_id="t1", title="Art. 9 RM", author_id="alice",
                               clause_id=CLAUSE_ID)

        def boom(**kwargs):
            raise RuntimeError("audit down")

        monkeypatch.setattr(db.audit, "append", boom)
        with pytest.raises(RuntimeError):
            svc.add_risk(tenant_id="t1", case_id=case.id, actor_id="alice",
                         actor_role="AUTHOR", title="r", severity="LOW",
                         legal_citation="Art. 9")
        # The risk write rolled back together with the failed audit event.
        assert db.cases.get("t1", case.id).risks == []

    def test_standalone_save_commits(self, db: Database) -> None:
        case = sample_case()
        db.cases.save(case)
        db.conn.rollback()  # no open transaction: must not undo the committed row
        assert db.cases.get("t1", case.id).id == case.id

    def test_save_does_not_overwrite_another_tenant(self, db: Database) -> None:
        first = Case.new("t1", "first", "alice", CLAUSE_ID)
        first.id = "fixed-id"
        db.cases.save(first)
        second = Case.new("t2", "second", "bob", CLAUSE_ID)
        second.id = "fixed-id"
        db.cases.save(second)
        assert db.cases.get("t1", "fixed-id").title == "first"
        with pytest.raises(KeyError):
            db.cases.get("t2", "fixed-id")
