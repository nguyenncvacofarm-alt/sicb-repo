# Open Decisions (v1.1.2) — nguồn duy nhất cho câu hỏi mở

Mã `OQ-xx` là định danh ổn định. Mọi tài liệu, config và test chỉ trỏ tới mã này; **không dùng số thứ tự** (`#12`, "câu hỏi mở số 4").
`tools/validate_repo.py` kiểm: mọi `OQ-xx` được nhắc đều có ở bảng này, và không còn kiểu tham chiếu cũ. `UNRESOLVED_REPORT.md` được sinh từ bảng này.

Không đoán ngầm: khi chưa thấy dữ liệu thật thì ghi OQ, không tự suy diễn contract.

## Bảng câu hỏi mở

| ID | Câu hỏi | Chặn | Trạng thái | Số cũ (spec §16 / OPEN_DECISIONS v1.1) |
|---|---|---|---|---|
| OQ-01 | Gói Neon thực tế: hạn mức compute/dung lượng, retention, extension (`pg_trgm`), hành vi pooled với psycopg | Phase 1 | OPEN | 13 / 1 |
| OQ-02 | Workflow sáng tạo nào tạo scene, và hợp đồng của nó (nhận brief, gửi scene, retry). WF2.5 AI Director từng được xây nhưng chỉ sinh góc sáng tạo + Director Brief, không sinh scene; file không tìm thấy | Phase 4 | OPEN | 3 / 4 |
| OQ-03 | Hợp đồng đọc-chỉ Knowledge_DB: định dạng reference, cách lấy tài liệu, trạng thái claim hiện có | Phase 2 | OPEN | 4 / 4 |
| OQ-04 | Sheet ID production, chia sẻ service account, protected range | Phase 4 | OPEN | – / 2 |
| OQ-05 | SICB API công khai hay riêng tư; route reverse proxy trên VPS | Phase 3 | OPEN | – / 3 |
| OQ-06 | Danh tính và SLA người duyệt; cách biết ai sửa ô trên Sheets (Apps Script `onEdit` hay reviewer mặc định theo channel) | Phase 3 | OPEN | 6, 14 / 6 |
| OQ-07 | Reviewer đủ chuyên môn cho claim `high`/`critical`: y sinh/sản phẩm (Vua Nấm), tài chính (Radar); quy tắc khi quá SLA | Trước production | OPEN | 9 / 9 |
| OQ-08 | `claim_type_policies` và disclaimer của Radar (kênh tài chính); hiện chỉ là đề xuất | Phase 2 | OPEN | 10 / 10 |
| OQ-09 | Cột `Thumbnail_Prompt`/`Thumbnail_Refs`: ai tạo, ai dùng, bước nào | Phase 4 | OPEN | 12 / 11 |
| OQ-10 | Mẫu thật của `PRODUCTION_WIDE` (`S#_*`) cho từng target; role, `Asset_Type` và thời lượng thực của RADAR; adapter phản chiếu config thực, không suy từ tên role | Phase 0 | OPEN | 11 / 5, 12 |
| OQ-11 | Ngưỡng Evidence Confidence cuối cùng, số nguồn độc lập tối thiểu, trọng số/N_target/half-life/fit_min (hiện đều **[GIẢ ĐỊNH]**, cần eval/backtest) | Trước production | OPEN | 8 / 7 |
| OQ-12 | YouTube API compliance cho use case dữ liệu đối thủ/đa content owner | Phase 2 | OPEN | 1 / – |
| OQ-13 | Google Trends: quyền API alpha hay CSV/thủ công trong MVP | Phase 2 | OPEN | 2 / – |
| OQ-14 | ToS và ngân sách quota theo từng nguồn | Phase 2 | OPEN | – / 8 |
| OQ-15 | Review Hub schema: metric nào thật sự có; field không có để null | Phase 2 | OPEN | 5 / – |
| OQ-16 | Model/provider cho từng bước; khóa giá theo model thực tế và ngân sách job | Phase 2 | OPEN | 7 / – |
| OQ-17 | SICB thay bước chọn tin của Radar v3.5 hay chạy song song (hai đường cùng ghi `PRODUCTION_WIDE` dễ lệch) | Phase 4 | OPEN | – / – (bàn giao 2026-12-15, mục 5.3) |
| OQ-18 | Target `vua_nam` (4 cảnh): renderer/adapter nào nhận (policy-guard cho biết cấu trúc nhưng không cho biết renderer), `Asset_Type` từng role, field `S#_*` tương ứng, `engine` của brief | Phase 4 | OPEN | – / – (quyết định 2026-12-15: cấp brief cho cả hai) |
| OQ-19 | Đồng bộ với `flowbridge-policy-guard`. **ĐÃ ĐỐI CHIẾU 2026-12-16** với flowbridge-skills@016b341 (SKILL v3.13.1): 4 cảnh, 6/8/8/6 giây, hook/mechanism/evidence/takeaway cho `vua_nam`; 5 cảnh cho `reviewhub`; 8 role cho `radar`. Còn lại: chạy lại `tools/export_policy_guard_snapshot.py` + `check_policy_guard_drift.py` mỗi khi policy-guard đổi (có thể đưa vào CI) | Trước production | RESOLVED | – / – |
| OQ-20 | Kênh `reviewhub` (video bán hàng TikTok Shop): tên kênh **đã rõ** (hồ sơ `reviewhub`, bí danh `tiktok-shop-affiliate`); còn thiếu claim policy sản phẩm cho SICB (policy-guard đã cấm các cụm quảng cáo/y tế nhưng chưa có `claim_type_policies`), reviewer, pillar/persona; config đang `enabled: false` | Phase 2 | OPEN | – / – |
| OQ-21 | Radar Scene Authoring: R01–R09 (thời lượng thực từng scene, kịch bản mẫu, mô hình LLM, ví dụ số giả định, vị trí/nội dung CTA, giữ/thay bước chọn tin, ghi staging hay chờ cổng scene, gọi trực tiếp người nghe, nguồn phụ). Theo dõi ở Claude Doc "Radar Scene Authoring v0.1"; ở đây chỉ trỏ tới | Phase 4 | OPEN | – / – |
| OQ-22 | Tham số vận hành reconcile: chu kỳ cron, ngưỡng "kẹt", kênh cảnh báo (mục 17.6.1) | Phase 4 | OPEN | – / – |

## Đã chốt (xem `docs/ARCHITECTURE_DECISIONS.md`)
- Duyệt hai bước, chỉ có hiệu lực qua SICB API (ADR-002).
- Neon là database chính; runtime pooled, migration direct (ADR-003).
- Ánh xạ fact/policy và dispatch gate (ADR-004).
- Callback đầu tiên bằng `SICB_EVENTS` và đối soát (ADR-005).
- Mỗi channel dùng đúng một target; ba target `review_hub`, `vua_nam`, `radar` (ADR-006).
- Audit duyệt hợp nhất, bắt buộc `reason` (ADR-007).
- Reconciliation ba chiều (ADR-008).
- Ai tạo scene: **chưa chốt** workflow nào (ADR-001, OQ-02); đã chốt SICB không sinh scene và mở cổng nhận scene trung lập.
