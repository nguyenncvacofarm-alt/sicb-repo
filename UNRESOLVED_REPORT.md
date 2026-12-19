# UNRESOLVED_REPORT

Sinh bởi `tools/validate_repo.py` · 2026-12-16. Nguồn: `docs/OPEN_DECISIONS.md` và các dấu hiệu chưa chốt trong repo.

## 1. Câu hỏi mở (21)

Tóm tắt theo mức chặn: **Phase 0**: OQ-10; **Phase 1**: OQ-01; **Phase 2**: OQ-03, OQ-08, OQ-12, OQ-13, OQ-14, OQ-15, OQ-16, OQ-20; **Phase 3**: OQ-05, OQ-06; **Phase 4**: OQ-02, OQ-04, OQ-09, OQ-17, OQ-18, OQ-21, OQ-22; **Trước production**: OQ-07, OQ-11

| ID | Câu hỏi | Chặn | Trạng thái |
|---|---|---|---|
| OQ-01 | Gói Neon thực tế: hạn mức compute/dung lượng, retention, extension (`pg_trgm`), hành vi pooled với psycopg | Phase 1 | OPEN |
| OQ-02 | Workflow sáng tạo nào tạo scene, và hợp đồng của nó (nhận brief, gửi scene, retry). WF2.5 AI Director từng được xây nhưng chỉ sinh góc sáng tạo + Director Brief, không sinh scene; file không tìm thấy | Phase 4 | OPEN |
| OQ-03 | Hợp đồng đọc-chỉ Knowledge_DB: định dạng reference, cách lấy tài liệu, trạng thái claim hiện có | Phase 2 | OPEN |
| OQ-04 | Sheet ID production, chia sẻ service account, protected range | Phase 4 | OPEN |
| OQ-05 | SICB API công khai hay riêng tư; route reverse proxy trên VPS | Phase 3 | OPEN |
| OQ-06 | Danh tính và SLA người duyệt; cách biết ai sửa ô trên Sheets (Apps Script `onEdit` hay reviewer mặc định theo channel) | Phase 3 | OPEN |
| OQ-07 | Reviewer đủ chuyên môn cho claim `high`/`critical`: y sinh/sản phẩm (Vua Nấm), tài chính (Radar); quy tắc khi quá SLA | Trước production | OPEN |
| OQ-08 | `claim_type_policies` và disclaimer của Radar (kênh tài chính); hiện chỉ là đề xuất | Phase 2 | OPEN |
| OQ-09 | Cột `Thumbnail_Prompt`/`Thumbnail_Refs`: ai tạo, ai dùng, bước nào | Phase 4 | OPEN |
| OQ-10 | Mẫu thật của `PRODUCTION_WIDE` (`S#_*`) cho từng target; role, `Asset_Type` và thời lượng thực của RADAR; adapter phản chiếu config thực, không suy từ tên role | Phase 0 | OPEN |
| OQ-11 | Ngưỡng Evidence Confidence cuối cùng, số nguồn độc lập tối thiểu, trọng số/N_target/half-life/fit_min (hiện đều **[GIẢ ĐỊNH]**, cần eval/backtest) | Trước production | OPEN |
| OQ-12 | YouTube API compliance cho use case dữ liệu đối thủ/đa content owner | Phase 2 | OPEN |
| OQ-13 | Google Trends: quyền API alpha hay CSV/thủ công trong MVP | Phase 2 | OPEN |
| OQ-14 | ToS và ngân sách quota theo từng nguồn | Phase 2 | OPEN |
| OQ-15 | Review Hub schema: metric nào thật sự có; field không có để null | Phase 2 | OPEN |
| OQ-16 | Model/provider cho từng bước; khóa giá theo model thực tế và ngân sách job | Phase 2 | OPEN |
| OQ-17 | SICB thay bước chọn tin của Radar v3.5 hay chạy song song (hai đường cùng ghi `PRODUCTION_WIDE` dễ lệch) | Phase 4 | OPEN |
| OQ-18 | Target `vua_nam` (4 cảnh): renderer/adapter nào nhận (policy-guard cho biết cấu trúc nhưng không cho biết renderer), `Asset_Type` từng role, field `S#_*` tương ứng, `engine` của brief | Phase 4 | OPEN |
| OQ-20 | Kênh `reviewhub` (video bán hàng TikTok Shop): tên kênh **đã rõ** (hồ sơ `reviewhub`, bí danh `tiktok-shop-affiliate`); còn thiếu claim policy sản phẩm cho SICB (policy-guard đã cấm các cụm quảng cáo/y tế nhưng chưa có `claim_type_policies`), reviewer, pillar/persona; config đang `enabled: false` | Phase 2 | OPEN |
| OQ-21 | Radar Scene Authoring: R01–R09 (thời lượng thực từng scene, kịch bản mẫu, mô hình LLM, ví dụ số giả định, vị trí/nội dung CTA, giữ/thay bước chọn tin, ghi staging hay chờ cổng scene, gọi trực tiếp người nghe, nguồn phụ). Theo dõi ở Claude Doc "Radar Scene Authoring v0.1"; ở đây chỉ trỏ tới | Phase 4 | OPEN |
| OQ-22 | Tham số vận hành reconcile: chu kỳ cron, ngưỡng "kẹt", kênh cảnh báo (mục 17.6.1) | Phase 4 | OPEN |

