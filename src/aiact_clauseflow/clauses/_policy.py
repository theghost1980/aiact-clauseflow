"""Shared sign-off gate for severity-based clauses (DRY across clause modules)."""
from __future__ import annotations

from ..domain import Case, Severity


def severity_blockers(
    case: Case,
    *,
    requires_mitigation: frozenset[Severity],
    required_fields: tuple[str, ...],
    require_verified: bool,
) -> list[str]:
    """Return the reasons a case cannot be signed off under a clause.

    Empty list == sign-off allowed. Human-readable so the API can surface it.
    """
    blockers: list[str] = []
    if not case.risks:
        blockers.append("no risks recorded")
    for risk in case.risks:
        if "legal_citation" in required_fields and not risk.legal_citation.strip():
            blockers.append(f"risk {risk.id}: missing or blank legal citation")
        needs_mitigation = risk.severity in requires_mitigation or "mitigation" in required_fields
        if needs_mitigation and not (risk.mitigation and risk.mitigation.strip()):
            blockers.append(f"risk {risk.id}: missing or blank mitigation")
        if risk.severity in requires_mitigation and require_verified and not risk.tested:
            blockers.append(f"risk {risk.id}: mitigation not verified (tested=False)")
    return blockers
