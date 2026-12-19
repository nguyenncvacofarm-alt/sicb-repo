# AGENTS.md — Coding Agent Instructions

## Mission
Implement SICB according to `docs/TECHNICAL_SPEC.md`. Do not reinterpret locked decisions or silently expand scope.

## Mandatory reading order
1. `README.md`
2. `docs/TECHNICAL_SPEC.md`
3. `docs/INTEGRATION_SPEC.md`
4. `docs/IMPLEMENTATION_ROADMAP.md`
5. `contracts/` and `config/`

## Non-negotiable architecture
- Neon PostgreSQL is the primary database. Do not install PostgreSQL on the VPS.
- Google Sheets is the render bridge, not the primary business database.
- Google Drive stores snapshots and evidence artefacts.
- Keep existing n8n renderer workflows intact. Add adapters before considering workflow separation.
- Two targets: `review_hub` (5 scenes) and `radar` (8 scenes).
- Human approval is mandatory. Never auto-approve.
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

## Definition of done for every phase
- Tests pass.
- Contracts and docs updated.
- Migration downgrade strategy documented where applicable.
- No secret values committed.
- Acceptance criteria checked and evidence recorded.
