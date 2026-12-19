# Changelog

## 1.1.2 — 2026-12-16
- **OQ-19 đóng:** đối chiếu với `flowbridge-skills@016b341` (flowbridge-policy-guard SKILL v3.13.1). `vua_nam` = 4 cảnh 6/8/8/6 giây, hook/mechanism/evidence/takeaway; `reviewhub` = 5 cảnh 4/6/6/4/4, hook/product_intro/social_proof/price/cta; `radar` = 8 role đúng thứ tự. `policy_guard_sync.status = IN_SYNC`.
- `review_hub` có `role_order` (trước là tự do); ví dụ job đổi role `s1..s5` thành stages thật.
- `voiceover_words` (số chữ mỗi cảnh) vào `contract-rules.yaml` cho ba target và được so khi đồng bộ. SICB chưa ép số chữ khi validate scene.
- Thêm `tools/export_policy_guard_snapshot.py`; snapshot lưu ở `contracts/policy-guard-snapshots/`. Bỏ file snapshot ví dụ giả.
- OQ-20: tên kênh `reviewhub` đã rõ; còn claim policy sản phẩm và reviewer. `contract_version` 1.1.2.

## 1.1.1 — 2026-12-15
- **Targets/channels (ADR-006):** SICB serves both Vua Nấm (new target `vua_nam`, 4 scenes, 6/8/8/6) and Review Hub (5 scenes), plus Radar (8). One target per channel (`channel_targets`); new channel `reviewhub`; fixed v1.1.0 mistake that tied channel `vua_nam` to the 5-scene template. `vua_nam` values are **unverified against policy-guard** (OQ-19, `policy_guard_sync.status = UNVERIFIED`).
- **ADR-001 corrected:** no longer states that WF2.5 authors scenes; the creative workflow is open (OQ-02); neutral scene intake.
- `DECISIONS_LOG.md` → `ARCHITECTURE_DECISIONS.md` (adds ADR-006..008). Open questions now `OQ-xx` in `OPEN_DECISIONS.md` only.
- Unified `approval_audit_log` (reason required; denied requests logged; system cannot approve). Reconciliation worker section 17.6.1 with DDL D.3.
- New JSON Schemas: review brief row, review claim row, editorial brief, scene batch, dispatch-check response, policy-guard snapshot; standardized `dispatch_reason_codes`.
- Tests 22 → 57; reference logic moved to `contracts/reference/`; `tools/validate_repo.py`, `tools/check_policy_guard_drift.py`; generated `VALIDATION_REPORT.md` and `UNRESOLVED_REPORT.md`.
- Restored v1.0.0 documents into `docs/archive/v1.0.0/`; kept the condensed v1.1.0 draft in `docs/archive/v1.1.0-condensed-draft/`.
- Not done / not verified: DDL has not been run on Neon; no integration tests; policy-guard file not seen.

## 1.1.0 — 2026-12-13
- Merge spec FINAL into `docs/TECHNICAL_SPEC.md`; Neon replaces "PostgreSQL on VPS" in the body; new section 17 (storage, Sheets bridge, scene authoring, two-step approval); consistent Phase numbering with `IMPLEMENTATION_ROADMAP.md`.
- Decide: WF2.5 authors scenes (ADR-001); approval only through SICB API with `dispatch-check` (ADR-002); enum mapping and dispatch gate (ADR-004).
- Contracts v1.1: stricter outbox/scene schemas, new event schema, review tabs, `contract-rules.yaml`, examples, 22 tests.
- DDL D.2 (render jobs, scenes, approvals, dispatch checks, events); Pydantic E.2 (scene batch, gates).
- `ops/sql/roles.sql`, fuller `.env.example`, `.gitignore`.
- Old spec preserved under `docs/archive/`.

## 1.0.0 — 2026-12-12
- Initial specification-first starter.
