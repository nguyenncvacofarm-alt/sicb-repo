# Architecture Decisions (ADR rút gọn)

Đổi tên từ `DECISIONS_LOG.md` ở v1.1.1. Câu hỏi mở nằm ở `docs/OPEN_DECISIONS.md` (mã `OQ-xx`).

## ADR-001 — Ai tạo nội dung scene (2026-12-13, **sửa 2026-12-15**)
**Quyết định hiện hành:** SICB **không** sinh scene/kịch bản. Scene do một **workflow sáng tạo bên ngoài** tạo từ brief đã duyệt và gửi vào SICB để validate. SICB mở **cổng nhận scene trung lập** (`POST /api/v1/render-jobs/{id}/scenes`, schema `sicb-scene-batch-v1.1`): producer nào có credential cũng gửi được, định danh producer ghi ở `authored_by`.
**Chưa chốt:** đó là workflow nào (OQ-02). Một workflow Radar 8 cảnh sẽ được xây trước (OQ-21).
**Lịch sử:** bản 2026-12-13 ghi "WF2.5 AI Director tạo scene". Sai so với thực tế: WF2.5 từng được xây để sinh góc sáng tạo và Director Brief, không sinh scene, và file workflow không tìm thấy. Mọi chỗ ghi cứng đã đổi thành "workflow sáng tạo (chưa xác định, OQ-02)".
**Hệ quả giữ nguyên:** `Claim_IDs` mỗi scene; scene có `Stat_Value` phải có claim; claim phải thuộc brief đã duyệt.
**Rủi ro:** producer có thể thêm khẳng định không có claim → chặn cuối bằng duyệt render và policy filter. Phương án thay thế bị loại: module scene planner trong SICB.

## ADR-002 — Duyệt hai bước, chỉ có hiệu lực qua SICB (2026-12-13)
**Quyết định:** (1) duyệt brief, (2) duyệt render. Sheets chỉ là bề mặt gửi *yêu cầu*; SICB xác thực gate, ghi quyết định vào Neon và ghi `Human_Approval` + `Approval_Signature`. Adapter bắt buộc gọi `dispatch-check` và fail-closed.
**Lý do:** ai có quyền sửa ô cũng có thể gõ `APPROVED`; nội dung xuất bản (voiceover) chỉ tồn tại sau bước scene.
**Hệ quả:** cột `human` tách khỏi `sicb` theo protected range; `Payload_Hash` chống sửa sau duyệt. Người dùng đơn lẻ phải duyệt hai lần, chấp nhận cho kênh sức khỏe.
**Giới hạn:** danh tính người sửa ô trên Sheets không chắc có (OQ-06).

## ADR-003 — Neon làm database chính (2026-12-12, cập nhật 2026-12-13)
**Quyết định:** Neon PostgreSQL; project `SICB repo`, AWS Singapore, gói Free. Runtime dùng chuỗi pooled (`sicb_app`), migration dùng chuỗi direct (`neondb_owner`). Worker hướng sự kiện. `pg_dump` hằng ngày lên Drive. Branch `staging` cho mọi migration.
**Lý do:** không cài Postgres trên VPS; vùng gần Việt Nam; branching để thử migration.
**Rủi ro:** history retention ngắn, giới hạn compute gói Free, hành vi pooled; cần đối chiếu tài liệu Neon (OQ-01).

## ADR-004 — Ánh xạ trạng thái và dispatch gate (2026-12-13)
**Quyết định:** `limited` không đủ để dispatch; `NOT_REQUIRED` do SICB tính và được phép dispatch; policy gộp worst-of; ngưỡng confidence lấy từ `weights_version`. Quy tắc máy đọc được ở `contracts/contract-rules.yaml`.
**Lý do:** loại mâu thuẫn giữa G3 (cho phép duyệt brief với claim `limited`) và dispatch (đòi `VERIFIED`).

## ADR-005 — Callback và đối soát (2026-12-13)
**Quyết định:** triển khai đầu: renderer ghi `SICB_EVENTS` và cột của mình; SICB `reconcile` đọc về Neon, chỉ khi có render job hoạt động. Webhook ký HMAC là tùy chọn. Neon thắng khi lệch. Chi tiết quy tắc sửa lệch: ADR-008 và `TECHNICAL_SPEC.md` mục 17.6.1.
**Lý do:** ít thay đổi workflow hiện hữu; tránh giữ Neon luôn bật.

