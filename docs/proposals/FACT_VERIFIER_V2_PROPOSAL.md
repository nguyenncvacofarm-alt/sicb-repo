# Đề xuất bổ sung Fact Verifier (FV v2) — BẢN NHÁP, CHƯA KHÓA

**Trạng thái:** đề xuất để chủ repo xem xét. **Không có hiệu lực** cho tới khi từng mục được hợp nhất vào `docs/TECHNICAL_SPEC.md` (nguồn chuẩn duy nhất). Mọi ngưỡng ghi **[GIẢ ĐỊNH]** cần chủ kênh/chuyên gia xác nhận.
**Phạm vi:** bổ sung cho mục 9.4 (Fact Verifier), mục 4.3 (`claim_evidence`), mục 13.1 (eval set) và mục 17.2 (nhận scene).
**Ngày:** 2026-12-22.

## 1. Vì sao cần bổ sung

Mục 9 hiện đã có nền tốt: phân loại claim theo rủi ro, tách `fact_status` khỏi `policy_status`, LLM không được tự đặt `fact_status`, claim `critical` cần ≥ 2 bằng chứng độc lập, đối chiếu loài/liều/thiết kế nghiên cứu. Bốn khoảng trống còn lại (trong phạm vi các mục đã đọc):

| Mã | Khoảng trống |
|---|---|
| FV-G1 | `claim_evidence` ghi nguồn (`external_id`, `source_url`) nhưng **không ghi đoạn trích và vị trí trích**. Người duyệt dán bằng chứng vào, và không có kiểm tra tự động nào xác nhận đoạn đó có thật trong nguồn. |
| FV-G2 | Chưa có trạng thái phân biệt "nguồn có tồn tại / đoạn trích có trong nguồn" với "nguồn ủng hộ claim". Mục 9.4 đã nói DOI/PMID không tự xác nhận claim; cần biến nguyên tắc này thành trạng thái cụ thể. |
| FV-G3 | Chưa có kiểm tra nguồn bị rút (retraction) hay có cảnh báo toàn vẹn. Mục 9.4 chỉ nhắc DOI/Crossref ở Phase 6. |
| FV-G4 | Mục 17.2 chỉ kiểm `Claim_IDs` thuộc brief và `Stat_Value` có claim. **Chưa kiểm câu thoại cuối cùng có làm claim mạnh hơn mức đã duyệt hay không** (ví dụ claim đã duyệt ở mức "có thể hỗ trợ" nhưng câu thoại viết "giúp"). Người duyệt render là chốt chặn duy nhất. |
| FV-G5 | Chưa có bộ nhãn chuẩn để **đo chính Fact Verifier** (mục 13.1 chủ yếu cho topic/comment/brief). |

## 2. Các đề xuất

### FV-1. Bằng chứng theo bộ ba (claim, nguồn, vị trí trích)

Mở rộng `claim_evidence` (không đổi ý nghĩa các cột cũ):

- `locator_type`: `quote | page | section | none`
- `locator_value`: giá trị vị trí
- `excerpt`: đoạn trích nguyên văn, tối đa 25 từ và 1.000 ký tự **[GIẢ ĐỊNH]**; quá hạn thì từ chối, không cắt
- `source_snapshot_ref`, `source_content_sha256`: tham chiếu bản lưu nguồn (Drive, mục 17.1) và băm của nội dung đã lưu
- `excerpt_check_state` (**do code đặt, không do người duyệt hay LLM đặt**):
  - `verified_exact_match`: đoạn trích xuất hiện nguyên văn trong bản lưu
  - `unconfirmed_anchor`: có bản lưu nhưng không thấy đoạn trích
  - `source_missing`: chưa có bản lưu
  - `access_failed` / `retrieval_failed`: lấy nguồn thất bại (ghi lý do)
  - `not_checked`: chưa kiểm
  - `anchorless`: không có vị trí trích

Quy tắc đề xuất **[GIẢ ĐỊNH]**: claim `high`/`critical` chỉ được `supported` khi có ≥ 1 bằng chứng `direct` có `excerpt_check_state = verified_exact_match`; nếu không, tối đa `limited`.

### FV-2. Tách hai tầng "có trong nguồn" và "ủng hộ claim"

`excerpt_check_state` chỉ nói về nguồn gốc của đoạn trích. **Nó không phải kết luận rằng claim đúng.** Việc nguồn có ủng hộ claim hay không vẫn do `relevance_status` và quyết định có tên của người duyệt. Mọi giao diện, báo cáo và Sheets phải dùng nhãn hiển thị khác nhau cho hai tầng, để "đã khớp đoạn trích" không bị đọc thành "đã xác minh claim".

### FV-3. "Chưa biết" không bao giờ được hiển thị là "sạch"

Mỗi kiểm tra tự động có hai trường độc lập: `check_status` (`checked | not_checked | unknown | degraded`) và `finding`. Khi `check_status` khác `checked`, `finding` bắt buộc là `unresolved` và hiển thị là **CHƯA GIẢI QUYẾT**, không tính là đạt. Nhất quán với quy ước `gate_results = null` ở mục 8.2.

### FV-4. Kiểm tra nguồn bị rút / cảnh báo toàn vẹn (đưa lên Phase 2, ở dạng cảnh báo)

