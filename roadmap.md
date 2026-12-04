# roadmap.md — aiact-clauseflow

One task active at a time (harness rule). Check a box only when its tests pass.

## Phase 0 — Location & safety
- [x] Project lives outside the personal folder (`my-data/`)
- [x] `.gitignore` created before any `git init`

## Phase 1 — Scaffolding + adapted harness
- [x] `PROJECT.md` and `PROJECT.md.example` (Python/uv/pytest/SQLite)
- [x] `pyproject.toml`, `LICENSE` (MIT), `README.md`
- [x] `src/aiact_clauseflow/` package skeleton
- [x] `drafts/naive_v1.py` (rejected first draft, kept as evidence)
- [x] `tests/test_naive_v1_exposes_flaws.py` (baseline that documents the flaws)
- [x] `docs/review-log.md` started

## Phase 2 — Domain
- [x] States, roles, transition table, sign-off rules
- [x] `ClauseProtocol` + registry; Article 9 module complete
- [x] Typed connector stub for ISO/IEC 42001 § 6.1.2
- [x] Tests: valid/invalid transitions, roles, separation of duties, sign-off gate, registry

## Phase 3 — Persistence
- [x] SQLite repository with strict `tenant_id` scoping
- [x] `audit_log` append-only, hash-chained (`prev_hash` + `entry_hash`)
- [x] `verify()` recomputes and detects tampering

## Phase 4 — API (FastAPI + Pydantic v2)
- [x] Endpoints: create case, add risk, transition, sign-off, get case, get audit
- [x] Tenant resolved by dependency; typed errors -> 4xx

## Phase 5 — Tests (pytest)
- [x] Happy path to signed-off
- [x] Illegal transition / wrong role / author self-sign-off rejected
- [x] Sign-off blocked without citation or mitigation
- [x] Audit chain valid; tampering detected
- [x] Cross-tenant read blocked
- [x] Clause registry resolves Article 9
- [x] Contract test: every registered clause satisfies `ClauseProtocol`
- [x] Invariant: exactly one audit event per mutation
- [x] Coverage with `pytest-cov` (100%)

## Phase 6 — Evidence ("Own the agent's code")
- [x] `docs/review-log.md` complete (flaw -> rejection -> fix -> test)
- [x] `README.md` final (design, run, invariants, architecture)
- [x] `docs/practical-task-submission.md` (English, paste-ready)

## Phase 7 — Harness validation
- [x] `node .claude/hooks/test-hooks.mjs` passes (0 fallos, PM detectado: uv)
- [x] `/review` workflow run (0 [CRÍTICO]; mejoras registradas)
- [x] `LEARNINGS.md` updated
- [x] `guard-bash.js` recognises `uv`; added destructive-delete and `curl|sh`/`iwr|iex` rules
  - (`pip`/`poetry` deliberately NOT added to the conflict list: `uv pip ...` would false-positive)
- [ ] `git init` + first commit + push (awaiting Human Dev confirmation)
