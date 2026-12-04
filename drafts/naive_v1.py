"""First draft produced by the coding agent — REJECTED. Kept as evidence.

It reproduces the happy path, so it can pass a demo, but it has no guardrails.
The review that rejected it, with the fix and the test for each flaw, is in
`docs/review-log.md`. The baseline tests that document the flaws live in
`tests/test_naive_v1_exposes_flaws.py`.

Run:  python drafts/naive_v1.py
"""
from __future__ import annotations


class NaiveRiskCase:
    def __init__(self, case_id: str, title: str, author: str):
        self.case_id = case_id
        self.title = title
        self.author = author
        self.state = "DRAFT"
        self.risks: list[dict] = []
        self.audit: list[str] = []

    def set_state(self, state: str) -> None:
        # FLAW 1: no transition table — any state can jump to any other,
        # so a case can be "approved" with no assessment at all.
        self.state = state
        self.audit.append(f"state={state}")

    def add_risk(self, title: str, severity: str) -> None:
        self.risks.append({"title": title, "severity": severity})

    def sign_off(self, reviewer: str) -> None:
        # FLAW 2: no role check and no separation of duties — the author can
        # approve their own compliance case.
        # FLAW 3: no completeness gate — signs off with no citation/mitigation.
        self.state = "SIGNED_OFF"
        self.audit.append(f"signed_off_by={reviewer}")

    def wipe_audit(self) -> None:
        # FLAW 4: the audit trail is a plain list — history can be erased.
        self.audit.clear()


if __name__ == "__main__":
    c = NaiveRiskCase("c-1", "Art. 9 RM for Recruiter AI", author="alice")
    c.set_state("SIGNED_OFF")  # illegal jump, no assessment
    c.sign_off("alice")        # author signs their own case
    c.wipe_audit()             # history gone
    print("naive_v1 state:", c.state, "| audit:", c.audit)
