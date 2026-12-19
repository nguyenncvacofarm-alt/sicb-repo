# VALIDATION_REPORT

Sinh bởi `tools/validate_repo.py` · repo `1.1.2` · 2026-12-16

**Kết quả: ĐẠT** — 9 PASS, 0 WARN, 0 FAIL.

| Mã | Kiểm tra | Kết quả |
|---|---|---|
| C1 | Link và đường dẫn nội bộ tồn tại | PASS |
| C2a | Mọi OQ-xx được nhắc đều được định nghĩa | PASS |
| C2b | Không còn tham chiếu câu hỏi mở theo số thứ tự cũ | PASS |
| C2c | OQ được định nghĩa nhưng chưa được tài liệu/config nào trỏ tới | PASS |
| C3 | Không còn ghi cứng "WF2.5 tạo scene", `DECISIONS_LOG`, bảng audit cũ ngoài phần lịch sử | PASS |
| C4 | Target/channel/enum/mã lý do nhất quán: rules ↔ schema ↔ DDL ↔ Pydantic ↔ config ↔ ví dụ | PASS |
| C5 | Tham chiếu "mục N.M" trong spec trỏ tới tiêu đề có thật | PASS |
| C6 | pytest tests/contracts | PASS |
| C7 | Đồng bộ với flowbridge-policy-guard | PASS |

## Chi tiết

### C1 — Link và đường dẫn nội bộ tồn tại: PASS

không có đường dẫn gãy

### C2a — Mọi OQ-xx được nhắc đều được định nghĩa: PASS

22 OQ được định nghĩa; 22 OQ được nhắc ở nơi khác

### C2b — Không còn tham chiếu câu hỏi mở theo số thứ tự cũ: PASS

không còn `OPEN #n`, `câu hỏi mở số n`

### C2c — OQ được định nghĩa nhưng chưa được tài liệu/config nào trỏ tới: PASS

mọi OQ đều có ít nhất một chỗ trỏ tới

### C3 — Không còn ghi cứng "WF2.5 tạo scene", `DECISIONS_LOG`, bảng audit cũ ngoài phần lịch sử: PASS

sạch (archive, CHANGELOG, ADR, phụ lục lịch sử được loại trừ)

### C4 — Target/channel/enum/mã lý do nhất quán: rules ↔ schema ↔ DDL ↔ Pydantic ↔ config ↔ ví dụ: PASS

3 target, 3 channel, 12 mã lý do

### C5 — Tham chiếu "mục N.M" trong spec trỏ tới tiêu đề có thật: PASS

mọi tham chiếu hợp lệ

### C6 — pytest tests/contracts: PASS

63 passed in 0.20s

### C7 — Đồng bộ với flowbridge-policy-guard: PASS

policy_guard_sync.status = IN_SYNC (last_verified_at = 2026-12-16). Đối chiếu với flowbridge-skills@016b341 (policy-guard SKILL v3.13.1). Tên kênh SICB = tên hồ sơ policy-guard; alias gạch ngang (vua-nam, tiktok-shop-affiliate, radar-tai-chinh) chỉ do phía gatekeeper xử lý.
rules khớp snapshot contracts/policy-guard-snapshots/2026-12-16_016b341.json (flowbridge-skills@016b341; flowbridge-policy-guard SKILL v3.13.1). Chỉ là khớp với snapshot đã lưu; cần xuất lại snapshot khi policy-guard đổi.

## Phạm vi và giới hạn

Báo cáo này chỉ kiểm nhất quán nội bộ của repo (tài liệu, contract, config, ví dụ). Nó **không** chứng minh rằng:
- DDL chạy được trên Neon thật (có thể thử cục bộ bằng `tools/ddl_smoke_test.py`, không thay cho Neon staging);
- `ops/sql/roles.sql` chạy đúng; renderer/Sheets thật khớp contract;
- policy-guard hiện tại vẫn khớp (C7 chỉ so với snapshot đã lưu; xuất lại snapshot để kiểm bản mới).
