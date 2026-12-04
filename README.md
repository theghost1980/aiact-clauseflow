# aiact-clauseflow

Turn an EU AI Act obligation into an **auditable workflow**.

Compliance teams have to defend every assessment during an audit. This service takes one legal obligation — **EU AI Act Article 9, Risk Management System** — and turns it into a governed workflow: explicit states, role-based transitions, a gated sign-off, and a tamper-evident audit trail. A second clause module (**ISO/IEC 42001 § 6.1.2**) is registered as a typed connector.

> Status: complete working slice (phases 0–7). Python 3.13+, FastAPI, Pydantic v2, SQLite, pytest, managed with `uv`.

## Why it matters

A clause in the AI Act is not a checkbox; it is a lifecycle with evidence. The hard part is not calling an LLM — it is proving *who* decided *what*, *when*, and on *which* evidence, and refusing to let an unverified assessment be signed off. This slice makes those guarantees code, not convention.

## Design invariants (enforced in code, not in prompts)

1. **Only allowed transitions**, and only by the role mapped to them.
2. **Separation of duties** — the reviewer who signs off is never the author.
3. **Sign-off gate** — refused unless the clause policy reports no blockers (per risk: a legal citation; for HIGH/UNACCEPTABLE: a documented *and verified* mitigation).
4. **Append-only, hash-chained audit** — every mutation writes one event; rewriting, reordering or deleting history breaks `verify()`.
5. **Tenant isolation** — every query is scoped by `tenant_id`; a cross-tenant read is indistinguishable from "does not exist".

## Architecture

* `domain.py`: pure domain — states, roles, transition table, sign-off gate
* `clauses/`: `ClauseProtocol` + registry; `article_9.py` (complete), `iso_42001_6_1_2.py` (typed connector), `_policy.py` (shared gate)
* `store.py`: persistence facade — `Database` (one connection, cases + audit)
* `store_cases.py`: `CaseRepository` (tenant-scoped)
* `store_audit.py`: `AuditLog` (append-only, per-tenant hash chain)
* `service.py`: the single seam — case change and audit event written together
* `schemas.py`: Pydantic v2 request/response models
* `api.py`: FastAPI app; tenant via `X-Tenant-Id`; typed errors mapped to 4xx

## States

`DRAFT -> RISK_IDENTIFIED -> ASSESSED -> MITIGATION_PLANNED -> PENDING_SIGNOFF`

From `PENDING_SIGNOFF`, the workflow moves to `SIGNED_OFF`, `REJECTED`, or back to `MITIGATION_PLANNED`.

## Clause modules

* **EU_AIA_ART_9** — Article 9(1)–(7): risk management system across the lifecycle. Sign-off requires a citation per risk and, for HIGH/UNACCEPTABLE, a mitigation that is documented and verified (9(2)(a)/(d), 9(5)).
* **ISO_42001_6_1_2** — typed connector, registered; requires a treatment for every assessed risk. Normative mapping of 6.1.2 a)–f) is a documented TODO.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/cases` | Create a case for a clause |
| `GET` | `/cases/{id}` | Read a case (tenant-scoped) |
| `POST` | `/cases/{id}/risks` | Record a risk |
| `POST` | `/cases/{id}/transitions` | Move state (role-checked) |
| `POST` | `/cases/{id}/sign-off` | Sign off (separation of duties) |
| `GET` | `/cases/{id}/audit` | Read the audit trail |
| `GET` | `/health` | Liveness |

Tenant is taken from the `X-Tenant-Id` header (a stand-in for an authenticated session). Domain errors map to `409` (illegal transition), `403` (not authorised), `422` (incomplete assessment) and `404` (unknown clause / not found).

## Run

* `uv sync`
* `uv run pytest --cov --cov-fail-under=100` (60 tests, 100% statement and branch coverage)
* `uv run uvicorn aiact_clauseflow.api:create_app --factory --reload`

## Branch protection

Apply the ruleset in `.github/ruleset-master.json` (blocks force-push and
deletion on `master`, requires a pull request with resolved threads, and
requires the CI `test` status check; admins can bypass):

```bash
gh api -X POST repos/theghost1980/aiact-clauseflow/rulesets \
  --input .github/ruleset-master.json
```

## "Own the agent's code"

The coding agent's first pass (`drafts/naive_v1.py`) reproduced the happy path but broke four invariants. Each one was rejected, fixed and locked with a test; the full trail is in `docs/review-log.md`.

## Next steps

Postgres + Row-Level Security; authN (signed session/JWT with a tenant claim); normalised `risks` table; idempotency keys and optimistic concurrency; property-based tests for the state machine; a second clause module wired to a real normative control set.
