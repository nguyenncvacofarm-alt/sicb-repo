# SICB ↔ n8n / Render Integration Specification

> **v1.2:** khi channel bật `auto_approve`, các bước "người duyệt" dưới đây do luật ở `TECHNICAL_SPEC.md` mục 18–19 thực hiện; mục rủi ro cao vẫn chờ người. Mặc định tắt.

**Version:** 1.1.2 · **Status:** khóa cho Phase 4 (adapter), chờ dry-run trên Sheets thật.
Nguồn chuẩn cho quy tắc máy đọc được: `contracts/contract-rules.yaml`. Quyết định và lý do: `docs/ARCHITECTURE_DECISIONS.md`. Spec nghiệp vụ: `docs/TECHNICAL_SPEC.md` mục 17.

## 1. Topology
```
SICB API/worker ↔ Neon (nguồn sự thật)
SICB ──ghi cột của SICB──► Sheets SICB_RENDER_BRIDGE ──► n8n adapter ──► PRODUCTION_WIDE ──► renderer hiện hữu
renderer/n8n ──ghi cột/sự kiện của mình──► SICB_OUTBOX / SICB_EVENTS ──► SICB reconcile ──► Neon
creative workflow (OQ-02) ──POST scenes──► SICB (validate) ──► SICB_SCENES
```
Sheets là bề mặt trao đổi và yêu cầu duyệt. **Mọi giá trị dùng cho quyết định dispatch phải được SICB tính lại từ Neon** (`dispatch-check`).

## 2. Các tab của bridge (header chính xác trong `contracts/sheets/`)
| Tab | Mục đích | Ghi |
|---|---|---|
| `SICB_REVIEW_BRIEFS` | Hàng đợi duyệt brief; người duyệt điền `Reviewer_Action` | SICB + người duyệt (theo cột) |
| `SICB_REVIEW_CLAIMS` | Hàng đợi review claim; người duyệt điền bằng chứng/trạng thái đề xuất | SICB + người duyệt (theo cột) |
| `SICB_OUTBOX` | Một hàng/render job (key `SICB_Job_ID`, khóa sản xuất `Video_ID`) | SICB, adapter, renderer callback, người duyệt: mỗi bên chỉ cột của mình |
| `SICB_SCENES` | Một hàng/scene, duy nhất theo (`SICB_Job_ID`, `Scene_No`); không gộp scene vào một ô JSON | SICB |
| `SICB_EVENTS` | Append-only; `Event_ID` xác định | SICB, adapter, renderer |

Ô rỗng được adapter coi là vắng mặt và số được ép kiểu trước khi validate bằng JSON Schema v1.1. Cột trong tab protected chỉ service account được sửa; cột `human` mở cho người duyệt và chỉ là yêu cầu (xem `contract-rules.yaml`, `column_ownership`).

## 3. Quy trình đầu-cuối
1. SICB tạo brief `pending_approval` → ghi `SICB_REVIEW_BRIEFS`.
2. Người duyệt điền `Reviewer_Action=APPROVE|REJECT` → n8n gọi `POST /briefs/{id}/transition` → SICB xác thực gate, ghi quyết định vào Neon, ghi `SICB_Result`.
3. Brief `approved` → SICB tạo `render_job` (`awaiting_scenes`) và phát `brief.approved`.
4. **Workflow sáng tạo (chưa xác định, OQ-02) tạo scene** (SICB không viết scene) → `POST /render-jobs/{id}/scenes`. SICB validate: đúng số scene, thời lượng/role theo target, prompt theo `Asset_Type`, `Claim_IDs` thuộc brief, `Stat_Value` có claim, channel khớp target. Sai → trả lý do, producer sửa.
5. PASS → SICB tính `Fact_Verification_Status`, `Policy_Status`, `Payload_Hash`; ghi `SICB_OUTBOX` + `SICB_SCENES`; `Dispatch_Status=NOT_READY` cho đến khi duyệt render.
6. Người duyệt điền `Reviewer_Action=APPROVE_RENDER|REJECT_RENDER` trên OUTBOX → n8n gọi `POST /render-jobs/{id}/approve` → SICB ghi `Human_Approval`, `Approved_By/At`, `Approval_Signature`, `Dispatch_Status=READY`.
7. **Adapter** gọi `POST /render-jobs/{id}/dispatch-check`. `allowed=false` hoặc lỗi → không dispatch (fail-closed).
8. `allowed=true` → map sang `PRODUCTION_WIDE` (mục 5, 6), upsert theo `Video_ID`, không ghi đè `PROCESSING`/`SUCCESS`; ghi `Dispatch_Status=DISPATCHED`, `Dispatched_At` và sự kiện `DISPATCHED`.
9. Renderer ghi `SICB_EVENTS` và cột của mình; SICB **reconcile** về Neon; `RENDER_SUCCEEDED` → brief `produced`.

## 4. Dispatch gates (tất cả bắt buộc, do SICB đánh giá)
Chi tiết ở `contract-rules.yaml › dispatch_gates`. Tóm tắt: duyệt render hợp lệ và chữ ký khớp; `Evidence_Confidence ≥ ngưỡng` (ngưỡng từ `weights_version`); fact `VERIFIED` hoặc `NOT_REQUIRED` (`limited` không đủ); policy `PASS`; scene `PASS`; `SICB_Job_ID`/`Video_ID` duy nhất; target hợp lệ; schema version được hỗ trợ; hàng renderer chưa `PROCESSING`/`SUCCESS`.
Điểm Opportunity không thay thế Confidence. Policy `PASS` không thay `VERIFIED`.

