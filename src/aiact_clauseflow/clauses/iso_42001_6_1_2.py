"""ISO/IEC 42001 § 6.1.2 — AI risk assessment (typed connector).

This is a *typed connector stub*: the module is fully typed and registered so
the workflow can select it by id, and it already enforces a sensible gate. The
normative mapping of sub-clauses 6.1.2 a)-f) to explicit, machine-readable
controls is deliberately left as a TODO for the next phase (see roadmap).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..domain import Case, Severity, State
from ._policy import severity_blockers

_REQUIRES_MITIGATION = frozenset({Severity.HIGH, Severity.UNACCEPTABLE})
# 6.1.2 d)-e): every assessed risk must have a treatment, not only the severe ones.
_REQUIRED_FIELDS = ("legal_citation", "mitigation")


@dataclass(frozen=True)
class Iso42001Clause0612:
    id: str = "ISO_42001_6_1_2"
    framework: str = "ISO/IEC 42001"
    reference: str = "6.1.2"
    title: str = "AI risk assessment"
    # TODO(Phase 2+): map sub-clauses a)-f) to explicit checks and expose them as
    # machine-readable controls. Kept as a typed connector for now.

    def states(self) -> tuple[State, ...]:
        return tuple(State)

    def severity_requires_mitigation(self) -> frozenset[Severity]:
        return _REQUIRES_MITIGATION

    def required_risk_fields(self) -> tuple[str, ...]:
        return _REQUIRED_FIELDS

    def blockers(self, case: Case) -> list[str]:
        return severity_blockers(
            case,
            requires_mitigation=_REQUIRES_MITIGATION,
            required_fields=_REQUIRED_FIELDS,
            require_verified=False,
        )
