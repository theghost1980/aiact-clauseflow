"""Clause registry and clause-module tests."""
from __future__ import annotations

import pytest

from aiact_clauseflow.clauses import (
    Article9Clause,
    ClauseProtocol,
    ClauseRegistry,
    Iso42001Clause0612,
    registry,
)
from aiact_clauseflow.domain import Case, Risk, Severity, State, UnknownClause

ARTICLE9 = Article9Clause()
ISO = Iso42001Clause0612()


def case_for(clause_id: str) -> Case:
    return Case.new("t1", "case", "alice", clause_id)


class TestRegistry:
    def test_default_registry_has_both_clauses(self) -> None:
        assert "EU_AIA_ART_9" in registry.ids()
        assert "ISO_42001_6_1_2" in registry.ids()

    def test_get_returns_the_module(self) -> None:
        assert registry.get("EU_AIA_ART_9").framework == "EU AI Act"

    def test_unknown_clause_raises(self) -> None:
        with pytest.raises(UnknownClause):
            registry.get("NOPE")

    def test_fresh_registry_is_isolated(self) -> None:
        fresh = ClauseRegistry()
        assert fresh.ids() == []
        fresh.register(ARTICLE9)
        assert fresh.ids() == ["EU_AIA_ART_9"]

    def test_register_rejects_empty_id(self) -> None:
        fresh = ClauseRegistry()

        class Bad:
            id = ""

        with pytest.raises(ValueError):
            fresh.register(Bad())  # type: ignore[arg-type]


class TestClauseContract:
    def test_both_modules_satisfy_the_protocol(self) -> None:
        assert isinstance(ARTICLE9, ClauseProtocol)
        assert isinstance(ISO, ClauseProtocol)

    def test_article9_metadata(self) -> None:
        assert (ARTICLE9.framework, ARTICLE9.reference, ARTICLE9.title) == (
            "EU AI Act", "Article 9", "Risk management system")
        assert ARTICLE9.states() == tuple(State)

    def test_article9_severity_policy(self) -> None:
        assert ARTICLE9.severity_requires_mitigation() == {Severity.HIGH, Severity.UNACCEPTABLE}
        assert ARTICLE9.required_risk_fields() == ("legal_citation",)


class TestArticle9Blockers:
    def test_no_risks(self) -> None:
        assert ARTICLE9.blockers(case_for(ARTICLE9.id)) == ["no risks recorded"]

    def test_complete_case_has_no_blockers(self) -> None:
        case = case_for(ARTICLE9.id)
        case.risks.append(Risk.new("r", Severity.HIGH, "Art. 9(2)(a)",
                                   mitigation="m", tested=True))
        assert ARTICLE9.blockers(case) == []

    def test_missing_citation(self) -> None:
        case = case_for(ARTICLE9.id)
        case.risks.append(Risk.new("r", Severity.LOW, legal_citation=""))
        assert any("citation" in b for b in ARTICLE9.blockers(case))


class TestIsoConnector:
    def test_registered_and_typed(self) -> None:
        assert registry.get("ISO_42001_6_1_2").reference == "6.1.2"
        assert isinstance(ISO, ClauseProtocol)

    def test_requires_mitigation_for_every_risk(self) -> None:
        # Unlike Article 9, 6.1.2 requires a treatment for every assessed risk.
        case = case_for(ISO.id)
        case.risks.append(Risk.new("r", Severity.LOW, "6.1.2"))
        assert any("mitigation" in b for b in ISO.blockers(case))


class TestBlockerMessages:
    def test_no_risks_message_is_clear(self) -> None:
        assert ARTICLE9.blockers(case_for(ARTICLE9.id)) == ["no risks recorded"]

    def test_blank_mitigation_message_is_clear(self) -> None:
        case = case_for(ARTICLE9.id)
        case.risks.append(Risk.new("r", Severity.HIGH, "Art. 9(2)(a)", mitigation="   "))
        assert any("blank mitigation" in b for b in ARTICLE9.blockers(case))

    def test_blank_citation_message_is_clear(self) -> None:
        case = case_for(ARTICLE9.id)
        case.risks.append(Risk.new("r", Severity.LOW, legal_citation="  "))
        assert any("blank legal citation" in b for b in ARTICLE9.blockers(case))

    def test_iso_blank_mitigation_message_is_clear(self) -> None:
        case = case_for(ISO.id)
        case.risks.append(Risk.new("r", Severity.LOW, "6.1.2", mitigation=""))
        assert any("blank mitigation" in b for b in ISO.blockers(case))
