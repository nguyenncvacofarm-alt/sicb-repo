# SICB — Channel & Topic Intelligence Repository

**Repo baseline:** `v1.0.0` · **Spec status:** architecture locked for implementation planning  
**Purpose:** discover, validate, score and prepare evidence-backed editorial briefs for human approval; hand approved briefs to existing production workflows.

## Locked architecture
- Neon PostgreSQL = primary business database.
- Google Sheets `SICB_RENDER_BRIDGE` = approval/dispatch exchange interface with n8n and existing render workflows.
- Google Drive = snapshots and evidence artefacts.
- VPS = lightweight API/worker only; no SICB PostgreSQL or Redis service on VPS.
- Keep current Review Hub and RADAR workflows intact; integrate adapters first, split later.

## Start here
1. Read `AGENTS.md`.
2. Read `docs/TECHNICAL_SPEC.md` (authoritative current spec).
3. Read `docs/INTEGRATION_SPEC.md`.
4. Read `docs/IMPLEMENTATION_ROADMAP.md`.
5. Start with Phase 0 only. Do not deploy or run production migrations.

## Repository map
- `docs/`: architecture, contracts, integration and rollout.
- `contracts/sheets/`: copy/paste TSV header rows for bridge tabs.
- `contracts/json-schema/`: machine-readable payload contracts.
- `config/`: channel and source configuration examples; no secrets.
- `tests/acceptance/`: MVP acceptance checklist.
- `docs/archive/`: preserved superseded source specification.

## Important
This is a specification-first starter repository, not a completed application. It deliberately contains no production credentials, live database connection, or modified n8n workflow export.