Đã đóng (1): OQ-19 (Đồng bộ với `flowbridge-policy-guard`…)

## 2. Chưa kiểm chứng / giả định

- `policy_guard_sync.status = IN_SYNC` (xác minh 2026-12-16, snapshot `contracts/policy-guard-snapshots/2026-12-16_016b341.json`): chỉ chứng minh rules khớp snapshot tại thời điểm đó; policy-guard có thể đã đổi từ đó.
- Spec có 15 chỗ đánh dấu **[GIẢ ĐỊNH]** (ngưỡng, trọng số, N_target, half-life…) và 0 chỗ ghi "chưa đối chiếu"; phải qua eval/backtest hoặc audit trước khi dùng cho quyết định tự động (OQ-11).
- DDL (Phụ lục D) đã được thử trên một Postgres cục bộ tạm (không phải Neon): tạo được, chạy lại không lỗi, ràng buộc `approval_audit_log` chặn đúng. **Chưa chạy trên Neon staging** (OQ-01); index `pg_trgm` chưa thử được.
- `ops/sql/roles.sql` chưa chạy ở đâu cả.
- Bộ test hợp đồng chỉ kiểm schema, header, quy tắc và logic tham chiếu; chưa có test tích hợp với Sheets, n8n hay Neon.
- Quy tắc trạng thái renderer đơn điệu, cách `FAILED` rời trạng thái cuối, là **[GIẢ ĐỊNH]** cho tới khi audit renderer (OQ-10).

## 3. Cấu hình còn trống hoặc đang tắt

- `config/channels/radar.yaml:14` pillars: []                        # TODO
- `config/channels/radar.yaml:15` persona: null                      # TODO
- `config/channels/radar.yaml:16` brand_boundaries: []               # TODO
- `config/channels/radar.yaml:17` reviewers: []                      # TODO (OQ-06, OQ-07)
- `config/channels/reviewhub.yaml:6` enabled: false                     # chỉ bật sau khi OQ-20 (claim policy sản phẩm, reviewer) được chốt
- `config/channels/reviewhub.yaml:13` pillars: []                        # TODO
- `config/channels/reviewhub.yaml:14` persona: null                      # TODO
- `config/channels/reviewhub.yaml:15` brand_boundaries: []               # TODO
- `config/channels/reviewhub.yaml:16` reviewers: []                      # TODO (OQ-06, OQ-07)
- `config/channels/vua_nam.yaml:16` pillars: []                        # TODO: chủ kênh khai báo trụ cột + tỷ lệ mục tiêu
- `config/channels/vua_nam.yaml:17` persona: null                      # TODO: mô tả persona, giọng điệu
- `config/channels/vua_nam.yaml:18` brand_boundaries: []               # TODO: cụm từ/ý tưởng bị cấm
- `config/channels/vua_nam.yaml:19` reviewers: []                      # TODO: danh sách người được duyệt (OQ-06, OQ-07)
- `config/sources/sources.example.yaml:3` enabled: false
- `config/sources/sources.example.yaml:8` enabled: false
- `config/sources/sources.example.yaml:12` enabled: false

## 4. Việc ngoài repo này

- Tạo repo SICB riêng (private) trên GitHub và tải nội dung lên (quyết định 9 của bàn giao). Phiên chat claude.ai không có quyền ghi GitHub.
- Hoàn tất đặc tả Radar Scene Authoring và sinh workflow staging (OQ-21); xác nhận Gatekeeper v1.9.1 đã được dán vào n8n và đưa lên `flowbridge-skills` hay chưa (chưa biết).
- Phase 0 audit (khi giao cho coding agent): workflow sáng tạo, Knowledge_DB, hai workflow render, file nguồn policy-guard cho `vua_nam`.
