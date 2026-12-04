"""Baseline tests that DOCUMENT why `drafts/naive_v1.py` was rejected.

Each test asserts a *flaw* is present in the first draft. They pass on purpose:
they are the reproducible evidence of what the review rejected. The hardened
implementation in `src/aiact_clauseflow/` will assert the opposite invariants
(see Phase 5 in `roadmap.md`).
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "drafts"))

from naive_v1 import NaiveRiskCase  # noqa: E402


def _case() -> NaiveRiskCase:
    return NaiveRiskCase("c-1", "Art. 9 RM for Recruiter AI", author="alice")


def test_v1_allows_arbitrary_transition() -> None:
    case = _case()
    case.set_state("SIGNED_OFF")  # flaw: no transition table
    assert case.state == "SIGNED_OFF"


def test_v1_allows_author_to_sign_off_own_case() -> None:
    case = _case()
    case.sign_off("alice")  # flaw: no separation of duties
    assert case.state == "SIGNED_OFF"


def test_v1_signs_off_with_no_risks_recorded() -> None:
    case = _case()
    case.sign_off("bob")  # flaw: no completeness gate
    assert case.state == "SIGNED_OFF"
    assert case.risks == []


def test_v1_audit_is_mutable() -> None:
    case = _case()
    case.set_state("RISK_IDENTIFIED")
    assert case.audit
    case.wipe_audit()  # flaw: history can be erased
    assert case.audit == []