- Ghi kết quả của một resolver có tên, phiên bản và thời điểm: `retracted | expression_of_concern | none_observed | unknown`.
- `none_observed` chỉ nghĩa là "resolver không thấy tại thời điểm đó", không phải chứng nhận sạch.
- Đề xuất **[GIẢ ĐỊNH]**: bằng chứng của claim `scientific_health` bị `retracted` thì bằng chứng đó mất hiệu lực, claim quay về `unverified` và các brief chưa `produced` bị gắn cờ (dùng cơ chế `valid_until` ở mục 9.4).
- Nguồn dữ liệu cụ thể (PubMed, Crossref, Europe PMC...) và độ phủ **cần xác minh bằng cuộc gọi thật khi vào Phase 2**; chưa được kiểm chứng ở đây.

### FV-5. Cổng "trung thực về mức khẳng định" ở bước nhận scene (bổ sung mục 17.2)

- Khi người duyệt chốt claim, ghi thêm `max_assertion_strength`: `state_as_fact | must_hedge | hypothesis_only` **[GIẢ ĐỊNH]** (mặc định theo `fact_status`: `supported` → `state_as_fact`; `limited` → `must_hedge`; `unverified` → `hypothesis_only`).
- Mỗi scene có phát biểu thực chất phải khai `claim_id` và `assertion_strength` cho từng phát biểu. SICB kiểm: (a) `assertion_strength` không vượt `max_assertion_strength`; (b) mọi con số trong lời thoại khớp con số của claim.
- Giới hạn trung thực: phần khai báo do workflow sáng tạo tự điền, nên code chỉ kiểm được **tính nhất quán**, không kiểm được liệu câu chữ có thật sự hedging đúng. Vì vậy: giao diện duyệt render hiển thị song song "claim đã duyệt" và "câu thoại"; một bộ chấm LLM chỉ là **gợi ý** (advisory), không quyết định.

### FV-6. Bộ nhãn chuẩn để đo Fact Verifier

- Bộ claim mẫu cho `vua_nam` (khoảng 40–60 claim **[GIẢ ĐỊNH]**), do **chuyên gia có tên** gán `fact_status` kỳ vọng và bằng chứng cần có; dùng `eval_items` với `item_type='claim'`.
- Chỉ số chính: tỷ lệ "gán supported nhưng nhãn chuẩn không phải supported" (false-support) và tỷ lệ bỏ sót claim không có căn cứ. Ngưỡng chấp nhận do chuyên gia chốt, **chưa đặt ở đây**.
- Điều kiện: không bật tự động hóa kiểm chứng (Phase 6) và không dùng LLM gợi ý claim trong sản xuất khi chưa đo trên bộ này.

## 3. Nếu chấp nhận, cần sửa những gì

`docs/TECHNICAL_SPEC.md` (mục 4.3, 9.4, 13.1, 17.2, Phụ lục D), `contracts/json-schema/` (evidence, scene), `contracts/contract-rules.yaml` (quy tắc FV-1, FV-5), tests hợp đồng, và `docs/OPEN_DECISIONS.md` cho các câu hỏi mở bên dưới. Bản đề xuất này **chưa sửa** các file đó.

## 4. Giới hạn của đề xuất

- Không chứng minh được claim là **đúng**; chỉ làm cho việc kiểm tra có dấu vết, có thể tái kiểm, và khó làm giả vô tình.
- Đánh giá chất lượng nghiên cứu (cỡ mẫu, thiết kế, thiên lệch) vẫn do người có chuyên môn làm.
- Chưa giải quyết độ trung thực khi dịch từ nguồn tiếng Anh sang lời thoại tiếng Việt, ngoài việc đối chiếu đoạn trích gốc.
- Lưu bản sao nguồn (snapshot) có thể vướng bản quyền; cần quyết định phạm vi lưu (toàn văn, đoạn trích, hay chỉ siêu dữ liệu và băm) trước khi triển khai.

## 5. Điểm cần chủ repo quyết (sẽ chuyển thành câu hỏi mở nếu chấp nhận)

1. Chuyên gia nào gán nhãn chuẩn và duyệt claim `high`/`critical` cho `vua_nam`?
2. Phạm vi lưu bản sao nguồn để kiểm tra đoạn trích (toàn văn, đoạn trích, hay chỉ băm)?
3. Chấp nhận quy tắc "claim `high`/`critical` cần đoạn trích khớp nguyên văn mới được `supported`" hay chỉ dùng như cảnh báo?
4. Chấp nhận khai báo `assertion_strength` do workflow sáng tạo tự điền kèm duyệt song song, hay muốn cơ chế khác?

## 6. Nguồn ý tưởng

Tham khảo nguyên tắc chung từ cách một dự án mã nguồn mở về nghiên cứu học thuật tổ chức bằng chứng trích dẫn (trích đúng vị trí, trạng thái do code quyết định, tách bằng chứng khỏi kết luận, "chưa biết" không bằng "sạch"). **Không sao chép mã hay văn bản**; dự án đó dùng giấy phép CC BY-NC 4.0 (không thương mại). Mọi chi tiết ở trên được viết lại cho bối cảnh SICB.
