# PROJECT.md — aiact-clauseflow

Single source of truth for this repository. The harness reads this file before
acting (see `CLAUDE.md` and `.agent/rules/harness-maestro.md`).

## Identity
- **Project:** aiact-clauseflow
- **Purpose:** turn an EU AI Act obligation into an auditable workflow
  (first clause module: Article 9, Risk Management System).
- **Human Dev / Owner:** Saturno Mangieri
- **License:** MIT

## Stack
- **Language:** Python 3.12+
- **Web framework:** FastAPI
- **Validation:** Pydantic v2
- **Persistence:** SQLite (standard-library `sqlite3`), zero-setup
- **Tests:** pytest
- **Package Manager:** `uv`

## Commands
- Install: `uv sync`
- Test: `uv run pytest`
- Run API: `uv run uvicorn aiact_clauseflow.api:app --reload`

## Architecture rules (domain, non-negotiable)
1. **Tenant isolation:** every repository call is scoped by `tenant_id`; a
   cross-tenant read is indistinguishable from "does not exist".
2. **Audit trail:** append-only and hash-chained (`prev_hash` + `entry_hash`);
   events are never updated or deleted.
3. **Separation of duties:** the reviewer who signs off is never the author.
4. **Deterministic core:** no LLM in the decision path. A model may draft
   content, but the state machine, role checks and audit are deterministic code.
5. **Clause modules:** each legal clause implements `ClauseProtocol` and
   registers itself in the clause registry.

## Harness
- **Harness Upstream Path:** _set by Human Dev (e.g. `Current-Using`)_
- **Docs language:** English (public repository).
