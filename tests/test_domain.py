"""Domain tests: transitions, roles, separation of duties and the sign-off gate."""
from __future__ import annotations

import pytest

from aiact_clauseflow.clauses import Article9Clause
from aiact_clauseflow.domain import (
    Case,
    IncompleteAssessment,
    NotAuthorised,
    Risk,
    Role,
    Severity,
    State,
    TransitionNotAllowed,
)

CLAUSE = Article9Clause()


def make_case() -> Case:
    return Case.new("tenant-1", "Art. 9 RM for Recruiter AI", "alice", CLAUSE.id)


def to_pending(case: Case) -> Case:
    case.transition(State.RISK_IDENTIFIED, "alice", Role.AUTHOR)
    case.transition(State.ASSESSED, "alice", Role.AUTHOR)
    case.transition(State.MITIGATION_PLANNED, "alice", Role.AUTHOR)
    case.transition(State.PENDING_SIGNOFF, "alice", Role.AUTHOR)
    return case


def complete_risk() -> Risk:
    return Risk.new("Discriminatory scoring", Severity.HIGH,
                    "EU AI Act Art. 9(2)(a)",
                    mitigation="Red-team + human override", tested=True)


class TestValidTransitions:
    def test_forward_path_reaches_pending_signoff(self) -> None:
        case = to_pending(make_case())
        assert case.state is State.PENDING_SIGNOFF

    def test_reviewer_can_reject_then_author_replans(self) -> None:
        case = to_pending(make_case())
        case.transition(State.REJECTED, "bob", Role.REVIEWER)
        assert case.state is State.REJECTED
        case.transition(State.MITIGATION_PLANNED, "alice", Role.AUTHOR)
        assert case.state is State.MITIGATION_PLANNED


class TestInvalidTransitions:
    def test_cannot_skip_states(self) -> None:
        case = make_case()
        with pytest.raises(TransitionNotAllowed):
            case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER)

    def test_cannot_go_backwards_when_not_allowed(self) -> None:
        case = to_pending(make_case())
        with pytest.raises(TransitionNotAllowed):
            case.transition(State.ASSESSED, "alice", Role.AUTHOR)


class TestRoles:
    def test_author_cannot_perform_reviewer_transition(self) -> None:
        case = to_pending(make_case())
        with pytest.raises(NotAuthorised):
            case.transition(State.SIGNED_OFF, "alice", Role.AUTHOR)

    def test_reviewer_cannot_perform_author_transition(self) -> None:
        case = make_case()
        with pytest.raises(NotAuthorised):
            case.transition(State.RISK_IDENTIFIED, "bob", Role.REVIEWER)


class TestSeparationOfDuties:
    def test_author_cannot_sign_off_own_case_even_as_reviewer(self) -> None:
        case = to_pending(make_case())
        case.risks.append(complete_risk())
        with pytest.raises(NotAuthorised):
            case.transition(State.SIGNED_OFF, "alice", Role.REVIEWER, policy=CLAUSE)

    def test_distinct_reviewer_can_sign_off(self) -> None:
        case = to_pending(make_case())
        case.risks.append(complete_risk())
        case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER, policy=CLAUSE)
        assert case.state is State.SIGNED_OFF
        assert case.reviewer_id == "bob"


class TestSignOffGate:
    def test_signoff_without_policy_is_refused(self) -> None:
        case = to_pending(make_case())
        case.risks.append(complete_risk())
        with pytest.raises(IncompleteAssessment):
            case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER, policy=None)

    def test_signoff_with_no_risks_is_refused(self) -> None:
        case = to_pending(make_case())
        with pytest.raises(IncompleteAssessment):
            case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER, policy=CLAUSE)

    def test_signoff_without_citation_is_refused(self) -> None:
        case = to_pending(make_case())
        case.risks.append(Risk.new("x", Severity.LOW, legal_citation=""))
        with pytest.raises(IncompleteAssessment):
            case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER, policy=CLAUSE)

    def test_signoff_high_risk_without_mitigation_is_refused(self) -> None:
        case = to_pending(make_case())
        case.risks.append(Risk.new("x", Severity.HIGH, "Art. 9", mitigation=None))
        with pytest.raises(IncompleteAssessment):
            case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER, policy=CLAUSE)

    def test_signoff_high_risk_without_verification_is_refused(self) -> None:
        case = to_pending(make_case())
        case.risks.append(Risk.new("x", Severity.HIGH, "Art. 9",
                                   mitigation="done", tested=False))
        with pytest.raises(IncompleteAssessment):
            case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER, policy=CLAUSE)

    def test_signoff_low_risk_without_mitigation_is_allowed(self) -> None:
        case = to_pending(make_case())
        case.risks.append(Risk.new("x", Severity.LOW, "Art. 9"))
        case.transition(State.SIGNED_OFF, "bob", Role.REVIEWER, policy=CLAUSE)
        assert case.state is State.SIGNED_OFF
