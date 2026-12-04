"""Pure domain for the clause-to-workflow engine.

No framework, no I/O. The invariants live here so they are unit-testable and
cannot be bypassed by the API layer:

  * Only explicitly allowed state transitions, by an authorised role.
  * Separation of duties: the reviewer who signs off is never the author.
  * Sign-off is refused unless the clause policy reports no blockers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol
import uuid


class State(str, Enum):
    DRAFT = "DRAFT"
    RISK_IDENTIFIED = "RISK_IDENTIFIED"
    ASSESSED = "ASSESSED"
    MITIGATION_PLANNED = "MITIGATION_PLANNED"
    PENDING_SIGNOFF = "PENDING_SIGNOFF"
    SIGNED_OFF = "SIGNED_OFF"
    REJECTED = "REJECTED"


class Role(str, Enum):
    AUTHOR = "AUTHOR"      # the product / AI system owner
    REVIEWER = "REVIEWER"  # compliance / legal


class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNACCEPTABLE = "UNACCEPTABLE"


class WorkflowError(Exception):
    """Base class for domain errors (mapped to HTTP 4xx by the API layer)."""


class TransitionNotAllowed(WorkflowError):
    pass


class NotAuthorised(WorkflowError):
    pass


class IncompleteAssessment(WorkflowError):
    pass


class UnknownClause(WorkflowError):
    pass


# The full state machine. Anything not listed here is impossible by design.
ALLOWED: dict[tuple[State, State], set[Role]] = {
    (State.DRAFT, State.RISK_IDENTIFIED): {Role.AUTHOR},
    (State.RISK_IDENTIFIED, State.ASSESSED): {Role.AUTHOR},
    (State.ASSESSED, State.MITIGATION_PLANNED): {Role.AUTHOR},
    (State.MITIGATION_PLANNED, State.PENDING_SIGNOFF): {Role.AUTHOR},
    (State.PENDING_SIGNOFF, State.SIGNED_OFF): {Role.REVIEWER},
    (State.PENDING_SIGNOFF, State.REJECTED): {Role.REVIEWER},
    (State.REJECTED, State.MITIGATION_PLANNED): {Role.AUTHOR},
}


class SignOffPolicy(Protocol):
    """What a clause module must provide to gate sign-off."""

    def blockers(self, case: "Case") -> list[str]:
        """Return human-readable reasons the case cannot be signed off yet."""
        ...


@dataclass
class Risk:
    id: str
    title: str
    severity: Severity
    legal_citation: str
    mitigation: str | None = None
    tested: bool = False

    @staticmethod
    def new(title: str, severity: Severity, legal_citation: str,
            mitigation: str | None = None, tested: bool = False) -> "Risk":
        return Risk(id=str(uuid.uuid4()), title=title, severity=severity,
                    legal_citation=legal_citation, mitigation=mitigation, tested=tested)


@dataclass
class Case:
    id: str
    tenant_id: str
    title: str
    author_id: str
    clause_id: str
    state: State = State.DRAFT
    reviewer_id: str | None = None
    risks: list[Risk] = field(default_factory=list)

    @staticmethod
    def new(tenant_id: str, title: str, author_id: str, clause_id: str) -> "Case":
        return Case(id=str(uuid.uuid4()), tenant_id=tenant_id, title=title,
                    author_id=author_id, clause_id=clause_id)

    def transition(self, to_state: State, actor_id: str, actor_role: Role,
                   policy: SignOffPolicy | None = None) -> None:
        allowed_roles = ALLOWED.get((self.state, to_state))
        if allowed_roles is None:
            raise TransitionNotAllowed(f"{self.state.value} -> {to_state.value}")
        if actor_role not in allowed_roles:
            raise NotAuthorised(
                f"role {actor_role.value} may not do {self.state.value} -> {to_state.value}"
            )
        if to_state is State.SIGNED_OFF:
            self._assert_signable(actor_id, policy)
            self.reviewer_id = actor_id
        self.state = to_state

    def _assert_signable(self, reviewer_id: str, policy: SignOffPolicy | None) -> None:
        # Separation of duties first: it is a security invariant, independent of
        # whether a clause policy was supplied.
        if reviewer_id == self.author_id:
            raise NotAuthorised("separation of duties: author cannot sign off their own case")
        if policy is None:
            raise IncompleteAssessment("sign-off requires a clause policy")
        blockers = policy.blockers(self)
        if blockers:
            raise IncompleteAssessment("; ".join(blockers))
