# Implementation Roadmap

## Phase 0 — Audit and plan (no code)
- Verify repo, runtime versions, deployment constraints and target Python version.
- Review spec consistency and list unresolved decisions.
- Inspect existing WF2.5, Knowledge_DB and renderer contracts; do not assume unverified fields.
- Propose application package structure, boundaries and dependency list.
- Produce `IMPLEMENTATION_PLAN.md`, `OPEN_QUESTIONS.md`, test matrix and risk register.
- Exit: user reviews and approves plan.

## Phase 1 — Foundation
- Python project scaffold, settings, structured logging, health endpoint.
- Neon connectivity check, Alembic baseline, SQLAlchemy models and Pydantic contracts.
- Channel/source config loader.
- CI lint/type/test pipeline.
- No live ingestion until source policy reviewed.

## Phase 2 — Core intelligence
- Source registry and normalized signal ingestion.
- Provenance and immutable snapshots.
- Topic memory and deduplication.
- Deterministic opportunity scorer and gates with unit tests.
- Angle generation and evidence validation.

## Phase 3 — Brief and approval
- Claim registry and risk rules.
- Editorial Brief JSON Schema v1.1.
- Approval state machine; human approval only.
- Sheets approval view/bridge export.
- Signed webhook delivery and idempotency.

## Phase 4 — Render adapter
- Build Google Sheets adapter for OUTBOX/SCENES/EVENTS.
- Review Hub 5-scene mapper and RADAR 8-scene mapper.
- Dry-run first, then staging tests.
- Do not split current workflows.

## Phase 5 — Feedback and hardening
- Basic editorial/creative feedback ingestion.
- Eval set, historical replay and backtest.
- Observability, retries, backup/restore and operational runbooks.
- Comment Miner and automated Fact Verifier retrieval remain Phase 2 scope additions, not MVP blockers.

## Deployment gate
No VPS deployment until local tests pass, Neon migration plan is reviewed, secrets are configured outside git, staging bridge is validated, and rollback is documented.