## ADR-006 — Mỗi channel một target; ba target (2026-12-15)
**Bối cảnh:** repo v1.1.0 gắn kênh `vua_nam` với hợp đồng Review Hub 5 cảnh (4/6/6/4/4). Trong `flowbridge-policy-guard`, `vua_nam` là hồ sơ **4 cảnh 6/8/8/6** (hook, mechanism, evidence, takeaway); hồ sơ 5 cảnh `reviewhub` là video bán hàng TikTok Shop.
**Quyết định (chủ dự án, 2026-12-15):** SICB cấp brief cho **cả hai**: Vua Nấm 4 cảnh và reviewhub 5 cảnh (cùng Radar 8 cảnh).
- Ba `Pipeline_Target`: `review_hub` (5), `vua_nam` (4), `radar` (8).
- Ba channel: `vua_nam`→`vua_nam`, `reviewhub`→`review_hub`, `radar`→`radar`. Ánh xạ 1-1 ở `contract-rules.yaml › channel_targets`; `dispatch-check` trả `CHANNEL_TARGET_MISMATCH` nếu lệch.
- `flowbridge-policy-guard` là nguồn chuẩn duy nhất cho tên kênh, số cảnh, số chữ. SICB chỉ đối chiếu (`policy_guard_sync`, `tools/check_policy_guard_drift.py`); Đã đối chiếu 2026-12-16 với flowbridge-skills@016b341 (`IN_SYNC`; OQ-19 đóng). Lệch (`DRIFT`) chặn bật dispatch.
**Chưa biết:** renderer/adapter và asset type của target `vua_nam` (OQ-18); claim policy, reviewer của kênh `reviewhub` (OQ-20, config `enabled: false`). Hồ sơ `conam_review` và `healing_podcast` của policy-guard nằm ngoài phạm vi SICB.
**Hệ quả:** schema outbox/scene/event thêm `vua_nam`; thêm ví dụ `vua_nam_job.valid.json`; `reviewhub.yaml` mới; ví dụ `review_hub_job` đổi `Channel_ID` thành `reviewhub` (v1.1.0 ghi nhầm `vua_nam`).
**Giữ nguyên:** nếu sau này một channel cần nhiều target thì phải có ADR mới.

## ADR-007 — Audit duyệt hợp nhất, bắt buộc `reason` (2026-12-15)
**Quyết định:** một bảng append-only `approval_audit_log` ghi mọi quyết định duyệt, thay `brief_status_history` và `render_approvals`; `claim_reviews` giữ phần bằng chứng và trỏ về `audit_id`. `reason` NOT NULL, không rỗng, kể cả quyết định hệ thống (`expire`) và yêu cầu bị từ chối (`outcome='denied'`).
**Lý do:** ba bảng cũ không đồng nhất (reason nullable ở hai bảng), khó truy vết theo người/thời gian. Một log duy nhất làm đối soát và kiểm toán đơn giản.
**Hệ quả:** DDL D.2/D.3, `ops/sql/roles.sql` (append-only), mục 4.4/9.4/11.2 cập nhật. DDL chưa chạy trên Neon thật.

## ADR-008 — Reconciliation ba chiều (2026-12-15)
**Quyết định:** worker đối soát so ba nguồn: Neon, Sheets bridge, bằng chứng renderer (hàng `PRODUCTION_WIDE` + Drive). Mỗi lệch thành một `reconciliation_findings` kèm hành động sửa theo bảng quy tắc ở mục 17.6.1. Quan sát từ renderer được nhập vào Neon khi hợp lệ và đơn điệu; sau đó Neon thắng cho phần SICB sở hữu. Bên ngoài không bao giờ ghi đè approval/gate.
**Lý do:** v1.1.0 chỉ mô tả bằng văn xuôi; thiếu quy tắc xử lý callback mất, ô bị sửa tay, sự kiện trùng/đến muộn.

## ADR-009 — Tự động theo rủi ro (2026-12-30), thay phần "người duyệt" của ADR-002
**Quyết định:** hai bước duyệt giữ nguyên nhưng channel bật `auto_approve` thì luật trong code duyệt; rủi ro cao thành nháp (spec mục 18).
**Lý do:** chủ repo cần tự động đến video, không duyệt từng mục.
**Giới hạn:** đoạn trích thật không bảo đảm hiểu đúng nghiên cứu; hai model có thể cùng sai.
