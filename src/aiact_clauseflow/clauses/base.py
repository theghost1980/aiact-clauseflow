"""Clause contract and registry.

A clause module turns one legal obligation into the rules the workflow enforces.
Modules are structural (`ClauseProtocol`); the registry lets the service resolve
a case's `clause_id` without knowing the concrete class.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..domain import Case, Severity, State, UnknownClause


@runtime_checkable
class ClauseProtocol(Protocol):
    id: str
    framework: str
    reference: str
    title: str

    def states(self) -> tuple[State, ...]: ...
    def severity_requires_mitigation(self) -> frozenset[Severity]: ...
    def required_risk_fields(self) -> tuple[str, ...]: ...
    def blockers(self, case: Case) -> list[str]: ...


class ClauseRegistry:
    def __init__(self) -> None:
        self._clauses: dict[str, ClauseProtocol] = {}

    def register(self, clause: ClauseProtocol) -> ClauseProtocol:
        if not getattr(clause, "id", ""):
            raise ValueError("clause must have a non-empty id")
        self._clauses[clause.id] = clause
        return clause

    def get(self, clause_id: str) -> ClauseProtocol:
        try:
            return self._clauses[clause_id]
        except KeyError as exc:
            raise UnknownClause(clause_id) from exc

    def all(self) -> list[ClauseProtocol]:
        return list(self._clauses.values())

    def ids(self) -> list[str]:
        return sorted(self._clauses)


# Default registry with the built-in clause modules.
from .article_9 import Article9Clause  # noqa: E402
from .iso_42001_6_1_2 import Iso42001Clause0612  # noqa: E402

registry = ClauseRegistry()
registry.register(Article9Clause())
registry.register(Iso42001Clause0612())
