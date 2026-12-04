# Practical task — Option C ("Own the agent's code"), deep

**Slice chosen: Option A — "Clause to workflow", EU AI Act Article 9 (Risk
Management System).** Repo: https://github.com/theghost1980/aiact-clauseflow
(MIT). Stack: Python 3.13+, FastAPI, Pydantic v2, SQLite, pytest, managed with
`uv`. 69 tests, 100% coverage.

---

## 1) What I asked the coding agent to build

Turn one legal obligation into a governed workflow: data model, API, states,
sign-off and audit trail, plus a working slice with tests. Not a prompt wrapper —
the guarantees had to live in deterministic code, because a compliance record is
evidence and must be defensible in an audit.

## 2) What the agent wrote first, and what I rejected or changed and why

The agent's first pass (`drafts/naive_v1.py`) reproduced the happy path but had
no guardrails. I rejected it and fixed four things:

| # | Flaw in the first draft | Why it matters | What I changed |
|---|-------------------------|----------------|----------------|
| 1 | Free-form state string; any state could jump to any other (`DRAFT -> SIGNED_OFF`) | A case could be "approved" with no assessment | Explicit transition table; raise on anything not listed |
| 2 | Anyone could sign off; the author could sign their own case | Separation of duties is the whole point of a compliance sign-off | Sign-off requires the REVIEWER role and `reviewer_id != author_id` |
| 3 | Sign-off with no risks, no citation, no mitigation | Article 9(2)(a)/(d) require identified, analysed and mitigated risks | Clause policy gate: citation per risk; documented **and verified** mitigation for HIGH/UNACCEPTABLE |
| 4 | Audit trail was a mutable list (`wipe_audit()` erased history) | An editable compliance record is not evidence | Append-only, hash-chained log: `entry_hash = sha256(prev_hash + canonical(event))` |

I also **rejected putting an LLM in the decision path**: a model may draft
content, but the state machine, role checks and audit are deterministic code.

## 3) What I built (the hardened slice)

- **Domain (pure):** `State`, `Role`, `Severity`, a transition table, and a
  `Case` aggregate. `_assert_signable` checks **separation of duties first** (a
  security invariant), then requires a clause policy, then its blockers.
- **Clauses:** `ClauseProtocol` + a registry. **Article 9** is complete;
  **ISO/IEC 42001 § 6.1.2** is a registered typed connector (normative mapping of
  a)–f) is a documented TODO). The shared severity gate lives in `_policy.py` (DRY).
- **Persistence:** SQLite. Strict `tenant_id` scoping (a cross-tenant read is
  indistinguishable from "does not exist") and a per-tenant, append-only
  hash-chained audit log with `verify()`.
- **Service seam:** every mutation writes the case and its audit event together,
  so a state change can never exist without its audit record.
- **API:** FastAPI + Pydantic v2. Tenant via `X-Tenant-Id`; typed errors map to
  4xx (`409` illegal transition, `403` not authorised, `422` incomplete, `404`
  not found).

## 4) Dependency finding caught by the tests

The whole API suite failed with `TypeError: get_logger() takes 1 positional
argument` from `fastapi/telemetry/_asgi.py`. Cause: **FastAPI 0.165.1** enables
native OpenTelemetry by default, and its logging path is incompatible with the
resolved **opentelemetry-api 1.46.0**. We do not use telemetry, so `create_app`
disables it explicitly (`telemetry={"tracing": False, "metrics": False,
"logs": False}`). I rejected silently pinning otel: the feature is unused and the
pin would hide the real cause.

## 5) How I know it is correct, secure and maintainable

- **Correct:** 69 tests, 100% statement/branch coverage. Every flaw of the first
  draft has a dedicated test that locks the fix. A contract test asserts every
  registered clause satisfies `ClauseProtocol`, and an invariant test asserts
  **exactly one audit event per mutation** (and none on a failed mutation).
- **Secure:** role checks and separation of duties are code, not prompts; tenant
  isolation is in the queries; the audit chain detects tampering (edit, delete,
  reorder); no secrets in code; the core is deterministic and has no network.
- **Maintainable:** one seam (the service) owns "change + audit together"; a pure
  domain with no framework; small modules; the tests double as an executable
  spec; `drafts/` + `docs/review-log.md` keep the review reproducible.

## 6) What I would do first next

Postgres with Row-Level Security; authN via a signed session/JWT carrying the
tenant claim; a normalised `risks` table; idempotency keys and optimistic
concurrency; property-based tests for the state machine; then wire the
ISO/IEC 42001 connector to a real normative control set. The pattern
generalises: each clause becomes a state machine + evidence + sign-off + audit,
the agent drafts content, and the code owns the guarantees.
