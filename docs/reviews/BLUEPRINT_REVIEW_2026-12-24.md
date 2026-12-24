# Rà soát bản vẽ SICB v1.1.2 — báo cáo (2026-12-24)

**Phạm vi:** chỉ rà soát thiết kế, không viết code. **Không sửa** `docs/TECHNICAL_SPEC.md`; mọi đề xuất bên dưới chờ chủ repo quyết định.
**Mức tin cậy:** mỗi phát hiện ghi rõ là *đã kiểm chứng* (đối chiếu tài liệu/tính toán), *suy luận từ spec*, hay *cần dữ liệu thật*.

## 1. Đã đọc và chưa đọc

- **Đã đọc kỹ:** mục 0, 1, 2, 3, 5, 7, 8, 9, 10 (schema và state machine), 13, 14, 15, 16, 17.
- **Chưa rà về ngữ nghĩa:** mục 4 (schema bảng), 6 (Comment Miner, Phase 6), 11, 12, Phụ lục D (DDL) và E (Pydantic). Các phần này đã được `validate_repo.py` kiểm tra nhất quán giữa rules, schema, DDL, Pydantic và config (8/8 PASS, 63 test PASS), nhưng "nhất quán với nhau" chưa có nghĩa là "đúng về nghiệp vụ".

## 2. Điểm đạt (đã kiểm chứng)

- Quota YouTube trong mục 3.2 khớp tài liệu hiện hành của Google: `search.list` có bucket riêng 100 lượt/ngày, các endpoint còn lại 10.000 units/ngày.
- Trọng số Opportunity Score (0.30+0.15+0.15+0.15+0.25) và Confidence index (0.25+0.25+0.20+0.15+0.15) đều cộng bằng 1.
- Sheets không bao giờ là nguồn sự thật; mọi quyết định duyệt và dispatch được tính lại từ Neon (17.1, 17.4). Đây là quyết định đúng.
- 19 acceptance test (13.6) bao phủ các cổng chính, kể cả gõ tay `APPROVED` trên Sheets.
- Nguyên tắc "Confidence không nằm trong tổng điểm" nhất quán xuyên suốt tài liệu.

## 3. Phát hiện

### Mức A — ảnh hưởng thiết kế, cần quyết trước khi khóa

**A0. Chưa có người viết scene (OQ-02) — chặn cả Phase 4.** (*đã nêu trong spec*) SICB cố ý không sinh scene, nhưng workflow sáng tạo duy nhất từng nghĩ tới (WF2.5) không sinh scene và file đã mất. Toàn bộ nửa sau của hệ thống (duyệt render, dispatch, reconcile) không có đầu vào cho tới khi có producer. Cần quyết: dùng lại workflow nào, hay xây một workflow riêng (ngoài phạm vi SICB).

**A1. Thuật toán chấm điểm thiên về chủ đề đang lên (trend), trong khi nội dung Vua Nấm phần lớn là kiến thức bền (evergreen).** (*suy luận từ spec*)
- Momentum so 7 ngày gần nhất với 28 ngày trước đó, và Freshness dùng nửa đời 30 ngày (mục 7.2, 8.1).
- Với nửa đời 30 ngày, bằng chứng 90 ngày tuổi chỉ còn khoảng 12,5/100 điểm freshness. Chủ đề kinh điển (ví dụ các loại nấm quen thuộc) bị phạt không do chất lượng bằng chứng kém mà do "cũ".
- Spec có nói "cấu hình khác theo loại topic" nhưng chưa định nghĩa "loại topic" và mặc định đang là kiểu trend.
- **Đề xuất:** thêm thuộc tính `topic_horizon` (`evergreen | trend | seasonal`) cho topic/channel, mỗi loại có nửa đời freshness, cách tính momentum và trọng số riêng (ví dụ `evergreen`: momentum trọng số thấp hoặc `null`, nửa đời dài). Giá trị cụ thể là **[GIẢ ĐỊNH]** cần thử với dữ liệu thật.

**A2. Percentile của Demand không có tập tham chiếu xác định.** (*suy luận; đã tìm trong spec, chỉ thấy câu ở mục 7.2*)
- Mục 7.2 chuẩn hóa Demand bằng "percentile trong cùng channel, geography, source type và time window", nhưng không nói percentile so với tập nào.
- Nếu tập đó là các tín hiệu do chính SICB thu thập, đó là tập nhỏ do SICB tự chọn: chủ đề tốt nhất trong 10 chủ đề yếu vẫn ra điểm rất cao. Điểm trở thành xếp hạng tương đối, không phải mức nhu cầu thực.
- Cổng Confidence (G1) giảm nhưng không loại bỏ hoàn toàn rủi ro này.
- **Đề xuất:** định nghĩa rõ tập tham chiếu và kích thước tối thiểu `reference_population_size`; dưới ngưỡng thì Demand là `insufficient_data` (không gán điểm). Lưu `reference_population_size` trong `input_snapshot`.

