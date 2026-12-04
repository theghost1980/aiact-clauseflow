# Review log — "Own the agent's code"

The coding agent's first pass is in `drafts/naive_v1.py`. This log records what
I rejected, why, the fix, and the test that locks the fix in.

Status legend: `[REJECTED]` → fixed in Phase 2/3/5 (see `roadmap.md`).

| # | Flaw in the first draft | Why it matters | Fix | Test |
|---|-------------------------|----------------|-----|------|
| 1 | Free-form state string; any state can jump to any other (`DRAFT -> SIGNED_OFF`) | A case could be "approved" with no assessment | Explicit transition table; raise on anything not listed | Phase 5 |
| 2 | Anyone can sign off; the author can sign their own case | Separation of duties is the point of a compliance sign-off | Sign-off requires the REVIEWER role and `reviewer_id != author_id` | Phase 5 |
| 3 | Sign-off with no risks, no citation, no mitigation | Article 9(2)(a)/(d) require identified, analysed, mitigated risks | Completeness gate before sign-off | Phase 5 |
| 4 | Audit trail is a mutable list; `wipe_audit()` erases history | An editable compliance record is not evidence | Append-only hash-chained log: `entry_hash = sha256(prev_hash + canonical(event))` | Phase 5 |

Baseline evidence (green): `tests/test_naive_v1_exposes_flaws.py` asserts each
flaw is present in `drafts/naive_v1.py`.

## Phase 6 — final verification (the fix and the test for each flaw)

| # | Fix (where) | Test that locks it |
|---|-------------|--------------------|
| 1 | `domain.ALLOWED` transition table + `Case.transition` | `tests/test_domain.py::TestInvalidTransitions` |
| 2 | `Case._assert_signable` (role + `reviewer_id != author_id`) | `tests/test_domain.py::TestSeparationOfDuties` |
| 3 | `clauses/_policy.severity_blockers` (citation, mitigation, verified) | `tests/test_domain.py::TestSignOffGate` |
| 4 | `store.AuditLog` hash chain + `verify()` | `tests/test_store.py::TestAuditChain` |

Invariants proven at the API boundary too: `tests/test_api.py` (illegal
transition `409`, wrong role `403`, self sign-off `403`, incomplete `422`,
cross-tenant `404`, and a full lifecycle whose audit chain verifies).
Contract and "one event per mutation" invariants: `tests/test_contracts.py`.

**Result:** 60 tests, 100% statement/branch coverage (`uv run pytest --cov --cov-fail-under=100`).

## Phase 2 — self-review fixes

Two issues caught while writing the hardened domain, before they could reach a
commit:

- **Check ordering in `_assert_signable`.** The first version validated the
  clause policy before separation of duties, so a self-sign-off without a policy
  surfaced as `IncompleteAssessment` instead of `NotAuthorised`. Fixed by
  checking separation of duties first: it is a security invariant, independent of
  any policy. Locked by
  `tests/test_domain.py::TestSeparationOfDuties::test_author_cannot_sign_off_own_case_even_as_reviewer`.
- **Test bug.** Two separation-of-duties tests called sign-off without passing
  `policy`, so they failed for the wrong reason. Fixed by passing the clause
  policy explicitly.

## Phase 4 — dependency incompatibility caught by tests

- **FastAPI 0.165.1 native telemetry vs `opentelemetry-api` 1.46.0.** The whole
  API test suite failed with `TypeError: get_logger() takes 1 positional
  argument` from `fastapi/telemetry/_asgi.py`. The ASGI telemetry middleware is
  enabled by default and its logging path calls `opentelemetry._logs.get_logger()`
  with arguments the resolved otel version no longer accepts. We do not use
  telemetry, so `create_app` now disables it explicitly
  (`FastAPI(..., telemetry={"tracing": False, "metrics": False, "logs": False})`).
  Rejected the alternative of silently pinning otel, because the feature is
  unused and the pin would hide the real cause. Locked by the API suite going
  green (54 passed).

