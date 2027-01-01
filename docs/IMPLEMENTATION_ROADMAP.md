# Implementation Roadmap (v1.1.2)

> **v1.2:** khi channel bật `auto_approve`, các bước "người duyệt" dưới đây do luật ở `TECHNICAL_SPEC.md` mục 18–19 thực hiện; mục rủi ro cao vẫn chờ người. Mặc định tắt.

Số Phase ở đây là chuẩn; `docs/TECHNICAL_SPEC.md` mục 15 khớp với tài liệu này.

## Phase 0 — Audit và kế hoạch (không code)
- Xác minh repo, runtime, Python target, ràng buộc triển khai.
- Rà soát nhất quán spec; liệt kê câu hỏi mở (`docs/OPEN_DECISIONS.md`).
- Audit workflow sáng tạo hiện có (WF2.5 nếu tìm lại được file; OQ-02), Knowledge_DB và hợp đồng renderer thực tế (Review Hub, Vua Nấm, RADAR); không giả định trường chưa kiểm chứng. Lấy mẫu `PRODUCTION_WIDE`.
- Chạy lại `tools/export_policy_guard_snapshot.py` + `tools/check_policy_guard_drift.py` trên bản mới nhất của flowbridge-skills trước khi chốt kế hoạch (đã `IN_SYNC` ở 2026-12-16).
- Xác nhận ToS/quota từng nguồn; giới hạn gói Neon.
- Sản phẩm: `IMPLEMENTATION_PLAN.md`, `OPEN_QUESTIONS.md`, ma trận test, sổ rủi ro.
- Thoát: người dùng duyệt kế hoạch.

## Phase 1 — Nền tảng
- Scaffold Python, settings, log có cấu trúc, health endpoint.
- Kết nối Neon (direct cho migration, pooled cho runtime), Alembic baseline, SQLAlchemy + Pydantic.
- `ops/sql/roles.sql` (chạy trên branch staging trước); loader cấu hình channel/source.
- CI lint/type/test; chạy `tests/contracts`.
- Chưa ingest thật trước khi source policy được rà soát.

## Phase 2 — Core intelligence
- Source registry, Signal, provenance, snapshot bất biến, Topic Memory + dedup.
- Scorer thuần code + gate, có unit test; rubric/prompt có version.
- Angle discovery.
- **Claim registry, rủi ro theo loại và review claim thủ công có audit** (`approval_audit_log` + `claim_reviews`) trước angle validation, để claim có đường tới trạng thái hợp lệ.

## Phase 3 — Brief, duyệt, eval v0
- Brief JSON Schema v1.1, state machine, duyệt người dùng.
- API, idempotency, webhook HMAC + replay protection.
- Hàng đợi duyệt trên Sheets (`SICB_REVIEW_BRIEFS`, `SICB_REVIEW_CLAIMS`) với mô hình "yêu cầu → SICB xác thực".
- **Eval set v0 và replay lịch sử** (tối thiểu để đo false approval) trước khi bật dispatch.

## Phase 4 — Scene authoring và render adapter
- Render job, Scene API + validator, duyệt render, `dispatch-check`, `Payload_Hash`/`Approval_Signature`.
- Cổng nhận scene trung lập và hợp đồng với workflow sáng tạo được chọn (OQ-02).
- Sheets bridge: OUTBOX/SCENES/EVENTS, quyền sở hữu cột, reconcile.
- Mapper Review Hub 5 scene, Vua Nấm 4 scene (OQ-18) và RADAR 8 scene. Reconciliation worker (mục 17.6.1). Dry-run → staging → production sau feature flag. Không tách workflow hiện hữu.

## Phase 5 — Feedback và hardening
- Feedback editorial/creative tách lớp.
- Backtest, quan sát, retry, backup/restore (kể cả `pg_dump` hằng ngày lên Drive và thử khôi phục), runbook.

## Phase 6 — Mở rộng (không chặn MVP)
- Comment Miner 4 tầng, fact retrieval tự động (PubMed/Europe PMC), pillar/series/calendar, weight tuner chế độ đề xuất.

## Cổng triển khai
Không deploy lên VPS cho đến khi: test local xanh, kế hoạch migration Neon được duyệt (đã chạy trên branch staging), secret cấu hình ngoài git, staging bridge kiểm chứng cho từng target và `policy_guard_sync` không ở trạng thái `DRIFT`, rollback được ghi tài liệu.
Cổng bật **production dispatch** (Phase 4 bước cuối): eval v0 đã chạy, backup khôi phục thử thành công, người duyệt cả hai bước đã xác định.