**A3. Chưa có "chế độ không tổng hợp dữ liệu YouTube nhiều kênh" như một cấu hình hợp lệ.** (*suy luận từ spec*)
- Mục 3.2 cảnh báo chính sách YouTube hạn chế tổng hợp dữ liệu nhiều chủ sở hữu (OQ-12). Nhưng Demand và Content Gap đều dựa vào dữ liệu nhiều kênh.
- Nếu OQ-12 kết luận "không được", điểm sẽ chỉ còn dựa vào Trends (CSV), nhập tay và dữ liệu first-party: Content Gap thành `null`, và theo quy tắc "từ 2 chỉ số null thì tối đa `standard`" hầu hết topic sẽ không bao giờ đạt `priority`.
- **Đề xuất:** mô tả chế độ này như một profile cấu hình (nguồn nào bật, chỉ số nào `null`, tier tối đa) và viết acceptance test cho nó, để kết luận OQ-12 không bắt phải thiết kế lại.

**A4. Fact Verifier còn các khoảng trống đã nêu** (FV-G1…G5): xem `docs/proposals/FACT_VERIFIER_V2_PROPOSAL.md`. Đề xuất đó mới ở dạng nháp; cần chủ repo quyết 4 điểm ở mục 5 của file đó trước khi hợp nhất vào spec.

### Mức B — nên sửa, không chặn thiết kế

**B1. Quy mô và người gán nhãn của eval set (mục 13).** (*suy luận*)
- Eval 50–100 topic chia ba đoạn thời gian (13.3) còn khoảng 15–30 mẫu mỗi đoạn: quá ít để tinh chỉnh năm trọng số một cách đáng tin.
- "Ca tranh chấp phải được adjudicate" (13.2) cần ít nhất hai người; chủ kênh làm một mình thì không có.
- **Đề xuất:** ở MVP dùng eval set để kiểm tra hợp lý và chống hồi quy, **không tinh chỉnh trọng số** cho tới khi đủ số mẫu (ngưỡng cụ thể **[GIẢ ĐỊNH]**, cần chủ repo chốt). Khi chỉ có một người gán nhãn, gán lại một phần mẫu sau vài tuần để đo độ nhất quán của chính người đó.

**B2. Câu về N_target ở mục 8.1 hơi tuyệt đối.** (*đã kiểm chứng bằng tính toán*)
- Spec ghi 3 nguồn độc lập cho `independence=60` nên "cần thêm nguồn để confidence đạt 70".
- Tính lại: `independence=60` đóng góp 15 điểm; bốn thành phần còn lại tối đa 75 điểm; cần ≥ 55/75 ≈ 73% trung bình có trọng số ở các thành phần còn lại để đạt 70. Khó nhưng **không bắt buộc** thêm nguồn.
- **Đề xuất:** sửa câu cho chính xác (ví dụ "3 nguồn đủ qua G2 nhưng muốn đạt 70 thì các thành phần khác phải gần như đều cao").

**B3. Hai bước duyệt khi người duyệt chỉ có một người.** (*suy luận*) Mục 17.3 bảo đảm chốt chặn theo thời gian và có ghi vết, nhưng nếu một người duyệt cả hai bước thì không có sự độc lập. Cần ghi rõ trong runbook: với claim `high`/`critical`, đề xuất thêm người có chuyên môn (liên quan OQ-06/07 và FV-6).

**B4. Phạm vi tín hiệu so với nơi phân phối.** (*quan sát*) Nội dung phân phối trên YouTube, TikTok, Shorts, Reels nhưng tín hiệu chỉ gồm YouTube, Trends và first-party. Cấm scraping TikTok là đúng, nhưng brief nên ghi limitation "không có tín hiệu TikTok/Reels" như một giới hạn chuẩn.

### Mức C — chi tiết nhỏ

- Quy tắc `STATE_REGRESSION` (17.6.1) phụ thuộc giả định về renderer chờ OQ-10; nên đánh dấu rõ trong runbook.
- Mục 14.3 (20–50 USD/tháng) và ước lượng lịch (15) đã ghi rõ là **[GIẢ ĐỊNH]**; nên kiểm lại sau Phase 0.

## 4. Việc cần chủ repo quyết (theo thứ tự ảnh hưởng)

1. A0: workflow nào viết scene cho từng target?
2. A1: Vua Nấm chủ yếu là evergreen, trend hay hỗn hợp (tỷ lệ)? Có chấp nhận thêm `topic_horizon` không?
3. A3: Nếu bị hạn chế dữ liệu YouTube nhiều kênh, chấp nhận profile "không tổng hợp" với tier tối đa `standard` không?
4. A2: Tập tham chiếu cho percentile (chọn quy tắc và kích thước tối thiểu).
5. A4: 4 điểm ở mục 5 của đề xuất Fact Verifier v2.
6. B1: Ngưỡng số mẫu tối thiểu trước khi tinh chỉnh trọng số.

## 5. Chưa làm

- Chưa sửa spec, schema, rules hay test; mỗi mục trên cần được quyết rồi mới viết thành thay đổi cụ thể và chạy `validate_repo.py` + `pytest tests/contracts`.
- Chưa đối chiếu với dữ liệu thật (đây là Phase 0, cần mẫu workflow và dữ liệu kênh).