## 5. Review Hub (`review_hub`, kênh `reviewhub`)
- Sheet đích: `PRODUCTION_WIDE` trong spreadsheet Review Hub hiện hữu; giữ cột và logic update theo `Video_ID`.
- Đúng 5 scene, thời lượng `4,6,6,4,4` (tổng 24 giây).
- Map: `S#_Duration`, `S#_Video_Prompt`, `S#_Voiceover`, `S#_Char_Names`, `S#_OnScreen_Text`.
- Selector hiện hardcode `on_screen: ''`; cần patch đọc `S#_OnScreen_Text` nếu dùng on-screen text. Selector phải giữ lineage xuyên suốt.

## 5b. Vua Nấm (`vua_nam`)
- Target 4 cảnh, role `hook,mechanism,evidence,takeaway`, thời lượng `6,8,8,6` (tổng 28; đơn vị giây chưa xác nhận). Nguồn chuẩn: `flowbridge-policy-guard`, đã đối chiếu 2026-12-16 (`CHANNEL_PROFILES.vua_nam`: giây, 28 giây tổng).
- Renderer/adapter, sheet đích và map `S#_*` cho target này **chưa biết** (OQ-18). Không suy từ Review Hub 5 cảnh; không dùng chung `PRODUCTION_WIDE` của Review Hub nếu chưa audit.
- Kênh `reviewhub` (video bán hàng TikTok Shop) dùng target `review_hub`; hai kênh không dùng chung target (ADR-006).

## 6. RADAR (`radar`)
- Sheet đích: `PRODUCTION_WIDE` trong spreadsheet RADAR hiện hữu.
- Đúng 8 scene, role theo thứ tự `hook,context,data,mechanism,explain,impact,angle,takeaway`.
- Map role, voiceover, prompt slot, stat value/label vào cột `S#_*`. `Asset_Type` video/image và thời lượng theo config RADAR thực tế, **không suy từ tên role** (OQ-10).

## 7. Điểm chèn adapter
**Vào:** trong mỗi nhánh, sau cấu hình nhánh và trước `Đọc PRODUCTION_WIDE`: đọc OUTBOX ứng viên (`Dispatch_Status=READY`) → `dispatch-check` → validate scene theo target → map → upsert theo `Video_ID` → ghi OUTBOX (cột adapter) + `SICB_EVENTS`.
**Ra:** sau các node progress/completion/error hiện hữu: append `SICB_EVENTS` (Event_ID xác định, kiểm trùng trước khi ghi), cập nhật cột renderer của hàng OUTBOX theo `SICB_Job_ID`, callback SICB API nếu đã cấu hình. Sự kiện phải mang lineage; không dựa vào trường selector đã bị loại ở node trước.

## 8. Lineage bắt buộc
`SICB_Job_ID`, `Editorial_Brief_ID`, `Research_Run_ID`, `Source_Snapshot_ID`, `Topic_ID`, `Pillar_ID`, `Angle_ID`, `Channel_ID`, `Evidence_Confidence`, `Fact_Verification_Status`, `Policy_Status`, `Editorial_Score`, `Scoring_Version`, `Payload_Version`. Thêm vào các tab production và hàng đợi downstream nếu có thể, không xóa/đổi tên cột hiện có. Bốn trường `…_ID` là bắt buộc trong schema outbox.

## 9. Nhất quán và đồng thời
- Sheets không có giao dịch đa tab và không có compare-and-swap. Mỗi **cột** có một chủ sở hữu; cập nhật theo vùng ô, không ghi đè cả hàng.
- `Event_ID = sha1(SICB_Job_ID|Event_Type|Event_Source|Retry_Count|Renderer_Status|Done_Count)`; trùng thì bỏ qua.
- `PROCESSING` lock của workflow hiện hữu chỉ cục bộ theo pipeline/sheet; không coi là lock toàn cục.
- Neon thắng khi lệch; SICB ghi lại cột của mình và phát cảnh báo.
- **Reconcile:** `POST /bridge/reconcile` do n8n cron kích; chỉ chạy khi có render job hoạt động (tránh giữ Neon luôn bật). Đối soát ba chiều Neon/Sheets/renderer, bảng quy tắc sửa và DDL: `TECHNICAL_SPEC.md` mục 17.6.1 và D.3. Callback webhook ký HMAC là tùy chọn bổ sung.

## 10. Rollout
1. Tạo spreadsheet bridge, protected ranges, header từ `contracts/sheets/`.
2. Thêm cột lineage vào các tab production hiện có (không xóa/đổi tên).
3. Implement adapter trong workflow sao chép/staging.
4. Dry-run chỉ validate, không ghi tab production.
5. Một job được duyệt cho mỗi target trên staging.
6. Kiểm tra progress, failure, retry, completion, Drive link, lineage, mất callback + reconcile.
7. Bật dispatch production sau feature flag.
8. Rollback: tắt dispatch; quy trình thủ công hiện hữu vẫn dùng được.

## 11. Lưu ý đã biết
- Review Hub selector hardcode `on_screen: ''`; cần patch nếu dùng on-screen text.
- Selector phải mang lineage; nếu không, callback mất liên kết.
- Dùng append-or-update của node Google Sheets nếu bản n8n hỗ trợ; nếu không, đọc theo key rồi update/append.
- Không tách workflow trong giai đoạn tích hợp này.
- Cột `Thumbnail_Prompt`/`Thumbnail_Refs` có trong OUTBOX nhưng chưa có mô tả chủ sở hữu và luồng sử dụng (OQ-09).
