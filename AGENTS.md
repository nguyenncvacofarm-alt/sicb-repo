# AGENTS.md — Coding Agent Instructions

## Mission
Implement SICB according to `docs/TECHNICAL_SPEC.md`. Do not reinterpret locked decisions or silently expand scope.

## Mandatory reading order
1. `README.md`
2. `docs/TECHNICAL_SPEC.md`
3. `docs/INTEGRATION_SPEC.md`
4. `docs/IMPLEMENTATION_ROADMAP.md`
5. `docs/ARCHITECTURE_DECISIONS.md` and `docs/OPEN_DECISIONS.md`
6. `contracts/` (including `contract-rules.yaml`) and `config/`

`docs/TECHNICAL_SPEC.md` section 17 is authoritative for storage, bridge, scene authoring and approval. If any other section conflicts, section 17 wins; report the conflict, do not guess.

## Non-negotiable architecture
- Neon PostgreSQL is the primary database. Do not install PostgreSQL on the VPS.
- Google Sheets is the render bridge, not the primary business database.
- Google Drive stores snapshots and evidence artefacts.
- Keep existing n8n renderer workflows intact. Add adapters before considering workflow separation.
- Three targets, one per channel: `review_hub` (5 scenes, channel `reviewhub`), `vua_nam` (4 scenes, channel `vua_nam`), `radar` (8 scenes, channel `radar`). `flowbridge-policy-guard` is the single source of truth for channel names, scene counts and word counts; SICB only checks drift against it (`policy_guard_sync`).
- Human approval is mandatory and two-step (brief, then render). Never auto-approve.
- Approval takes effect only through the SICB API. Sheets columns are *requests*; never trust gate or approval values read from Sheets. The adapter must call `dispatch-check` and fail closed.
- Scenes are authored by an external creative workflow, not by SICB; which workflow is open (OQ-02). SICB exposes a neutral scene intake and validates scenes and claim references only. Never hard-code a specific workflow as the scene author.
- Do not invent contracts for workflows whose files have not been seen; record an `OQ-xx` instead. Open questions live only in `docs/OPEN_DECISIONS.md`.
- Every approval decision (accepted or denied) is written to `approval_audit_log` with a non-empty `reason`; the system never approves.
- Each Sheets column has exactly one owner (`contracts/contract-rules.yaml`); update by cell range, never overwrite a whole row; never overwrite `PROCESSING` or `SUCCESS` renderer rows.
- Runtime uses the `sicb_app` role on the pooled connection; migrations use the direct connection. Append-only tables are enforced with `ops/sql/roles.sql`.
- Keep the Neon worker event-driven; do not poll continuously.
- Evidence confidence, fact verification and policy status are separate gates.
- No automatic scoring/weight/prompt learning in MVP.
- Do not implement TikTok scraping or any collection that evades platform restrictions.

## Phase discipline
### Phase 0
Audit repository, identify gaps, propose package layout, write `IMPLEMENTATION_PLAN.md`, list assumptions and acceptance tests. No application code, no database migration, no VPS changes, no production Sheets writes.

### Phase 1+
Implement only after Phase 0 plan is reviewed. Use small commits and tests. Add Alembic migrations; never execute migrations against production without explicit approval.

## Engineering rules
- Python type hints; Pydantic at API boundaries.
- Pure deterministic scoring functions separated from LLM calls.
- Persist scoring/weights/prompt versions and immutable input snapshots.
- Idempotency keys required for job creation.
- Webhook HMAC verification, timestamp tolerance and replay protection.
- Fail closed on approval, evidence, fact and policy gates.
- Structured logs; redact secrets and personal data.
- No secrets in git, fixtures, logs or docs. Use `.env.example` with placeholders only.
- All external-source ingestion must check source enablement, ToS status, quota and retention policy.
- Keep editorial feedback separate from creative feedback.
- Do not make changes to render workflow JSON unless explicitly requested.
- Contracts: `tests/contracts` must stay green; changing a TSV header, JSON Schema or `contract-rules.yaml` requires bumping `contract_version` in `contract-rules.yaml` (patch for additive changes, minor for breaking ones, which also change `Schema_Version`) and updating tests and docs together. Run `python tools/validate_repo.py` before finishing.

## Definition of done for every phase
- Tests pass.
- Contracts and docs updated.
- Migration downgrade strategy documented where applicable.
- No secret values committed.
- Acceptance criteria checked and evidence recorded.
