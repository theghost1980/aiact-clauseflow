"""EU AI Act Article 9 — Risk management system (complete clause module).

Article 9(1)-(7): establish, implement, document and maintain a risk management
system across the AI system's lifecycle. For sign-off this module requires, per
risk: a legal citation, and for HIGH/UNACCEPTABLE risks a documented and
verified mitigation (Article 9(2)(a)/(d) and the testing duty in 9(5)).
"""
from __future__ import annotations

from dataclasses import dataclass

from ..domain import Case, Severity, State
from ._policy import severity_blockers

_REQUIRES_MITIGATION = frozenset({Severity.HIGH, Severity.UNACCEPTABLE})
_REQUIRED_FIELDS = ("legal_citation",)


@dataclass(frozen=True)
class Article9Clause:
    id: str = "EU_AIA_ART_9"
    framework: str = "EU AI Act"
    reference: str = "Article 9"
    title: str = "Risk management system"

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
            require_verified=True,
        )
